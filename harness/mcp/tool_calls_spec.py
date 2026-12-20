"""Tool calls on worker threads: a slow call keeps running, is reported honestly, and is never started twice."""
import sys
import threading
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

import gc
import logging
import time
import weakref
from collections.abc import Callable
from contextlib import contextmanager
from unittest.mock import patch

import anyio
import anyio._backends._asyncio  # noqa: F401 - the backend anyio.run loads, loaded with the module rather than by the first example
from expects import be_a, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

import harness.metrics.watch as watch_module
from harness.agent_tools.news_wait import NEWS_WAITS, News, NewsWait
from harness.agent_tools.thread_waits import BACKGROUND_RUNS, THREAD_WAITS
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.mcp import tool_calls
from harness.mcp.server_watch import ServerWatch
from harness.mcp.tool_calls import ThrottledReporter, _StillRunning, _ToolCalls, failed_line, kept_hearing
from harness.metrics.measure_types import SPEED
from harness.metrics.spec_support.fake_watch_clock import FakeWatchClock
from harness.metrics.target import Target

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


class GraphWaitingWork(HeldWork):
    """A tool's work that waits on the graph until the spec lets it go, but for a window's publish, which needs none."""

    def __call__(self, call: ToolCall, reporter) -> object:
        if call.request.tool == "windows.publish":
            return "published"
        return super().__call__(call, reporter)


class NewsWaitingWork:
    """A tool's work that holds a page's ask for news open until the spec says the board changed, as board.show_after
    does, and answers any other call at once. It counts the threads it runs on at once."""

    def __init__(self) -> None:
        self.news = News()
        self.is_changed = False
        self.asked = 0
        self.on_threads = 0
        self._guard = threading.Lock()

    def __call__(self, call: ToolCall, reporter) -> object:
        if call.request.tool != "board.show_after":
            return "answered"
        with self._guard:
            self.asked += 1
        NEWS_WAITS.wait(NewsWait(self.news, lambda: self.is_changed, 0.01, call.arguments.get("wait_seconds", LONG_SECONDS)))
        return "changed" if self.is_changed else "unchanged"

    def change(self) -> None:
        self.is_changed = True
        self.news.tell()


class StuckLane:
    """The other lane, stuck: it takes every check-in handed to it and answers none until the spec lets it go."""

    name = "dev"

    def __init__(self) -> None:
        self.handed: list[ToolCall] = []
        self.released = anyio.Event()

    def of(self, call: ToolCall) -> "StuckLane | None":
        return self if call.request.tool == "chat.check_in" else None

    async def answered(self, _lane: "StuckLane", call: ToolCall, handed) -> object:
        self.handed.append(call)
        handed()
        await self.released.wait()
        return "checked in"


class LongCheckingWork(HeldWork):
    """A tool's work that holds the check of an edited file until the spec lets it go, and answers any other call at
    once."""

    def __call__(self, call: ToolCall, reporter) -> object:
        if call.request.tool == "session.check_changed_artifact":
            return super().__call__(call, reporter)
        return "answered"


class RestartingWork(HeldWork):
    """A tool's work that hangs until the spec lets it go, but for a restart, which answers at once."""

    def __call__(self, call: ToolCall, reporter) -> object:
        if call.request.tool == "cdd.restart":
            return "restarted"
        return super().__call__(call, reporter)


# Long enough for a call on a free thread to be answered; a call left waiting for a worker thread outlives it.
PUBLISH_SECONDS = 1


class _Answer(list):
    """A tool's answer a spec can tell is freed: a plain list takes no weak reference."""


class FailedWork:
    def __call__(self, _call: ToolCall, _reporter) -> object:
        raise ValueError("graph is corrupt")


async def _until(is_so: Callable[[], bool]) -> None:
    """Wait until is_so, letting the event loop and the worker threads run meanwhile."""
    with anyio.fail_after(LONG_SECONDS):
        while not is_so():
            await anyio.sleep(0.001)


def _threads_held(calls: _ToolCalls) -> int:
    """How many worker threads the runs of calls hold now, of any set."""
    return sum(1 for running in calls._running if running.is_on_its_thread)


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

    # Issue 241: on a busy server the event loop hears a run's end late, so a caller whose wait ran out just as the run
    # failed on its thread was told it is still running, and its failure was logged as one nobody heard.
    with context("with a call whose work ended on its thread as its caller's wait ran out"):
        with before.each:
            self.logged = LoggedFailures()
            logging.getLogger("harness.mcp.tool_calls").addHandler(self.logged)
            failing = HeldWork(value=None)

            def fail_when_released(call: ToolCall, reporter) -> object:
                failing(call, reporter)
                raise ValueError("no OoadClass at 'ddd-reading'")

            self.calls = _ToolCalls(fail_when_released)

            async def end_as_the_wait_runs_out():
                running = self.calls._start(_call(), None)
                with anyio.fail_after(LONG_SECONDS):
                    while not failing.starts:
                        await anyio.sleep(0.001)
                failing.released.set()
                # The loop is held while the work ends on its thread, as a busy server's loop is, so it has not heard
                # the end when the caller's wait runs out.
                running._worked.wait(LONG_SECONDS)
                try:
                    self.outcome = await running.answer(0)
                except ValueError as failure:
                    self.outcome = failure

            anyio.run(end_as_the_wait_runs_out)

        with after.each:
            logging.getLogger("harness.mcp.tool_calls").removeHandler(self.logged)

        with it("should give the caller the failure, word for word"):
            expect(str(self.outcome)).to(equal("no OoadClass at 'ddd-reading'"))

        with it("should not log the failure as one nobody heard"):
            expect(self.logged.messages).to(equal([]))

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

    # Issue 297: while edits and reads waited 80 s for the graph's hold, they held every worker thread the server runs
    # calls on, and a window's publish, which needs no graph, failed with Failed to fetch.
    with context("with every worker thread for calls held by a call waiting on the graph"):
        with before.each:
            work = GraphWaitingWork()
            calls = _ToolCalls(work, graph_free=lambda call: call.request.tool == "windows.publish")

            async def publish_while_the_graph_is_held():
                anyio.to_thread.current_default_thread_limiter().total_tokens = 1
                await calls.run(_call(), SHORT_SECONDS, None)
                self.published = await calls.run(ToolCall.sent({"window": "graph-1"}, Path("project"), ToolRequest(tool="windows.publish")), PUBLISH_SECONDS, None)
                work.released.set()
                await _until_every_run_ended(calls)

            anyio.run(publish_while_the_graph_is_held)

        with it("should answer a call that needs no graph on a thread of its own"):
            expect(self.published).to(equal("published"))

    # Card bdf717056bba: the long polls the pages hold open took every shared worker thread, so a queue call, a chat's
    # check-in and an edit each waited minutes for one. Card 9a2a36d62c09: a page's wait for news holds no thread at all.
    with context("with fifty pages waiting for news while nothing changes"):
        with before.each:
            self.work = NewsWaitingWork()
            self.calls = _ToolCalls(self.work, waits_for_news=lambda call: call.request.tool == "board.show_after")
            self.answers = []

            async def pages_wait_then_board_changes():
                anyio.to_thread.current_default_thread_limiter().total_tokens = 1
                async with anyio.create_task_group() as pages:
                    for page in range(50):
                        pages.start_soon(self._asked, ToolCall.sent({"version": page}, Path("project"), ToolRequest(tool="board.show_after")))
                    await _until(lambda: self.work.asked >= 50)
                    self.threads_held = _threads_held(self.calls)
                    self.shown = await self.calls.run(ToolCall.sent({}, Path("project"), ToolRequest(tool="queue.show")), PUBLISH_SECONDS, None)
                    self.work.change()

            async def asked(call):
                self.answers.append(await self.calls.run(call, LONG_SECONDS, None))

            self._asked = asked
            anyio.run(pages_wait_then_board_changes)

        with it("should hold no worker thread while they wait"):
            expect(self.threads_held).to(equal(0))

        with it("should answer a quick call at once"):
            expect(self.shown).to(equal("answered"))

        with it("should answer every page once the board changes"):
            expect(self.answers).to(equal(["changed"] * 50))

    with context("with a page waiting for news when nothing changes before its wait runs out"):
        with it("should answer the page as it stands"):
            work = NewsWaitingWork()
            calls = _ToolCalls(work, waits_for_news=lambda call: call.request.tool == "board.show_after")
            answer = anyio.run(calls.run, ToolCall.sent({"version": 1, "wait_seconds": SHORT_SECONDS}, Path("project"), ToolRequest(tool="board.show_after")), LONG_SECONDS, None)
            expect(answer).to(equal("unchanged"))

    # Card bdf717056bba: the chat bar's check of each edited file, a call that may take minutes, ran 500 to 2,300 s each
    # on the dev lane, handed over by the stable lane; forty of them held every shared thread, and every chat's queue
    # call waited for one.
    with context("with every shared worker thread held by calls that may take minutes"):
        with before.each:
            work = LongCheckingWork()
            calls = _ToolCalls(work, is_long=lambda call: call.request.tool == "session.check_changed_artifact")

            async def queue_call_while_edits_are_checked():
                anyio.to_thread.current_default_thread_limiter().total_tokens = 1
                await calls.run(ToolCall.sent({"path": "tool_calls.py"}, Path("project"), ToolRequest(tool="session.check_changed_artifact")), SHORT_SECONDS, None)
                self.shown = await calls.run(ToolCall.sent({}, Path("project"), ToolRequest(tool="queue.show")), PUBLISH_SECONDS, None)
                work.released.set()
                await _until_every_run_ended(calls)

            anyio.run(queue_call_while_edits_are_checked)

        with it("should answer a quick call on a shared thread the long calls leave free"):
            expect(self.shown).to(equal("answered"))

    # Card df0c5c00a5f9: the stable lane hands a worktree chat's calls to the dev lane. While the dev lane answered
    # nothing, forty check-ins handed over held every shared thread of the stable lane, and no chat of either lane had a
    # call answered or its tools listed. Card 9a2a36d62c09: a call handed over holds no thread while it waits.
    with context("with fifty calls handed to another lane that answers nothing, beside fifty pages waiting for news"):
        with before.each:
            self.lane = StuckLane()
            self.work = NewsWaitingWork()
            self.calls = _ToolCalls(self.work, waits_for_news=lambda call: call.request.tool == "board.show_after", other_lane_of=self.lane.of, answered_on=self.lane.answered)

            async def own_call_while_the_other_lane_answers_nothing():
                anyio.to_thread.current_default_thread_limiter().total_tokens = 1
                async with anyio.create_task_group() as waiting:
                    for chat in range(50):
                        waiting.start_soon(self.calls.run, ToolCall.sent({}, Path(f"worktree-{chat}"), ToolRequest(tool="chat.check_in")), LONG_SECONDS, None)
                        waiting.start_soon(self.calls.run, ToolCall.sent({"version": chat}, Path("project"), ToolRequest(tool="board.show_after")), LONG_SECONDS, None)
                    await _until(lambda: len(self.lane.handed) >= 50 and self.work.asked >= 50)
                    self.threads_held = _threads_held(self.calls)
                    self.cause = [run.awaiting for run in self.calls._running if run.call.request.tool == "chat.check_in"][0]
                    self.shown = await self.calls.run(ToolCall.sent({}, Path("project"), ToolRequest(tool="queue.show")), PUBLISH_SECONDS, None)
                    self.lane.released.set()
                    self.work.change()

            anyio.run(own_call_while_the_other_lane_answers_nothing)

        with it("should hold no worker thread for the calls handed over or the pages"):
            expect(self.threads_held).to(equal(0))

        with it("should answer a call of its own at once"):
            expect(self.shown).to(equal("answered"))

        with it("should hand each call over once"):
            expect(len(self.lane.handed)).to(equal(50))

        with it("should name the work on the other lane as what a call handed over waits for"):
            expect(self.cause).to(equal("the work of chat.check_in on the dev lane"))

    with context("with every shared worker thread held by a call that never ends"):
        with before.each:
            work = RestartingWork()
            calls = _ToolCalls(work, runs_alone=lambda call: call.request.tool == "cdd.restart")

            async def restart_while_a_call_hangs():
                anyio.to_thread.current_default_thread_limiter().total_tokens = 1
                await calls.run(_call(), SHORT_SECONDS, None)
                self.restarted = await calls.run(ToolCall.sent({}, Path("project"), ToolRequest(tool="cdd.restart")), PUBLISH_SECONDS, None)
                work.released.set()
                await _until_every_run_ended(calls)

            anyio.run(restart_while_a_call_hangs)

        with it("should answer a restart on a thread of its own"):
            expect(self.restarted).to(equal("restarted"))

    with context("with a call still waiting for a worker thread beside one running"):
        with before.each:
            work = HeldWork()
            calls = _ToolCalls(work)

            async def ask_what_runs_beside():
                anyio.to_thread.current_default_thread_limiter().total_tokens = 1
                await calls.run(_call({"paths": ["first"]}), SHORT_SECONDS, None)
                await calls.run(_call({"paths": ["second"]}), SHORT_SECONDS, None)
                first = next(running for running in calls._running if running.call.arguments == {"paths": ["first"]})
                self.beside = [run.name for run in first.beside]
                work.released.set()
                await _until_every_run_ended(calls)

            anyio.run(ask_what_runs_beside)

        with it("should not name the waiting call as running beside it, since it holds nothing yet"):
            expect(self.beside).to(equal([]))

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

    # cdd.restart was told to its chat as cut off in 11 restarts of the dev lane on 2026-12-19 (~/.cdd/dev/server.log
    # line 434646): the server it retires asks itself to stop once the restart's work has returned, before the event
    # loop has heard the run end, so the restart that succeeded was answered "call it again".
    with context("with a call whose work has returned, not yet heard by the event loop, when the server is about to be stopped"):
        with before.each:
            async def cut_off_once_worked():
                async with anyio.create_task_group() as callers:
                    async def call() -> None:
                        self.heard = await self.calls.run(_call(), LONG_SECONDS, None)

                    callers.start_soon(call)
                    await anyio.sleep(STARTED_SECONDS)
                    self.work.released.set()
                    # Held on the loop, so the run's end is not yet heard when the server cuts its calls off.
                    self.work.finished.wait(LONG_SECONDS)
                    time.sleep(STARTED_SECONDS)
                    self.calls.cut_off()

            self.heard = None
            anyio.run(cut_off_once_worked)

        with it("should answer its caller with what the work returned"):
            expect(self.heard).to(equal("written"))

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
with description("the caller of a call that runs on and reports nothing"):
    # Claude Code gave up on a render that said nothing for 300 seconds, and its answer was lost (2026-12-10).
    with it("should hear every so often that it still runs, until it is answered"):
        heard: list[str] = []

        async def say(message: str) -> None:
            heard.append(message)

        async def answered() -> int:
            async with kept_hearing(say, "validate.validate", every=0.001):
                while len(heard) < 2:
                    await anyio.sleep(0.001)
            count = len(heard)
            await anyio.sleep(0.01)
            return count

        count = anyio.run(answered)
        expect([len(heard), heard[0]]).to(equal([count, "validate.validate is still running after 0 s"]))

    with it("should be answered though its connection closed meanwhile"):
        async def closed(_message: str) -> None:
            raise ConnectionError("the caller closed it")

        async def answered() -> str:
            async with kept_hearing(closed, "validate.validate", every=0.001):
                await anyio.sleep(0.01)
            return "answered"

        expect(anyio.run(answered)).to(equal("answered"))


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


def _chat_call(tool: str = "validate.validate") -> ToolCall:
    return ToolCall.sent({"paths": ["src"]}, Path("project"), ToolRequest(tool=tool, answers_a_chat=True))


# Defect #113: one call held a cdd server thread for minutes and every chat's calls timed out, with nobody told why. What
# is told of a call is the server watch's spec; here, what the watch is given of the run. The clock is the spec's own and
# so is the time each thread runs, since Windows counts it only every 16 ms.
with description("a call a chat asked for, watched while it runs") as self:
    with before.each:
        self.ran = 0.0
        self.counted = patch.object(THREAD_WAITS, "seconds_running", lambda thread: self.ran)
        self.counted.start()
        self.clock, self.told = FakeWatchClock(), []
        self.watch = ServerWatch(self.clock)
        self.watch.tell_with(self.told.append)
        self.watch.hold_to([
            Target(self.watch.thread_held(_chat_call()).node_path, SPEED, 10, "one-chat-call"),
            Target(self.watch.answered(_chat_call()).node_path, SPEED, 10, "one-chat-call"),
        ])
        self.work = HeldWork()
        self.calls = _ToolCalls(self.work, self.watch)

        def watched(call: ToolCall, while_it_runs: Callable[[], None], beside: ToolCall | None = None) -> None:
            """Run call until while_it_runs has been done, its caller asking once more for its outcome after."""
            async def outlive():
                calls = [each for each in (beside, call) if each is not None]
                for each in calls:
                    await self.calls.run(each, STARTED_SECONDS, None)
                with anyio.fail_after(LONG_SECONDS):
                    while self.work.starts < len(calls):
                        await anyio.sleep(0.001)
                while_it_runs()
                await self.calls.run(call, STARTED_SECONDS, None)
                self.work.released.set()
                await _until_every_run_ended(self.calls)

            anyio.run(outlive)

        self.watched = watched

        def runs_python(seconds: float) -> None:
            self.ran += seconds
            self.clock.pass_seconds(seconds)

        self.runs_python = runs_python

    with after.each:
        self.counted.stop()

    with it("should keep the seconds it ran Python on its thread once they reach the limit, and tell only of the time it took"):
        with patch.object(watch_module, "logger"):
            self.watched(_chat_call(), lambda: self.runs_python(11))
        kept = sorted((each.action, each.figure) for each in self.watch.breaks)
        expect(kept).to(equal([("validate.validate", 11), ("validate.validate running Python on a cdd server thread", 11)]))
        expect([each.action for each in self.told]).to(equal(["validate.validate"]))

    # Defect #125: a call whose thread only waits holds no interpreter. The person, 2026-12-15: its chat stands still
    # all the same, so it is told once it has waited 10 seconds, as waiting and not as running Python.
    with it("should be told once when its thread only waits, however long"):
        self.watched(_chat_call(), lambda: self.clock.pass_seconds(600))
        expect([(each.action, each.figure, each.is_running) for each in self.told]).to(equal([("validate.validate", 10, True)]))

    with it("should be watched no more once it is over"):
        self.watched(_chat_call(), lambda: None)
        self.ran = 600
        self.clock.pass_seconds(600)
        expect(self.told).to(equal([]))

    # #136: validate was reported as holding the interpreter while it was slowed by another call.
    with it("should leave nothing of its answer in memory once its caller has it"):
        answers = []

        def answer(_call: ToolCall, _reporter) -> object:
            kept = _Answer(["src"])
            answers.append(weakref.ref(kept))
            return kept

        self.calls = _ToolCalls(answer, self.watch)
        gc.disable()  # what only a collection frees stays for hours in a server that is never quiet
        try:
            anyio.run(self.calls.run, _chat_call(), LONG_SECONDS, None)
            expect([each() for each in answers]).to(equal([None]))
        finally:
            gc.enable()

    with it("should be told with the calls running beside it"):
        self.watched(_chat_call(), lambda: self.runs_python(31), beside=ToolCall.sent({}, Path("project"), ToolRequest(tool="board.show")))
        expect(self.told[0].detail).to(contain("Running beside it: board.show"))

    # #207: a call was reported holding the interpreter while the server's warm-up restored a saved graph beside it.
    with it("should be told with the runs in the background beside it"):
        def beside_the_warm_up():
            with BACKGROUND_RUNS.running("warm-open-sessions"):
                self.runs_python(31)

        self.watched(_chat_call(), beside_the_warm_up)
        expect(self.told[0].detail).to(contain("warm-open-sessions"))
