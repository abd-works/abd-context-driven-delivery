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
from collections.abc import Callable
from dataclasses import dataclass

import anyio

from harness.agent_tools.thread_waits import BACKGROUND_RUNS, THREAD_WAITS
from harness.agent_tools.tool_call import ToolCall
from harness.installation.data_class import SentValue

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
# The fewest seconds between two progress reports a caller hears; the reports in between are dropped.
_REPORT_SECONDS = 0.25
# How long a chat's call may hold its server thread before that chat is told: every chat shares the server's one
# interpreter, so a call still running Python ten seconds in is holding up every other chat's calls (defect #113; the
# person, 2026-12-11: warn at 10 seconds, or even 5). The time its thread only waits, on a worker process, on another
# call's build or for the interpreter, is not counted (defect #125). A call whose time limit is longer, such as one annotated ``@long_call``,
# is given its own limit.
SLOW_CALL_SECONDS = 10.0
# The least of its budget the watch waits before it looks at a run again: one that stands still just under its budget
# would otherwise be looked at without pause.
_LOOK_AGAIN_SHARE = 0.05


@dataclass(frozen=True)
class HeldCall:
    """Another call running on the server when one is reported slow, or a run in the background, such as the server's
    warm-up, named by what it does, and the seconds it has held its thread running Python: the one that held the
    interpreter may be this one, and the call reported only slowed by it (#136, #207)."""

    tool: str
    seconds: float


Teller = Callable[[ToolCall, float, list[HeldCall]], None]


class SlowCalls:
    """How the server tells a chat that one of its calls has held a server thread past its budget, so the chat finds
    the cause and fixes it: the one teller the module that reaches chats registers when it is imported
    (``SLOW_CALLS.tell_with(tell)``, harness/chat), so the server tells a chat without importing it. The process keeps
    one (``SLOW_CALLS``); with no teller registered, nobody is told."""

    def __init__(self) -> None:
        self._tell: Teller | None = None

    def tell_with(self, tell: Teller | None) -> Teller | None:
        """Have tell(call, seconds, others) tell call's chat that call held its thread past seconds while others ran
        beside it. Answers the teller it replaces, so a caller that registers its own for a while can put that one
        back."""
        replaced, self._tell = self._tell, tell
        return replaced

    def tell(self, call: ToolCall, seconds: float, others: list[HeldCall]) -> None:
        """Tell call's chat, when a teller is registered. A teller that cannot reach the chat, because the chat has gone
        or its folder cannot be written, is logged, since the server's event loop runs this and must go on answering
        every chat."""
        if self._tell is None:
            return
        try:
            self._tell(call, seconds, others)
        except (OSError, LookupError):
            logger.exception("could not tell chat %s that %s held a server thread past %g seconds", call.chat_id, call.request.tool, seconds)


SLOW_CALLS = SlowCalls()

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


class ToolCallStopped(Exception):
    """The server stopped while a tool call was still running on its worker thread, as a restart for a repin or an
    install stops it once its wait for the running calls runs out (issue 119)."""

    def __init__(self, tool: str) -> None:
        super().__init__(
            f"{tool} was cut off before it finished, because the cdd server restarted for a repin or an install. "
            f"Nothing of it was kept: call it again once the server is back, in a minute."
        )
        self.tool = tool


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

    def __init__(self, call: ToolCall, reporter: Reporter | None) -> None:
        self.call = call
        self.callers_waiting = 0
        self._ended = anyio.Event()
        self._reporter = reporter
        self._task: asyncio.Task | None = None
        self._watch: asyncio.TimerHandle | None = None
        self._is_cut_off = False
        # The worker thread running the work, once it starts, and how long it had run by then.
        self._thread: int | None = None
        self._ran_before = 0.0

    def report(self, message: str) -> None:
        """Pass a progress report to the caller who started the run, while that caller still waits for it."""
        reporter = self._reporter
        if reporter is not None:
            reporter(message)

    def start(self, work: ToolWork, on_end: Callable[[_RunningCall], None], on_slow: Callable[[_RunningCall, float], None], budget: float) -> None:
        """Run work on a worker thread; on_end hears when the run is over, and on_slow once it has held its thread for
        budget seconds (``seconds_held``). The run is its own task, so a caller that stops waiting does not cancel it."""
        loop = asyncio.get_running_loop()
        self._task = loop.create_task(anyio.to_thread.run_sync(self._run, work))
        self._watch = loop.call_later(budget, self._check_held, loop, on_slow, budget)
        self._task.add_done_callback(lambda _: (self._watch.cancel(), on_end(self)))

    def _run(self, work: ToolWork) -> SentValue:
        """Run work on this worker thread, noting the thread and how long it had run when the work began."""
        thread = threading.get_ident()
        self._ran_before = THREAD_WAITS.seconds_running(thread)
        # Named last: the watch reads the time before once it sees the thread.
        self._thread = thread
        return work(self.call, self.report)

    @property
    def seconds_held(self) -> float:
        """The seconds the run has held its thread running Python. The time its thread only waited, on a worker process,
        on another call's build (defect #125) or for the interpreter another call holds, slows no other chat and is not
        counted."""
        if self._thread is None:
            return 0.0
        return THREAD_WAITS.seconds_running(self._thread) - self._ran_before

    def _check_held(self, loop: asyncio.AbstractEventLoop, on_slow: Callable[[_RunningCall, float], None], budget: float) -> None:
        """Tell on_slow when the run has held its thread for budget seconds; otherwise look again once it could have."""
        if self.has_ended:
            return
        held = self.seconds_held
        if held >= budget:
            on_slow(self, budget)
            return
        self._watch = loop.call_later(max(budget - held, budget * _LOOK_AGAIN_SHARE), self._check_held, loop, on_slow, budget)

    def end(self) -> None:
        """The run is over, with whatever outcome it had; every caller waiting for it hears it now."""
        self._ended.set()

    def cut_off(self) -> None:
        """The run is over for its callers, since the server is about to be stopped with it still running: every
        caller waiting for it hears that it was cut off, now, while the server can still answer them."""
        self._is_cut_off = True
        self._ended.set()

    @property
    def has_ended(self) -> bool:
        return self._ended.is_set()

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
        """The outcome, when the run ends within seconds; otherwise ``_StillRunning``."""
        self.callers_waiting += 1
        try:
            with anyio.move_on_after(seconds):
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

    def __init__(self, work: ToolWork, budget: float = SLOW_CALL_SECONDS) -> None:
        # What answers a call on its worker thread, with a reporter for its progress.
        self._work = work
        # How long a chat's call may hold its thread before its chat is told, and the tools a chat was told about:
        # each once while the server runs, so one slow tool sends one request, not one per call.
        self._budget = budget
        self._told: set[str] = set()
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
        running = self._promised.get(identity) or self._start(call, reporter, max(self._budget, seconds))
        try:
            outcome = await running.answer(seconds)
        finally:
            if running.has_ended and self._promised.get(identity) is running:
                del self._promised[identity]
        if isinstance(outcome, _StillRunning):
            self._promised[identity] = running
        return outcome

    def _start(self, call: ToolCall, reporter: Reporter | None, budget: float) -> _RunningCall:
        running = _RunningCall(call, reporter)
        self._running.add(running)
        running.start(self._work, self._end, self._held_too_long, budget)
        return running

    def cut_off(self) -> None:
        """Tell the caller of every run still going that it was cut off, as the server is about to be stopped with it
        running: a caller left waiting would hear nothing but a closed connection, and a chat that hears nothing waits
        on (issue 119)."""
        running, self._running = self._running, set()
        for run in running:
            run.cut_off()

    def _held_too_long(self, running: _RunningCall, budget: float) -> None:
        """Tell the chat that asked that its call has held its thread running Python past budget, once for each tool,
        naming the other calls and the runs in the background going on then; a call made in process answers no chat, so
        there is no one to tell."""
        call = running.call
        if not call.request.answers_a_chat or call.request.tool in self._told:
            return
        self._told.add(call.request.tool)
        others = [HeldCall(other.call.request.tool, other.seconds_held) for other in list(self._running) if other is not running and not other.has_ended]
        background = [HeldCall(run.name, run.seconds_held) for run in BACKGROUND_RUNS.now]
        SLOW_CALLS.tell(call, budget, others + background)

    def _end(self, running: _RunningCall) -> None:
        self._running.discard(running)
        running.end()
        if not running.callers_waiting:
            running.log_unheard_failure()
