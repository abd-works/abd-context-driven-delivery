"""ThreadWaits: the seconds each thread has spent waiting, rather than running Python, so the cdd server's server watch
tells a call that holds the interpreter every chat shares from one that only waits.

A call that answers a chat runs a graph build in a worker process (*WorkerProcess*) and waits for it, or waits for the
lock another call's build holds (*WaitedLock*). A waiting thread gives up the interpreter, so it slows no other chat;
the watch counts only the time a call's thread was not waiting (defect #125)."""

from __future__ import annotations

import ctypes
import sys
import threading
import time
from contextlib import AbstractContextManager, contextmanager
from typing import Callable, Iterable, Iterator, TypeVar

if sys.platform == "win32":
    from ctypes import wintypes

from harness.agent_tools.progress import report_progress
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall

# How often a call waiting for another tells its own caller what it waits on: a client hears nothing else while it
# waits, and Claude Code gives up on a call it has heard nothing from for five minutes.
WAIT_REPORT_SECONDS = 10.0
# How many items a run in the background goes through between two pauses (``BackgroundRuns.through``), and how long it
# pauses: a few milliseconds of Python, then a millisecond in which every thread waiting for the interpreter, such as a
# call between two file reads, takes it. Without the pause each such thread waits out the switch interval, 5 ms, after
# every system call it makes, and a call making 3 000 of them, as board.overview does, took 30 s beside the warm-up of
# a large saved graph (#207).
GIVE_WAY_EVERY = 1_000
GIVE_WAY_SECONDS = 0.001
# The longest a run in the background goes on between two pauses, whatever the batch: a call that comes back from a
# system call while the run holds the interpreter waits for it, so the run holds it only a couple of milliseconds.
GIVE_WAY_AFTER_SECONDS = 0.002
# A call that began less than this long ago and is running Python, not waiting, goes first: a run in the background waits
# at its next pause until it ends or is older (#211). Three warm reads restoring large saved graphs at a start stretched
# board.overview, a fraction of a second of Python, to over 10 s by the clock. A call still running after it, such as
# one waiting on the very graph the run restores, no longer holds the run back.
CALLS_GO_FIRST_SECONDS = 1.0
# A call older than that still running Python is given most of the interpreter: at each pause the run waits this many
# times as long as it went on since the last, so it runs a tenth of the time beside such a call and still ends, even
# beside a call that waits for it without saying so. Giving way only in a call's first second let one restore of a saved
# graph stretch board.overview, a little longer than a second, past 10 s after a restart (#213).
CALLS_SHARE = 9
# How long no call may have been answered before a run in the background makes a collection walking the whole heap: no
# call can come between the objects such a collection walks, and one of the cdd server's 2 to 3 GB of objects holds every
# chat's call for seconds, so a session's put-off reads settling the heap after a worker's answer held board.overview over
# 10 s (#219). A call coming in between two calls a chat makes a moment apart waits out no collection.
QUIET_SECONDS_BEFORE_HEAP_WALK = 2.0
# How long a run in the background sleeps between two looks at whether a call still goes first.
CALL_LOOK_SECONDS = 0.005
# How often a call waiting for a run in the background to end looks whether that run waits its turn behind another.
TURN_LOOK_SECONDS = 0.05

Item = TypeVar("Item")

# The right Windows asks for to read a thread's times, and how many of the units it counts them in make a second.
_THREAD_QUERY_LIMITED_INFORMATION = 0x0800
_FILETIMES_PER_SECOND = 10_000_000


def _windows_processor_seconds(thread: int) -> float | None:
    """The processor time Windows counts for thread, in its own code and in the system's; none once it has ended."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenThread.restype = wintypes.HANDLE
    handle = kernel.OpenThread(_THREAD_QUERY_LIMITED_INFORMATION, False, thread)
    if not handle:
        return None
    try:
        created, exited, in_system, in_code = (wintypes.FILETIME() for _ in range(4))
        times = (ctypes.byref(each) for each in (created, exited, in_system, in_code))
        if not kernel.GetThreadTimes(wintypes.HANDLE(handle), *times):
            return None
    finally:
        kernel.CloseHandle(wintypes.HANDLE(handle))
    return sum((each.dwHighDateTime << 32) + each.dwLowDateTime for each in (in_system, in_code)) / _FILETIMES_PER_SECOND


def _processor_seconds(thread: int) -> float | None:
    """The seconds thread, one of this process, has had the processor; none on a system that does not tell one thread's
    time to another, such as macOS."""
    if sys.platform == "win32":
        return _windows_processor_seconds(thread)
    if hasattr(time, "pthread_getcpuclockid"):
        return time.clock_gettime(time.pthread_getcpuclockid(thread))
    return None


class ThreadWaits:
    """The seconds each thread has waited, over its whole life, and the wait it is in now. The process keeps one
    (``THREAD_WAITS``): the code that waits marks the wait (``waiting``), and the server watch reads how long the
    thread running a call has waited (``seconds_waited``) and which tool's call it waits behind (``waits_behind``). A
    wait inside another is counted once."""

    def __init__(self) -> None:
        self._guard = threading.Lock()
        # The seconds each thread waited in the waits it has ended.
        self._ended: dict[int, float] = {}
        # The wait each thread is in now: when it began, and how many waits deep the thread is.
        self._now: dict[int, tuple[float, int]] = {}
        # What answers, for each thread waiting for a lock, the tool whose call holds that lock.
        self._held_by: dict[int, Callable[[], str]] = {}

    @contextmanager
    def waiting(self, held_by: Callable[[], str] | None = None) -> Iterator[None]:
        """Count the time this thread spends inside as waiting; for a lock, held_by answers the tool whose call holds it
        now, empty for none, and for another lane's answer, the call that lane works on."""
        thread = threading.get_ident()
        with self._guard:
            began, depth = self._now.get(thread, (time.perf_counter(), 0))
            self._now[thread] = (began, depth + 1)
            if held_by is not None:
                self._held_by[thread] = held_by
        try:
            yield
        finally:
            with self._guard:
                if held_by is not None:
                    self._held_by.pop(thread, None)
                began, depth = self._now.pop(thread)
                if depth > 1:
                    self._now[thread] = (began, depth - 1)
                else:
                    self._ended[thread] = self._ended.get(thread, 0.0) + time.perf_counter() - began

    def is_waiting(self, thread: int) -> bool:
        """Whether thread is in a wait now."""
        with self._guard:
            return thread in self._now

    def waits_behind(self, thread: int | None) -> str:
        """The tool whose call holds the lock thread waits for now; empty when it waits for no lock, or no call holds
        it."""
        with self._guard:
            held_by = self._held_by.get(thread) if thread is not None else None
        return held_by() if held_by is not None else ""

    def seconds_waited(self, thread: int) -> float:
        """The seconds thread has waited, counting the wait it is in now; compare two readings to time one call."""
        with self._guard:
            waited = self._ended.get(thread, 0.0)
            if thread in self._now:
                waited += time.perf_counter() - self._now[thread][0]
            return waited

    def seconds_running(self, thread: int) -> float:
        """The seconds thread has run, as the system counts its processor time; compare two readings to time one call. A
        thread queueing for the interpreter another call holds, or for the disk, has none, though no code marks that wait:
        counted as running, it had chats sent a fix for a call that was only slowed (#136, #207). Where the system does
        not tell, the time that passes less the waits marked."""
        ran = _processor_seconds(thread)
        return time.perf_counter() - self.seconds_waited(thread) if ran is None else ran


THREAD_WAITS = ThreadWaits()


class BackgroundRun:
    """One long run of Python on a thread that answers no call, such as the warm-up that restores the open sessions'
    graphs as the server starts: what it is, its thread, and the seconds it has held that thread running Python
    (``ThreadWaits.seconds_running``); and whether it gives way only while a call is answered on
    another thread, rather than to every thread alike (``gives_way_to_calls_alone``)."""

    def __init__(self, name: str, gives_way_to_calls_alone: bool = False) -> None:
        self.name = name
        self.gives_way_to_calls_alone = gives_way_to_calls_alone
        self.thread = threading.get_ident()
        self._ran_before = THREAD_WAITS.seconds_running(self.thread)

    @property
    def seconds_held(self) -> float:
        return THREAD_WAITS.seconds_running(self.thread) - self._ran_before


class BackgroundRuns:
    """The long runs of Python the process makes in the background, on threads that answer no call. Every thread shares
    the one interpreter, so such a run slows every call beside it: it gives way to them between batches of what it
    goes through (``through``), and the server watch names it beside the calls running when it tells a chat its
    call was slow, since the run, not the call, may be what held the interpreter (#207); at each pause it also waits
    while a call begun less than a second ago runs Python (#211), and gives most of the interpreter to an older one still
running Python (#213). Runs that restore a saved graph take turns
    (``one_at_a_time``). A thread marks its run (``running``); a run inside another is the outer one. The process keeps
    one (``BACKGROUND_RUNS``)."""

    def __init__(self) -> None:
        self._guard = threading.Lock()
        self._runs: dict[int, BackgroundRun] = {}
        self._depth: dict[int, int] = {}
        # The turn runs that restore a saved graph take one after another (``one_at_a_time``), and the threads waiting
        # for it.
        self._turn = threading.Lock()
        self._turn_waiters: set[int] = set()

    @contextmanager
    def running(self, name: str, gives_way_to_calls_alone: bool = False) -> Iterator[None]:
        """Count what this thread does inside as the background run called name. A run that gives way to calls alone
        pauses only while a call is answered on a thread that is no run in the background, and goes on unpaused beside
        none: a drawing written after an edit's answer, paused a millisecond in every three beside no call, took twice
        as long to catch up (card 64dc09dd646f). Other runs pause whatever is beside them, since a thread answering no
        call, such as a hook's, may be waiting for the interpreter too."""
        thread = threading.get_ident()
        with self._guard:
            if thread not in self._runs:
                self._runs[thread] = BackgroundRun(name, gives_way_to_calls_alone)
            self._depth[thread] = self._depth.get(thread, 0) + 1
        try:
            yield
        finally:
            with self._guard:
                self._depth[thread] -= 1
                if not self._depth[thread]:
                    del self._depth[thread], self._runs[thread]

    def through(self, items: Iterable[Item]) -> Iterable[Item]:
        """items, given way between on a thread running in the background: after every ``GIVE_WAY_EVERY`` of them the
        thread sleeps ``GIVE_WAY_SECONDS``, so the calls waiting for the interpreter run meanwhile. On any other thread,
        such as one answering a call or an edit, items as they are, never paused."""
        if threading.get_ident() not in self._runs:
            return items
        return self._given_way(items)

    @contextmanager
    def one_at_a_time(self) -> Iterator[None]:
        """Hold the background's turn while inside, waiting for it first: the warm reads restoring each open session's
        saved graph as the server starts run one after another, never all at once (#211). The wait counts as waiting."""
        if not self._turn.acquire(blocking=False):
            thread = threading.get_ident()
            with self._guard:
                self._turn_waiters.add(thread)
            try:
                with THREAD_WAITS.waiting():
                    self._turn.acquire()
            finally:
                with self._guard:
                    self._turn_waiters.discard(thread)
        try:
            yield
        finally:
            self._turn.release()

    def joined(self, run: threading.Thread, still_waiting: Callable[[], None], report_seconds: float) -> None:
        """Wait for run, a thread running in the background, to end, calling still_waiting every report_seconds while it
        runs on; stop waiting once run waits for the background's turn (``one_at_a_time``), since what it waits behind is
        another session's restore, which the caller does not need: the caller makes its own graph current itself (#211)."""
        reported = time.monotonic()
        while run.is_alive() and not self._waits_its_turn(run):
            run.join(min(TURN_LOOK_SECONDS, report_seconds))
            if run.is_alive() and time.monotonic() - reported >= report_seconds:
                still_waiting()
                reported = time.monotonic()

    def _waits_its_turn(self, run: threading.Thread) -> bool:
        with self._guard:
            return run.ident in self._turn_waiters

    def _given_way(self, items: Iterable[Item]) -> Iterator[Item]:
        with self._guard:
            calls_alone = self._runs[threading.get_ident()].gives_way_to_calls_alone
        since = time.perf_counter()
        for index, item in enumerate(items, start=1):
            yield item
            went_on = time.perf_counter() - since
            if not index % GIVE_WAY_EVERY or went_on >= GIVE_WAY_AFTER_SECONDS:
                if not calls_alone or self._calls_answered():
                    self._give_way(went_on)
                since = time.perf_counter()

    def _give_way(self, went_on: float = 0.0) -> None:
        """Sleep ``GIVE_WAY_SECONDS``, then for as long as a call goes first (``_calls_go_first``), then, while an older
        call runs Python, ``CALLS_SHARE`` times as long as the run went on, went_on seconds, since its last pause."""
        with THREAD_WAITS.waiting():
            time.sleep(GIVE_WAY_SECONDS)
            while self._calls_go_first():
                time.sleep(CALL_LOOK_SECONDS)
            if self._calls_running():
                time.sleep(went_on * CALLS_SHARE)

    def may_walk_heap(self, quiet_seconds: float | None = None) -> bool:
        """Whether a collection walking the whole heap may be made now (*SettledHeap*), which holds the interpreter in one
        piece no call can come between, on whatever thread it is made: only at a quiet moment, no call answered now on
        any thread, this one included, but those of runs in the background, nor for quiet_seconds before
        (``QUIET_SECONDS_BEFORE_HEAP_WALK`` unless given), whether it runs Python or waits, since a call waiting on a
        worker takes the interpreter back as its answer comes (#219). A call's thread never makes one, as it holds every
        other chat's call too, not only its own: the after-edit check walked the cdd server's heap for 10 s on its own
        thread (#221). A process that answers no call makes one at once."""
        return self.is_quiet(QUIET_SECONDS_BEFORE_HEAP_WALK if quiet_seconds is None else quiet_seconds)

    def is_quiet(self, quiet_seconds: float) -> bool:
        """Whether no call is answered now on any thread but those of runs in the background, running Python or waiting,
        and none ended in the last quiet_seconds: a moment for work no call waits for, such as a drawing written after an
        edit's answer, which the next edit would otherwise wait behind (*WritesAfterAnswer*)."""
        if self._calls_answered():
            return False
        return time.monotonic() - CALLS_BEING_ANSWERED.last_ended >= quiet_seconds

    def _calls_answered(self) -> bool:
        """Whether a call is answered now on a thread that is no run in the background, running Python or waiting."""
        with self._guard:
            background = set(self._runs)
        return any(thread not in background for thread in CALLS_BEING_ANSWERED.threads_answering)

    def _calls_go_first(self) -> bool:
        """Whether a call on another thread, begun less than ``CALLS_GO_FIRST_SECONDS`` ago, is running Python now."""
        return self._calls_running(CALLS_GO_FIRST_SECONDS)

    def _calls_running(self, under: float | None = None) -> bool:
        """Whether a call on another thread, begun less than under seconds ago when under is given, is running Python
        now: a thread waiting, on a worker process or a lock, or one that is itself a run in the background, is not."""
        now = time.monotonic()
        with self._guard:
            background = set(self._runs)
        return any((under is None or now - began < under) and thread not in background and not THREAD_WAITS.is_waiting(thread)
                   for thread, began in CALLS_BEING_ANSWERED.threads_answering.items())

    @property
    def now(self) -> list[BackgroundRun]:
        """The runs going on now, in the order they began."""
        with self._guard:
            return list(self._runs.values())

    def name_of(self, thread: int | None) -> str:
        """The name of the run thread makes in the background now; empty when it makes none."""
        with self._guard:
            run = self._runs.get(thread) if thread is not None else None
        return run.name if run is not None else ""


BACKGROUND_RUNS = BackgroundRuns()


class FirstReads:
    """The time the process spends making a graph current for the first time since it started, such as the read a chat's
    first call on a repository makes, or the server's own as it starts. Whoever waits for one is told that it runs, and
    it comes once, so the server watch leaves its seconds out of what it tells as slow (the person, 2026-12-15). Each
    thread that makes one marks it (``reading``); two at once count once. The process keeps one (``FIRST_READS``); now
    answers the time in seconds."""

    def __init__(self, now: Callable[[], float] = time.monotonic) -> None:
        self._now = now
        self._guard = threading.Lock()
        # The tool whose call each thread making a first read answers; empty for the server's own.
        self._tools: dict[int, str] = {}
        self._ended_seconds = 0.0
        self._began = 0.0

    @contextmanager
    def reading(self) -> Iterator[None]:
        """Count what this thread does inside as a first read; one inside another is the outer one."""
        thread = threading.get_ident()
        with self._guard:
            is_outer = thread not in self._tools
            if not self._tools:
                self._began = self._now()
            if is_outer:
                self._tools[thread] = _tool_of(CALLS_BEING_ANSWERED.current)
        try:
            yield
        finally:
            if is_outer:
                self._ended(thread)

    def _ended(self, thread: int) -> None:
        with self._guard:
            del self._tools[thread]
            if not self._tools:
                self._ended_seconds += self._now() - self._began

    @property
    def seconds(self) -> float:
        """The seconds first reads have gone on since the process started, the one going on now included; compare two
        readings to time those beside one call."""
        with self._guard:
            return self._ended_seconds + (self._now() - self._began if self._tools else 0.0)

    def is_made_by(self, tool: str) -> bool:
        """Whether a call of tool makes a first read now."""
        with self._guard:
            return tool in self._tools.values()


FIRST_READS = FirstReads()


class LockWaiters:
    """The threads waiting now to take one lock, so a run in the background, such as a graph's catch-up after a restart,
    lets them take it first (card 01e03b756548)."""

    def __init__(self) -> None:
        self._guard = threading.Lock()
        self._threads: dict[int, int] = {}

    @property
    def now(self) -> frozenset[int]:
        """The threads waiting now."""
        with self._guard:
            return frozenset(self._threads)

    @contextmanager
    def waiting(self, held_by: Callable[[], str]) -> Iterator[None]:
        """Name this thread as waiting while inside, and count the time as waiting behind the tool held_by answers
        (``THREAD_WAITS``)."""
        thread = threading.get_ident()
        with self._guard:
            self._threads[thread] = self._threads.get(thread, 0) + 1
        try:
            with THREAD_WAITS.waiting(held_by):
                yield
        finally:
            with self._guard:
                self._threads[thread] -= 1
                if not self._threads[thread]:
                    del self._threads[thread]


def _tool_of(call: ToolCall | None) -> str:
    """The tool call calls; empty for none."""
    return call.request.tool if call is not None else ""


def _thread_name(thread: int) -> str:
    """The name of the thread of that ident, or its ident once it has ended."""
    return next((each.name for each in threading.enumerate() if each.ident == thread), str(thread))


class WaitedTurn:
    """A lock taken in turn, never twice by one thread, whose wait counts as the thread waiting: a call that waits its
    turn for a graph's worker, or for the server's turn another call holds while it writes an order or takes an answer,
    holds no interpreter, so the server watch counts the wait as waiting, not as the call running Python. A plain lock
    there made calls that waited a minute for another call's worker read as holding every chat up (#197). It names the
    threads waiting for it (``waiters``)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._waiters = LockWaiters()
        # The call the thread holding the turn was answering as it took it; none while it is free.
        self._holder: ToolCall | None = None

    @property
    def waiters(self) -> frozenset[int]:
        """The threads waiting now to take the turn."""
        return self._waiters.now

    @property
    def held_by(self) -> str:
        """The tool whose call holds the turn; empty when none does."""
        return _tool_of(self._holder)

    def acquire(self, blocking: bool = True) -> bool:
        """Take the turn, waiting for another holder unless blocking is off; whether it was taken."""
        if not self._lock.acquire(blocking=False):
            if not blocking:
                return False
            with self._waiters.waiting(lambda: self.held_by):
                self._lock.acquire()
        self._holder = CALLS_BEING_ANSWERED.current
        return True

    def release(self) -> None:
        self._holder = None
        self._lock.release()

    def locked(self) -> bool:
        """Whether a thread holds the turn."""
        return self._lock.locked()

    def __enter__(self) -> WaitedTurn:
        self.acquire()
        return self

    def __exit__(self, *_exc: object) -> None:
        self.release()


class WaitedLock:
    """A reentrant lock whose taking counts as the thread waiting, for a lock a call holds while a worker process
    builds, such as the one a graph's reads hold while they change it (``GraphReads.changing``): a call that waits for
    another call's build holds no interpreter. A call waiting to take it tells its own caller, every
    ``WAIT_REPORT_SECONDS``, which call holds it and what that call last said it is doing (``waited_for``), so a client
    waiting minutes for another call's whole read of the graph hears progress and does not give up on the call. It names
    the threads waiting to take it (``waiters``)."""

    def __init__(self, report_seconds: float = WAIT_REPORT_SECONDS) -> None:
        self._lock = threading.RLock()
        self._report_seconds = report_seconds
        self._waiters = LockWaiters()
        # How many times the thread holding the lock has taken it, and the call it was answering when it first did.
        self._depth = 0
        self._holder: ToolCall | None = None
        self._holding_thread: int | None = None

    def __enter__(self) -> WaitedLock:
        self.take()
        return self

    def take(self) -> None:
        """Take the lock, waiting for another holder, told to this thread's caller on every report interval
        (``waited_for``). A caller that took it releases it (``release``)."""
        if not self._lock.acquire(blocking=False):
            with self._waiters.waiting(lambda: self.held_by):
                self._waited_for_holder()
        self._taken()

    @property
    def waiters(self) -> frozenset[int]:
        """The threads waiting now to take the lock."""
        return self._waiters.now

    def waiting_in_line(self) -> AbstractContextManager[None]:
        """Name this thread among the threads waiting to take the lock while inside, though it only tries for the lock
        (``take_if_free``, ``take_within``) between other work: a holder running in the background gives way to it as
        to any call waiting (``GraphReads.give_way``). The Story UI's poll, which only tried, was never named, so the
        read of every file held the graph's reads from it for minutes and every poll was refused (card 9b39e3b56078)."""
        return self._waiters.waiting(lambda: self.held_by)

    @property
    def held_by(self) -> str:
        """What holds the lock: the tool whose call holds it, else the run in the background its thread makes, else
        that thread by its name; empty when no thread holds it. The server watch names it as the cause of a call that
        waited for it, which said only that it waited in the lock while the server's own work held it (card 74a760f4e2c9)."""
        thread = self._holding_thread
        if self._holder is not None or thread is None:
            return _tool_of(self._holder)
        return BACKGROUND_RUNS.name_of(thread) or f"the thread {_thread_name(thread)}"

    def _waited_for_holder(self) -> None:
        """Wait for the lock until it is taken, telling the caller what it waits on every report interval."""
        while not self._lock.acquire(timeout=self._report_seconds):
            report_progress(self.waited_for)

    def __exit__(self, *_exc: object) -> None:
        self.release()

    def take_within(self, seconds: float) -> bool:
        """Take the lock, waiting in line for another holder no longer than seconds; whether it was taken. A caller that
        took it releases it (``release``). A short wait tells the caller nothing, as one longer than a report interval
        would."""
        taken = self._lock.acquire(timeout=seconds)
        if taken:
            self._taken()
        return taken

    def take_if_free(self) -> bool:
        """Take the lock when no other thread holds it, never waiting; whether it was taken. A caller that took it
        releases it (``release``)."""
        taken = self._lock.acquire(blocking=False)
        if taken:
            self._taken()
        return taken

    @contextmanager
    def let_go(self) -> Iterator[None]:
        """Let go of the lock wholly while the block runs, however many times this thread took it, then take it back
        as many times, waiting for another holder as ``with`` does; nothing for a thread that does not hold it. A call
        that waits on a worker process while holding the lock lets it go so, and every other call may change what it
        guards meanwhile."""
        if not self.is_held_here:
            yield
            return
        depth, holder = self._depth, self._holder
        for _ in range(depth):
            self.release()
        try:
            yield
        finally:
            for _ in range(depth):
                self.take()
            self._holder = holder

    def release(self) -> None:
        """Let go of the lock this thread took once. A thread that does not hold it fails as the lock does, and the
        count and the holder stay as they were."""
        if not self.is_held_here:
            self._lock.release()
            return
        self._depth -= 1
        if self._depth == 0:
            self._holder = None
            self._holding_thread = None
        self._lock.release()

    def _taken(self) -> None:
        """Count one more taking by the thread that holds the lock, keeping the call it answers when it is the first."""
        self._depth += 1
        if self._depth == 1:
            self._holder = CALLS_BEING_ANSWERED.current
            self._holding_thread = threading.get_ident()

    @property
    def waited_for(self) -> str:
        """What a call waiting for the lock tells its caller: the tool of the call holding it, and what that call last
        said it is doing."""
        holder = self._holder
        if holder is None:
            run = BACKGROUND_RUNS.name_of(self._holding_thread)
            return f"Waiting for {run} to finish with the graph" if run else "Waiting for another change of the graph to finish"
        doing = f": {holder.last_progress}" if holder.last_progress else ""
        return f"Waiting for {holder.request.tool or 'another call'} to finish with the graph{doing}"

    @property
    def is_held_here(self) -> bool:
        """Whether this thread holds the lock now."""
        return self._holding_thread == threading.get_ident()

    @property
    def is_held_elsewhere(self) -> bool:
        """Whether another thread holds the lock now, so taking it would wait; this thread holding it is not."""
        if not self._lock.acquire(blocking=False):
            return True
        self._lock.release()
        return False

    def give_way(self) -> None:
        """Wait until each thread waiting now to take the lock has taken it, as a thread that lets go of the lock and
        means to take it again at once does: a lock let go of and taken again goes to the thread running, and the
        threads waiting would wait on. Called by a thread that does not hold the lock."""
        waiting = self.waiters
        if not waiting:
            return
        with THREAD_WAITS.waiting():
            while waiting & self.waiters:
                time.sleep(GIVE_WAY_SECONDS)
