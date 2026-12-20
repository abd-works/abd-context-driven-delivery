"""Tool calls running on worker threads, kept by what was asked, so a slow call is never started twice.

A worker thread cannot be stopped. A call that outlives its time limit therefore keeps running: its caller hears that
it is still running, an identical call made after that waits for the same run instead of starting a second one, and the
outcome, its value or its failure, waits for the next identical call to collect it, however long that call is in coming.
An identical call made while the first is still within its time limit runs again, so it answers from anything that
changed after the first began."""
from __future__ import annotations

import asyncio
import logging
import threading
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any

import anyio

from harness.agent_tools.news_wait import NEWS_WAITS, NothingNewYet
from harness.agent_tools.thread_waits import BACKGROUND_RUNS, THREAD_WAITS
from harness.agent_tools.tool_call import ToolCall
from harness.installation.data_class import SentValue
from harness.mcp.server_watch import SERVER_WATCH, RunBeside, ServerWatch
from harness.metrics.watch import WatchedAction

logger = logging.getLogger(__name__)


def failed_line(tool: str, failure: BaseException, when: str = "") -> str:
    """The line the server's log says tool failed under, when it did, with the failure's type and text on it: a count of
    the log's failures reads that one line, and with only "MCP tool step.rename failed" on it, 23 story node tools were
    counted as failing with no error, the error left many lines below in the traceback (card d5c47813ab39)."""
    return f"MCP tool {tool} failed{when}: {type(failure).__name__}: {failure}"

Reporter = Callable[[str], None]
# What answers a call on its worker thread, with a reporter for its progress: the value its operation returns, which the
# server sends as data (a string as it is, anything else as JSON).
ToolWork = Callable[[ToolCall, Reporter], SentValue]
# The lane that answers a call instead of this server, as the dev lane answers a worktree chat's calls the stable lane
# hands it: worked out once per call, on a worker thread; none when this server answers it.
OtherLaneOf = Callable[[ToolCall], Any]
# The other lane's answer to a call, awaited on the event loop: no thread waits for it. The callable it is given is called
# once the other lane has the call, its request sent on a connection made.
AnsweredOn = Callable[[Any, ToolCall, Callable[[], None]], Awaitable[SentValue]]
# The fewest seconds between two progress reports a caller hears; the reports in between are dropped.
_REPORT_SECONDS = 0.25
# How often a caller waiting for an answer hears that its call still runs, well under the five minutes Claude Code waits
# for a word.
_HEARS_AFTER_SECONDS = 60.0


class ThrottledReporter:
    """Passes a tool's progress reports on to reporter, at most one each quarter second; the reports in between are
    dropped. A graph build reports each node it checks, and every report a caller hears is a message the event loop
    sends, so passing on every one would keep the loop from answering anyone else."""

    def __init__(self, reporter: Reporter, seconds: float = _REPORT_SECONDS) -> None:
        self._reporter = reporter
        self._seconds = seconds
        self._last = -seconds

    def __call__(self, message: str) -> None:
        now = time.monotonic()
        if now - self._last < self._seconds:
            return
        self._last = now
        self._reporter(message)


@asynccontextmanager
async def kept_hearing(say: Callable[[str], Awaitable[None]] | None, tool: str, every: float = _HEARS_AFTER_SECONDS) -> AsyncIterator[None]:
    """Have say tell the caller, every so many seconds while the block waits for tool's answer, that tool still runs: a
    tool that reports nothing for five minutes is otherwise given up on by Claude Code, and its answer lost. A caller
    that hears no progress has no say."""
    if say is None:
        yield
        return
    began = time.monotonic()

    async def told() -> None:
        while True:
            await asyncio.sleep(every)
            try:
                await say(f"{tool} is still running after {time.monotonic() - began:.0f} s")
            except Exception as closed:  # whatever a connection its caller closed raises, the call itself goes on
                logger.info("the caller of %s no longer hears it: %s", tool, closed)
                return

    telling = asyncio.create_task(told())
    try:
        yield
    finally:
        telling.cancel()


class ToolCallStopped(Exception):
    """The server stopped while a tool call was still running on its worker thread, as a restart for a repin or an
    install stops it once its wait for the running calls runs out (issue 119)."""

    def __init__(self, tool: str) -> None:
        super().__init__(
            f"{tool} was cut off before it finished, because the cdd server restarted for a repin or an install. "
            f"Nothing of it was kept: call it again once the server is back, in a minute."
        )
        self.tool = tool


# The worker threads kept for calls that need no knowledge graph, apart from the 40 every other call shares: enough for
# every window of a few projects to publish and join at once.
GRAPH_FREE_THREADS = 16
# The worker threads kept for calls that may take minutes (``@long_call``), such as a graph read, a validate, or the chat
# bar's check of each file an agent edits, apart from the shared ones: forty such checks of one checkout, 500 to 2,300 s
# each, held every shared thread of the dev lane, and every chat's queue call, check-in and edit waited for one (card
# bdf717056bba). Beyond these a long call waits for the one before it, never a quick call for it.
LONG_CALL_THREADS = 24


@dataclass(frozen=True)
class _StillRunning:
    """The answer to a caller whose call outlived the seconds it waited."""

    tool: str
    seconds: float

    @property
    def message(self) -> str:
        tool = self.tool
        return (
            f"{tool} is still running after {self.seconds:g} seconds; it was not started again. Call {tool} "
            "again with the same arguments to get its result: an identical call waits for the run already going "
            "instead of starting another."
        )

    @property
    def structured(self) -> dict[str, dict[str, object]]:
        """The same answer as data, beside the message: a client tells a call still running by this field, never by
        reading the message's words, which an agent reads and which may be reworded. The data carries the message too,
        since a client such as Claude Code shows an agent the data in place of the text."""
        return {"still_running": {"tool": self.tool, "seconds": self.seconds, "message": self.message}}


class _RunningCall:
    """One run of a tool on a worker thread, and its outcome once it ends: the value the run returned, or the failure it
    raised, which a waiting caller hears raised as it was. A run the server stopped before it ended failed with
    *ToolCallStopped*."""

    def __init__(self, call: ToolCall, reporter: Reporter | None, beside: Callable[[_RunningCall], list[RunBeside]]) -> None:
        self.call = call
        self._beside = beside
        self.callers_waiting = 0
        self._ended = anyio.Event()
        self._reporter = reporter
        self._task: asyncio.Task | None = None
        self._watched: tuple[WatchedAction, ...] = ()
        self._is_cut_off = False
        # The worker thread running the work, while it does, how long that thread had run before, and how long the work
        # ran on it once over: the thread takes another call then.
        self.thread: int | None = None
        self._ran_before = 0.0
        self._ran_for = 0.0
        # What the run awaits on the event loop, holding no thread, as a call the other lane answers awaits its reply, as
        # the cause the watch names.
        self.awaiting = ""
        # Set on the worker thread once the work has returned or raised, before the event loop hears the run ended,
        # which a busy loop hears seconds later.
        self._worked = threading.Event()

    def report(self, message: str) -> None:
        """Pass a progress report to the caller who started the run, while that caller still waits for it."""
        reporter = self._reporter
        if reporter is not None:
            reporter(message)

    def start(self, answered: Callable[[_RunningCall], Awaitable[SentValue]], on_end: Callable[[_RunningCall], None], watch: ServerWatch) -> None:
        """Answer the call with answered, held by watch to its limit until it ends; on_end hears when the run is over.
        The run is its own task, so a caller that stops waiting does not cancel it."""
        loop = asyncio.get_running_loop()
        self._watched = watch.began(self)
        self._task = loop.create_task(answered(self))
        self._task.add_done_callback(lambda _: self._is_over(on_end))

    def _is_over(self, on_end: Callable[[_RunningCall], None]) -> None:
        for watched in self._watched:
            watched.end()
        on_end(self)

    async def on_thread(self, work: Callable[..., Any], *arguments: object, threads: anyio.CapacityLimiter | None = None, ends_run: bool = False) -> Any:
        """work's value for arguments, run on a worker thread, one of threads when given, else of the server's shared
        ones; ends_run says the run is over once work returns or raises, which a stop of the server reads on the thread
        before the event loop hears it (*cut_off*)."""
        return await anyio.to_thread.run_sync(self._held, work, arguments, ends_run, limiter=threads)

    def _held(self, work: Callable[..., Any], arguments: tuple[object, ...], ends_run: bool) -> Any:
        """Run work on this worker thread, noting the thread and how long it had run when the work began."""
        thread = threading.get_ident()
        self._ran_before = THREAD_WAITS.seconds_running(thread)
        # Named last: the watch reads the time before once it sees the thread.
        self.thread = thread
        try:
            value = work(*arguments)
        except NothingNewYet:
            raise
        except BaseException:
            if ends_run:
                self._worked.set()
            raise
        finally:
            self._ran_for += THREAD_WAITS.seconds_running(thread) - self._ran_before
            self.thread = None
        if ends_run:
            self._worked.set()
        return value

    def awaits(self, cause: str) -> None:
        """Say what the run awaits on the event loop, holding no thread, as the cause the watch names when it is slow,
        such as the work of its tool on the other lane once that lane has it (card 4a59321f0013), or that it waited to
        reach that lane before then (card 999bee98868e)."""
        self.awaiting = cause

    def worked(self) -> None:
        """The run's answer has come on the event loop, so a stop of the server from now on lets its caller hear it."""
        self._worked.set()

    @property
    def seconds_held(self) -> float:
        """The seconds the run has held a thread running Python. The time it only waited, on a worker process, on another
        call's build (defect #125), for the interpreter another call holds, or on the event loop, slows no other chat and
        is not counted."""
        thread = self.thread
        return self._ran_for if thread is None else self._ran_for + THREAD_WAITS.seconds_running(thread) - self._ran_before

    @property
    def beside(self) -> list[RunBeside]:
        """Everything else running on the server now."""
        return self._beside(self)

    def end(self) -> None:
        """The run is over, with whatever outcome it had; every caller waiting for it hears it now."""
        self._ended.set()

    def cut_off(self) -> None:
        """The run is over for its callers, since the server is about to be stopped with it still running: every
        caller waiting for it hears that it was cut off, now, while the server can still answer them. A run whose work
        has already returned or raised on its thread is not cut off: the event loop hears it end on one of its next turns
        and its caller hears what it answered, as cdd.restart's chat must hear the restart it asked for succeeded."""
        if self._worked.is_set():
            return
        self._is_cut_off = True
        self._ended.set()

    @property
    def has_ended(self) -> bool:
        return self._ended.is_set()

    @property
    def is_on_its_thread(self) -> bool:
        """Whether its work runs on a worker thread now: not before it got one, nor once it is over."""
        return self.thread is not None

    @property
    def _failure(self) -> BaseException | None:
        """What the run raised; none when it returned."""
        task = self._task
        if self._is_cut_off or task is None or task.cancelled():
            return ToolCallStopped(self.call.request.tool)
        return task.exception()

    def log_unheard_failure(self) -> None:
        """Log the run's failure when no caller is left to hear it, so it is never lost."""
        if self._failure is not None:
            logger.error("%s", failed_line(self.call.request.tool, self._failure, " after its caller stopped waiting"), exc_info=self._failure)

    async def answer(self, seconds: float) -> SentValue | _StillRunning:
        """The outcome, when the run ends within seconds; otherwise ``_StillRunning``. A run whose work has ended on its
        thread when the seconds run out is waited for until the event loop hears it ended, which comes on one of its next
        turns: a busy loop hears it seconds late, and its caller was told it is still running and its failure logged as
        one nobody heard (issue 241)."""
        self.callers_waiting += 1
        try:
            with anyio.move_on_after(seconds):
                await self._ended.wait()
            if self._worked.is_set():
                await self._ended.wait()
        finally:
            self.callers_waiting -= 1
        if not self._ended.is_set():
            self._reporter = None
            return _StillRunning(self.call.request.tool, seconds)
        failure = self._failure
        if failure is not None:
            raise failure
        return self._task.result()


class _ToolCalls:
    """Every tool call whose caller was told it is still running, by call identity, whether its run is still going or
    has ended and keeps its outcome for that caller to collect."""

    def __init__(self, work: ToolWork, watch: ServerWatch = SERVER_WATCH, graph_free: Callable[[ToolCall], bool] | None = None,
                 waits_for_news: Callable[[ToolCall], bool] | None = None, runs_alone: Callable[[ToolCall], bool] | None = None,
                 is_long: Callable[[ToolCall], bool] | None = None, other_lane_of: OtherLaneOf | None = None,
                 answered_on: AnsweredOn | None = None) -> None:
        # What answers a call on its worker thread, with a reporter for its progress.
        self._work = work
        # Whether a call needs no knowledge graph, so it runs on threads of its own.
        self._graph_free = graph_free or self._is_graph_free
        # Whether a call only waits for news (``@waits_for_news``), so it holds no thread while nothing is new.
        self._waits_for_news = waits_for_news or self._is_waiting_for_news
        # Whether a call must be answered whatever holds every other thread, as a restart must, so it gets a thread of
        # its own each time.
        self._runs_alone = runs_alone or self._is_running_alone
        # Whether a call may take minutes, so it runs on threads of its own and never holds one a quick call needs.
        self._is_long = is_long or self._is_long_call
        # The lane that answers a call instead of this server, and that lane's answer, awaited holding no thread.
        self._other_lane_of = other_lane_of or self._other_lane_answering
        self._answered_on = answered_on or self._answered_by_other_lane
        # The threads kept for each kind of call, made on the event loop that first runs one, with the loop.
        self._kept_threads: dict[str, tuple[asyncio.AbstractEventLoop, anyio.CapacityLimiter]] = {}
        # What holds each run to its limit.
        self._watch = watch
        # The run each caller told its call is still running will ask for again, kept until that caller hears its
        # outcome: an outcome dropped before then is a run started again, which answers "still running" once more.
        self._promised: dict[str, _RunningCall] = {}
        # Every run not yet ended, so a stop of the server can tell their callers they were cut off, and a chat told
        # its call is slow also hears what else was running then.
        self._running: set[_RunningCall] = set()

    async def run(self, call: ToolCall, seconds: float, reporter: Reporter | None) -> SentValue | _StillRunning:
        """The work's value for call, run on a worker thread with reporter for its progress, waiting up to seconds. An
        identical call whose caller was told it is still running joins that run, or collects its outcome once it has
        ended, instead of starting the work again; an identical call still within its time limit does not, because it
        began before whatever changed since, so a read made after a change answers from that change."""
        identity = call.identity
        running = self._promised.get(identity) or self._start(call, reporter)
        try:
            outcome = await running.answer(seconds)
        finally:
            if running.has_ended and self._promised.get(identity) is running:
                del self._promised[identity]
        if isinstance(outcome, _StillRunning):
            self._promised[identity] = running
        return outcome

    def _start(self, call: ToolCall, reporter: Reporter | None) -> _RunningCall:
        running = _RunningCall(call, reporter, self._running_beside)
        self._running.add(running)
        running.start(self._answered, self._end, self._watch)
        return running

    async def _answered(self, running: _RunningCall) -> SentValue:
        """The answer to running's call. Which lane answers it is worked out once, on a worker thread, since it reads the
        lanes' records on disk. A call the other lane answers is handed to it and its reply awaited on the event loop,
        holding no thread (card 9a2a36d62c09). Any other is answered on a worker thread; one that waits for news with
        nothing new yet is awaited on the event loop, holding no thread, and answered again once news comes or its wait
        runs out (*NewsWaits*)."""
        call = running.call
        other_lane = await running.on_thread(self._other_lane_of, call, threads=self._kept("graph-free", GRAPH_FREE_THREADS))
        if other_lane is not None:
            tool, lane = call.request.tool, other_lane.name
            running.awaits(f"it waited to reach the {lane} lane")
            value = await self._answered_on(other_lane, call, lambda: running.awaits(f"the work of {tool} on the {lane} lane"))
            running.worked()
            return value
        return await self._answered_here(call, running.report, running.on_thread)

    async def answered_for_other_lane(self, call: ToolCall) -> SentValue:
        """The answer to a call the other lane handed over, as that lane's chat waits for it: with no time limit, since
        that lane tells its chat when the call outlives its own, and holding no thread while it waits for news."""
        async def on_thread(work: Callable[..., Any], *arguments: object, threads: anyio.CapacityLimiter | None = None, ends_run: bool = False) -> Any:
            return await anyio.to_thread.run_sync(work, *arguments, limiter=threads)

        return await self._answered_here(call, None, on_thread)

    async def _answered_here(self, call: ToolCall, reporter: Reporter | None, on_thread: Callable[..., Awaitable[Any]]) -> SentValue:
        """The answer this server gives call, worked out on a worker thread by on_thread; a call that waits for news
        (``@waits_for_news``) with nothing new yet is awaited on the event loop, holding no thread, and answered again
        once news comes or its wait runs out (*NewsWaits*). Only such a call, which only reads, is answered twice."""
        threads = self.threads_for(call)
        if not self._waits_for_news(call):
            return await on_thread(self._work, call, reporter, threads=threads, ends_run=True)
        try:
            with NEWS_WAITS.awaited_off_the_thread():
                return await on_thread(self._work, call, reporter, threads=threads, ends_run=True)
        except NothingNewYet as nothing_new:
            await NEWS_WAITS.awaited(nothing_new.wait, threads)
        with NEWS_WAITS.answered_now():
            return await on_thread(self._work, call, reporter, threads=threads, ends_run=True)

    def threads_for(self, call: ToolCall) -> anyio.CapacityLimiter | None:
        """The worker threads call runs on: a thread of its own for a restart, which must get through whatever holds the
        rest, as a call that never got a thread left cdd.restart waiting 600 s (card bdf717056bba); threads of their own
        for a call that needs no knowledge graph (``@graph_free``), such as a window's publish or a tool list, so it is
        answered while every shared thread waits for the graph's hold, as 80 s of edits and reads waiting on it once left
        a publish to fail (issue 297); threads of their own for a call that may take minutes (``@long_call``), so long
        work never holds the threads a queue call or a check-in needs; none, the server's shared threads, for any
        other. A call waiting for news holds them only for the moments it looks for news, and a call the other lane
        answers not at all (*_answered*)."""
        if self._runs_alone(call):
            return anyio.CapacityLimiter(1)
        if self._graph_free(call):
            return self._kept("graph-free", GRAPH_FREE_THREADS)
        if self._is_long(call):
            return self._kept("long", LONG_CALL_THREADS)
        return None

    def _kept(self, kind: str, count: int) -> anyio.CapacityLimiter:
        """The count threads kept for kind of call on the running event loop."""
        loop = asyncio.get_running_loop()
        kept = self._kept_threads.get(kind)
        if kept is None or kept[0] is not loop:
            kept = self._kept_threads[kind] = (loop, anyio.CapacityLimiter(count))
        return kept[1]

    @property
    def runs(self) -> list[_RunningCall]:
        """Every run not yet ended."""
        return list(self._running)

    def cut_off(self) -> None:
        """Tell the caller of every run still going that it was cut off, as the server is about to be stopped with it
        running: a caller left waiting would hear nothing but a closed connection, and a chat that hears nothing waits
        on (issue 119)."""
        running, self._running = self._running, set()
        for run in running:
            run.cut_off()

    def _running_beside(self, running: _RunningCall) -> list[RunBeside]:
        """The other calls running now, and the runs in the background: any of them may be what running waits for, or
        what holds the interpreter it needs. A call that holds no thread, waiting for a worker thread, for news or for
        the other lane, holds nothing: named, an edit that never got a thread was told as the cause of every call behind
        it (card bdf717056bba)."""
        others = [other for other in list(self._running) if other is not running and other.is_on_its_thread]
        calls = [RunBeside(other.call.request.tool, other.seconds_held, self._watch.is_held_to_target(other.call)) for other in others]
        return calls + [RunBeside(run.name, run.seconds_held) for run in BACKGROUND_RUNS.now]

    def _is_graph_free(self, call: ToolCall) -> bool:
        host = call.request.mcp_host
        return host is not None and host.checkout_toolsets.is_graph_free(call.request.tool)

    def _is_waiting_for_news(self, call: ToolCall) -> bool:
        host = call.request.mcp_host
        return host is not None and host.checkout_toolsets.waits_for_news(call.request.tool)

    def _is_long_call(self, call: ToolCall) -> bool:
        host = call.request.mcp_host
        return host is not None and host.checkout_toolsets.is_long_call(call.request.tool)

    def _other_lane_answering(self, call: ToolCall) -> Any:
        host = call.request.mcp_host
        return host.other_lane_answering(call) if host is not None else None

    async def _answered_by_other_lane(self, lane: Any, call: ToolCall, handed: Callable[[], None]) -> SentValue:
        return await call.request.mcp_host.answered_by(lane, call, handed)

    def _is_running_alone(self, call: ToolCall) -> bool:
        host = call.request.mcp_host
        return host is not None and host.runs_alone(call.request.tool)

    def _end(self, running: _RunningCall) -> None:
        self._running.discard(running)
        running.end()
        if not running.callers_waiting:
            running.log_unheard_failure()
