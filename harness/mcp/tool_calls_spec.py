"""Tool calls on worker threads: a slow call keeps running, is reported honestly, and is never started twice."""
import sys
import threading
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

import logging
import time
from contextlib import contextmanager
from unittest.mock import patch

import anyio
import anyio._backends._asyncio  # noqa: F401 - the backend anyio.run loads, loaded with the module rather than by the first example
from expects import be_a, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.thread_waits import BACKGROUND_RUNS, THREAD_WAITS
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.mcp import tool_calls
from harness.mcp.tool_calls import SLOW_CALL_SECONDS, ThrottledReporter, _StillRunning, _ToolCalls, failed_line

# Short enough that a held call outlives it; long enough that a released call finishes inside it.
SHORT_SECONDS = 0.02
LONG_SECONDS = 5
# Long enough for a call just started to reach the run it joins, so an example need not wait a whole SHORT_SECONDS.
STARTED_SECONDS = 0.005


class HeldWork:
    """A tool's work that runs until the spec lets it finish, counting how often it was started."""

    def __init__(self, value: object = "written") -> None:
        self.released = threading.Event()
        self.finished = threading.Event()
        self.starts = 0
        self._value = value

    def __call__(self, _call: ToolCall, _reporter) -> object:
        self.starts += 1
        self.released.wait(LONG_SECONDS)
        self.finished.set()
        return self._value


class WaitingWork(HeldWork):
    """A tool's work that only waits until the spec lets it finish, as a call waits on a worker process's build or on a
    lock another call's build holds; then, when told to, runs Python for a while."""

    def __init__(self, runs_for: float = 0.0) -> None:
        super().__init__()
        self._runs_for = runs_for

    def __call__(self, _call: ToolCall, _reporter) -> object:
        self.starts += 1
        with THREAD_WAITS.waiting():
            self.released.wait(LONG_SECONDS)
        ran_until = time.perf_counter() + self._runs_for
        while time.perf_counter() < ran_until:
            pass
        self.finished.set()
        return self._value


class FailedWork:
    def __call__(self, _call: ToolCall, _reporter) -> object:
        raise ValueError("graph is corrupt")


async def _until_every_run_ended(calls: _ToolCalls) -> None:
    """Wait for every run whose caller was told it is still running to end, so the event loop does not close on a run
    and stop it."""
    with anyio.fail_after(LONG_SECONDS):
        while not all(running.has_ended for running in calls._promised.values()):
            await anyio.sleep(0.001)


async def _until_told_still_running(calls: _ToolCalls) -> None:
    """Wait until a caller has been told its call is still running, so the next identical call joins that run."""
    with anyio.fail_after(LONG_SECONDS):
        while not calls._promised:
            await anyio.sleep(0.001)


@contextmanager
def _an_hour_later():
    """The clock the tool calls read, an hour on: long after any run that ended has ended."""
    with patch.object(tool_calls.time, "monotonic", lambda: _NOW + 3600):
        yield


_NOW = time.monotonic()


def _call(arguments: dict | None = None) -> ToolCall:
    return ToolCall.sent(arguments or {"paths": ["src"]}, Path("project"), ToolRequest(tool="validate.validate"))


class LoggedFailures(logging.Handler):
    """The failures the tool calls log, kept for the spec to read."""

    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


with description("tool calls on worker threads") as self:
    with before.each:
        self.work = HeldWork()
        self.calls = _ToolCalls(self.work)

    with context("with a call that outlives its time limit"):
        with before.each:
            async def outlive_then_collect():
                self.first = await self.calls.run(_call(), SHORT_SECONDS, None)
                self.work.released.set()
                await anyio.to_thread.run_sync(self.work.finished.wait, LONG_SECONDS)
                self.again = await self.calls.run(_call(), LONG_SECONDS, None)

            anyio.run(outlive_then_collect)

        with it("should tell the caller the call is still running"):
            expect(self.first).to(be_a(_StillRunning))

        with it("should say so as data a client reads, naming the tool"):
            expect(self.first.structured["still_running"]["tool"]).to(equal(self.first.tool))

        # Claude Code shows an agent a result's structuredContent in place of its text, so the data carries the sentence.
        with it("should tell the caller how to get the result in the data too"):
            expect(self.first.structured["still_running"]["message"]).to(equal(self.first.message))

        with it("should tell the caller how to get the result"):
            expect(self.first.message).to(contain("Call validate.validate again with the same arguments"))

        with it("should keep running the work to the end"):
            expect(self.work.finished.is_set()).to(equal(True))

        with it("should hand the result to the same call made again"):
            expect(self.again).to(equal("written"))

        with it("should not start the work again"):
            expect(self.work.starts).to(equal(1))

    with context("with an identical call made while the first is still running"):
        with before.each:
            async def join():
                self.joined = await self.calls.run(_call(), LONG_SECONDS, None)

            async def call_twice():
                await self.calls.run(_call(), SHORT_SECONDS, None)
                async with anyio.create_task_group() as group:
                    group.start_soon(join)
                    await anyio.sleep(SHORT_SECONDS)
                    self.work.released.set()

            anyio.run(call_twice)

        with it("should wait for the run already going"):
            expect(self.joined).to(equal("written"))

        with it("should not start the work a second time"):
            expect(self.work.starts).to(equal(1))

    # A read made after a change, such as the board read again once a format chip is pressed, answers from the change,
    # not from an identical read still running that began before it.
    with context("with an identical call made while the first is still within its time limit"):
        with it("should start the work again for it"):
            async def call_twice_at_once():
                async with anyio.create_task_group() as group:
                    group.start_soon(self.calls.run, _call(), LONG_SECONDS, None)
                    await anyio.sleep(SHORT_SECONDS)
                    group.start_soon(self.calls.run, _call(), LONG_SECONDS, None)
                    await anyio.sleep(SHORT_SECONDS)
                    self.work.released.set()

            anyio.run(call_twice_at_once)
            expect(self.work.starts).to(equal(2))

    # The dev lane's server, 2026-11-23: a render whose caller was told it was still running was asked for again ten
    # minutes later; its outcome had been forgotten, so the render started again and its caller heard "still running"
    # once more, on every ask, and never its result or its failure.
    with context("with a call that outlived its time limit, asked for again long after it ended"):
        with before.each:
            async def outlive_then_collect_late():
                self.first = await self.calls.run(_call(), SHORT_SECONDS, None)
                self.work.released.set()
                await anyio.to_thread.run_sync(self.work.finished.wait, LONG_SECONDS)
                await _until_every_run_ended(self.calls)
                with _an_hour_later():
                    self.again = await self.calls.run(_call(), LONG_SECONDS, None)

            anyio.run(outlive_then_collect_late)

        with it("should hand the result to the same call made again"):
            expect(self.again).to(equal("written"))

        with it("should not start the work again"):
            expect(self.work.starts).to(equal(1))

    with context("with a call that failed after its caller was told it is still running"):
        with it("should raise the failure to the same call made again"):
            failing = HeldWork(value=None)

            def fail_when_released(call: ToolCall, reporter) -> object:
                failing(call, reporter)
                raise ValueError("graph is corrupt")

            self.calls = _ToolCalls(fail_when_released)

            async def outlive_then_ask_again():
                await self.calls.run(_call(), SHORT_SECONDS, None)
                failing.released.set()
                await _until_every_run_ended(self.calls)
                with _an_hour_later():
                    await self.calls.run(_call(), LONG_SECONDS, None)

            expect(lambda: anyio.run(outlive_then_ask_again)).to(raise_error(ValueError, "graph is corrupt"))

    # A second identical call within the first's time limit runs again; the first's caller, told its call is still
    # running, then asks for the run it was told about, never for a third.
    with context("with the caller of the first of two identical runs asking again once told it is still running"):
        with before.each:
            async def ask_again_for_the_first():
                async with anyio.create_task_group() as group:
                    # The second call starts in the same turn of the event loop as the first, so it always arrives
                    # before the first's time limit tells its caller the call is still running, however busy the
                    # machine is; a sleep between them could outlast that limit and make the second join the first.
                    group.start_soon(self.calls.run, _call(), SHORT_SECONDS * 2, None)
                    group.start_soon(self.calls.run, _call(), LONG_SECONDS, None)
                    await _until_told_still_running(self.calls)
                    group.start_soon(self.calls.run, _call(), LONG_SECONDS, None)
                    await anyio.sleep(STARTED_SECONDS)
                    self.work.released.set()

            anyio.run(ask_again_for_the_first)

        with it("should not start the work a third time"):
            expect(self.work.starts).to(equal(2))

    with context("with a different call made while the first is still running"):
        with it("should start the work for it"):
            async def call_two_paths():
                await self.calls.run(_call({"paths": ["src"]}), SHORT_SECONDS, None)
                await self.calls.run(_call({"paths": ["docs"]}), SHORT_SECONDS, None)
                self.work.released.set()
                await _until_every_run_ended(self.calls)

            anyio.run(call_two_paths)
            expect(self.work.starts).to(equal(2))

    with context("with a call that finishes within its time limit"):
        with before.each:
            self.work.released.set()

            async def call_twice_in_turn():
                self.first = await self.calls.run(_call(), LONG_SECONDS, None)
                self.second = await self.calls.run(_call(), LONG_SECONDS, None)

            anyio.run(call_twice_in_turn)

        with it("should answer with the work's value"):
            expect(self.first).to(equal("written"))

        with it("should run the work again for the next identical call"):
            expect(self.work.starts).to(equal(2))

    with context("with a call whose work fails"):
        with it("should raise the failure to the caller"):
            async def call_failing():
                await _ToolCalls(FailedWork()).run(_call(), LONG_SECONDS, None)

            expect(lambda: anyio.run(call_failing)).to(raise_error(ValueError, "graph is corrupt"))

    with context("with identical calls from two chats"):
        with it("should start the work for each chat"):
            async def call_from_two_chats():
                for chat in ("chat-a", "chat-b"):
                    arguments = {"paths": ["src"], "conversation_id": chat, "transcript_path": "transcript.jsonl"}
                    await self.calls.run(_call(arguments), SHORT_SECONDS, None)
                self.work.released.set()
                await _until_every_run_ended(self.calls)

            anyio.run(call_from_two_chats)
            expect(self.work.starts).to(equal(2))

    # A restart stops the server with the calls still running when its wait ran out (issue 119).
    with context("with a call still running when the server is about to be stopped"):
        with before.each:
            async def cut_off_while_waiting():
                async with anyio.create_task_group() as callers:
                    async def call() -> None:
                        try:
                            await self.calls.run(_call(), LONG_SECONDS, None)
                        except tool_calls.ToolCallStopped as stopped:
                            self.heard = stopped

                    callers.start_soon(call)
                    await anyio.sleep(STARTED_SECONDS)
                    self.calls.cut_off()
                self.work.released.set()

            self.heard = None
            anyio.run(cut_off_while_waiting)

        with it("should tell its caller that the call was cut off"):
            expect(str(self.heard)).to(contain("validate.validate was cut off before it finished"))

        with it("should tell its caller to call it again once the server is back"):
            expect(str(self.heard)).to(contain("call it again"))

    with context("with a call whose caller stopped waiting before it failed"):
        with before.each:
            self.logged = LoggedFailures()
            logging.getLogger("harness.mcp.tool_calls").addHandler(self.logged)

        with after.each:
            logging.getLogger("harness.mcp.tool_calls").removeHandler(self.logged)

        with it("should log the failure nobody heard, with what it raised on the line that says it failed"):
            failing = HeldWork(value=None)

            def fail_when_released(call: ToolCall, reporter) -> object:
                failing(call, reporter)
                raise ValueError("graph is corrupt")

            self.calls = _ToolCalls(fail_when_released)

            async def cancel_the_caller():
                with anyio.move_on_after(SHORT_SECONDS) as scope:
                    scope.cancel()
                    await self.calls.run(_call(), LONG_SECONDS, None)
                failing.released.set()
                with anyio.fail_after(LONG_SECONDS):
                    while not self.logged.messages:
                        await anyio.sleep(0.001)

            anyio.run(cancel_the_caller)
            expect(self.logged.messages).to(contain("MCP tool validate.validate failed after its caller stopped waiting: ValueError: graph is corrupt"))


# The server's log once said only "MCP tool step.rename failed" on the line a count of failures reads, its error many
# lines below in the traceback, so 23 story node tools were counted as failing with no error (card d5c47813ab39).
with description("the line a failed tool call is logged under"):
    with it("should name the tool, the failure's type and what it says"):
        failure = LookupError("no StoryNode 'sell/fill-cart/add-book/step-3' on its story map")
        expect(failed_line("step.rename", failure)).to(equal(
            "MCP tool step.rename failed: LookupError: no StoryNode 'sell/fill-cart/add-book/step-3' on its story map"
        ))


with description("a tool's progress reports passed on to its caller"):
    with before.each:
        self.heard: list[str] = []
        self.reporter = ThrottledReporter(self.heard.append, seconds=60)

    with context("that come faster than a caller is told them"):
        with before.each:
            for index in range(1000):
                self.reporter(f"node {index}")

        with it("should pass on the first"):
            expect(self.heard).to(equal(["node 0"]))

    with context("that come further apart than a caller is told them"):
        with before.each:
            spaced = ThrottledReporter(self.heard.append, seconds=0)
            spaced("reading stories")
            spaced("checking rules")

        with it("should pass on each"):
            expect(self.heard).to(equal(["reading stories", "checking rules"]))



# The budget a run may hold its thread for before the chat that asked is told; a held run outlives it.
BUDGET_SECONDS = 0.004


def _chat_call() -> ToolCall:
    return ToolCall.sent({"paths": ["src"]}, Path("project"), ToolRequest(tool="validate.validate", answers_a_chat=True))


class Told:
    """The slow calls the server tells their chats about, kept for the spec to read, in place of the chat module's
    message."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, float]] = []
        self.running_beside: list[list[str]] = []
        self._replaced = None

    def __enter__(self) -> "Told":
        self._replaced = tool_calls.SLOW_CALLS.tell_with(self._told)
        return self

    def _told(self, call: ToolCall, seconds: float, others: list) -> None:
        self.calls.append((call.request.tool, seconds))
        self.running_beside.append([other.tool for other in others])

    def __exit__(self, *_exc) -> None:
        tool_calls.SLOW_CALLS.tell_with(self._replaced)


class CountedRunning:
    """The time each thread runs, as these examples set it in place of the system's count, which Windows updates only
    every 16 ms: all the time that passes but the waits marked, or none, as for a thread that only queues for the
    interpreter another call holds."""

    def __init__(self) -> None:
        self.is_queueing = False

    def seconds_running(self, thread: int) -> float:
        return 0.0 if self.is_queueing else time.perf_counter() - THREAD_WAITS.seconds_waited(thread)


def _held_past_budget(calls: _ToolCalls, work: HeldWork, call: ToolCall) -> None:
    """Run call until it has held its thread past the budget, then let it finish. The budget is counted from when the
    work starts on its thread, which a loaded machine may start late, so the spec waits for that first."""
    async def hold():
        await calls.run(call, BUDGET_SECONDS, None)
        with anyio.fail_after(LONG_SECONDS):
            while not work.starts:
                await anyio.sleep(0.001)
        await anyio.sleep(BUDGET_SECONDS * 3)
        work.released.set()
        await _until_every_run_ended(calls)

    anyio.run(hold)


# Defect #113: one call held a cdd server thread for minutes and every chat's calls timed out, with nobody told why.
with description("a call that holds its server thread past the budget"):
    with before.each:
        self.work = HeldWork()
        self.calls = _ToolCalls(self.work, budget=BUDGET_SECONDS)
        self.running = CountedRunning()
        self.counted = patch.object(THREAD_WAITS, "seconds_running", self.running.seconds_running)
        self.counted.start()

    with after.each:
        self.counted.stop()

    with context("that a chat asked for"):
        with it("should tell that chat which tool held the thread, and for how long, so it diagnoses and fixes the cause"):
            with Told() as told:
                _held_past_budget(self.calls, self.work, _chat_call())
            expect(told.calls).to(equal([("validate.validate", BUDGET_SECONDS)]))

    with context("that a chat asked for again, after it was told once"):
        with it("should not tell it again for the same tool"):
            with Told() as told:
                _held_past_budget(self.calls, self.work, _chat_call())
                self.work.released.clear()
                _held_past_budget(self.calls, self.work, ToolCall.sent({"paths": ["other"]}, Path("project"), ToolRequest(tool="validate.validate", answers_a_chat=True)))
            expect(len(told.calls)).to(equal(1))

    # The person, 2026-12-11: a CDD tool call should warn at 10 seconds, or even 5 (card b9cd2b3b9702).
    with context("with no budget of its own"):
        with it("should be told once it has held the thread past 10 seconds"):
            expect(SLOW_CALL_SECONDS).to(equal(10.0))

    with context("that was made in process, answering no chat"):
        with it("should tell no one"):
            with Told() as told:
                _held_past_budget(self.calls, self.work, _call())
            expect(told.calls).to(equal([]))

    with context("that finishes within the budget"):
        with it("should tell no one"):
            async def quick():
                self.work.released.set()
                await self.calls.run(_chat_call(), LONG_SECONDS, None)
                await anyio.sleep(BUDGET_SECONDS * 2)

            with Told() as told:
                anyio.run(quick)
            expect(told.calls).to(equal([]))

    # Defect #125: a validate whose thread only waited on a graph build in a worker process was reported as holding
    # the interpreter, and its chat was sent a fix for nothing.
    with context("that only waits past the budget, on a worker process or on another call's build"):
        with it("should tell no one, since a waiting thread slows no other chat"):
            work = WaitingWork()
            with Told() as told:
                _held_past_budget(_ToolCalls(work, budget=BUDGET_SECONDS), work, _chat_call())
            expect(told.calls).to(equal([]))

    # server-health.report was told as holding a thread while graph.batch and board.overview held the interpreter, and its
    # chat was sent a fix for a call that had done nothing.
    with context("that only queues past the budget for the interpreter another call holds"):
        with it("should tell no one, since the other call is the one to fix"):
            self.running.is_queueing = True
            with Told() as told:
                _held_past_budget(self.calls, self.work, _chat_call())
            expect(told.calls).to(equal([]))

    # #136: validate was reported as holding the interpreter while it was slowed by another call, a board reading that
    # listed every validation report; the chat told about validate had no word of the board reading.
    with context("that runs while another call is running"):
        with it("should name the other call to the chat it tells, since that call may be what held the interpreter"):
            async def both():
                await self.calls.run(ToolCall.sent({}, Path("project"), ToolRequest(tool="board.show")), STARTED_SECONDS, None)
                await self.calls.run(_chat_call(), BUDGET_SECONDS, None)
                # The budget is counted from when the chat's call starts on its thread, which a loaded machine may
                # start late, so the spec waits for both calls to start first.
                with anyio.fail_after(LONG_SECONDS):
                    while self.work.starts < 2:
                        await anyio.sleep(0.001)
                await anyio.sleep(BUDGET_SECONDS * 3)
                self.work.released.set()
                await _until_every_run_ended(self.calls)

            with Told() as told:
                anyio.run(both)
            expect(told.running_beside).to(equal([["board.show"]]))

    # #207: chat.check_in and board.overview were reported holding the interpreter while the server's warm-up restored
    # a saved graph of 396 000 edges on a thread of its own; the report named only the calls, never the warm-up.
    with context("that runs while a run in the background, such as the server's warm-up, runs Python"):
        with it("should name that run to the chat it tells, since it may be what held the interpreter"):
            running, done = threading.Event(), threading.Event()

            def warm_up():
                with BACKGROUND_RUNS.running("warm-open-sessions"):
                    running.set()
                    done.wait(LONG_SECONDS)

            warming = threading.Thread(target=warm_up, name="warm-open-sessions")
            warming.start()
            running.wait(LONG_SECONDS)
            try:
                with Told() as told:
                    _held_past_budget(self.calls, self.work, _chat_call())
            finally:
                done.set()
                warming.join(LONG_SECONDS)
            expect(told.running_beside).to(equal([["warm-open-sessions"]]))

    with context("that waits, then runs Python past the budget"):
        with it("should tell that chat, counting only the time it ran Python"):
            work = WaitingWork(runs_for=BUDGET_SECONDS * 3)
            with Told() as told:
                _held_past_budget(_ToolCalls(work, budget=BUDGET_SECONDS), work, _chat_call())
            expect(told.calls).to(equal([("validate.validate", BUDGET_SECONDS)]))
