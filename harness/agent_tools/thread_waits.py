"""ThreadWaits: the seconds each thread has spent waiting, rather than running Python, so the cdd server's slow-call watch
tells a call that holds the interpreter every chat shares from one that only waits.

A call that answers a chat runs a graph build in a worker process (*WorkerProcess*) and waits for it, or waits for the
lock another call's build holds (*WaitedLock*). A waiting thread gives up the interpreter, so it slows no other chat;
the watch counts only the time a call's thread was not waiting (defect #125)."""

from __future__ import annotations

import threading
import time
from contextlib import contextmanager
from typing import Callable, Iterator

from harness.agent_tools.progress import report_progress
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall

# How often a call waiting for another tells its own caller what it waits on: a client hears nothing else while it
# waits, and Claude Code gives up on a call it has heard nothing from for five minutes.
WAIT_REPORT_SECONDS = 10.0
# How often a call waiting for the lock unless something becomes true asks again whether it has (``taken_unless``).
UNLESS_ASKED_SECONDS = 0.05


class ThreadWaits:
    """The seconds each thread has waited, over its whole life, and the wait it is in now. The process keeps one
    (``THREAD_WAITS``): the code that waits marks the wait (``waiting``), and the slow-call watch reads how long the
    thread running a call has waited (``seconds_waited``). A wait inside another is counted once."""

    def __init__(self) -> None:
        self._guard = threading.Lock()
        # The seconds each thread waited in the waits it has ended.
        self._ended: dict[int, float] = {}
        # The wait each thread is in now: when it began, and how many waits deep the thread is.
        self._now: dict[int, tuple[float, int]] = {}

    @contextmanager
    def waiting(self) -> Iterator[None]:
        """Count the time this thread spends inside as waiting."""
        thread = threading.get_ident()
        with self._guard:
            began, depth = self._now.get(thread, (time.perf_counter(), 0))
            self._now[thread] = (began, depth + 1)
        try:
            yield
        finally:
            with self._guard:
                began, depth = self._now.pop(thread)
                if depth > 1:
                    self._now[thread] = (began, depth - 1)
                else:
                    self._ended[thread] = self._ended.get(thread, 0.0) + time.perf_counter() - began

    def seconds_waited(self, thread: int) -> float:
        """The seconds thread has waited, counting the wait it is in now; compare two readings to time one call."""
        with self._guard:
            waited = self._ended.get(thread, 0.0)
            if thread in self._now:
                waited += time.perf_counter() - self._now[thread][0]
            return waited


THREAD_WAITS = ThreadWaits()


class WaitedTurn:
    """A lock taken in turn, never twice by one thread, whose wait counts as the thread waiting: a call that waits its
    turn for a graph's worker, or for the server's turn another call holds while it writes an order or takes an answer,
    holds no interpreter, so the slow-call watch counts the wait as waiting, not as the call running Python. A plain lock
    there made calls that waited a minute for another call's worker read as holding every chat up (#197)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()

    def acquire(self, blocking: bool = True) -> bool:
        """Take the turn, waiting for another holder unless blocking is off; whether it was taken."""
        if self._lock.acquire(blocking=False):
            return True
        if not blocking:
            return False
        with THREAD_WAITS.waiting():
            return self._lock.acquire()

    def release(self) -> None:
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
    waiting minutes for another call's whole read of the graph hears progress and does not give up on the call."""

    def __init__(self, report_seconds: float = WAIT_REPORT_SECONDS) -> None:
        self._lock = threading.RLock()
        self._report_seconds = report_seconds
        # How many times the thread holding the lock has taken it, and the call it was answering when it first did.
        self._depth = 0
        self._holder: ToolCall | None = None

    def __enter__(self) -> WaitedLock:
        self.taken_unless(lambda: False)
        return self

    def taken_unless(self, stop: Callable[[], bool]) -> bool:
        """Take the lock, waiting as ``with`` does, unless stop becomes true while this thread waits for it, which it is
        asked every ``UNLESS_ASKED_SECONDS``: whether the lock was taken. A caller that took it releases it
        (``release``). An edit waits so for the graph's reads, and stops waiting once the call holding them builds in a
        worker, which it can make its change beside."""
        if not self._lock.acquire(blocking=False):
            with THREAD_WAITS.waiting():
                if not self._waited_for_unless(stop):
                    return False
        self._taken()
        return True

    def _waited_for_unless(self, stop: Callable[[], bool]) -> bool:
        """Wait for the lock until it is taken or stop is true, telling the caller what it waits on every report
        interval; whether it was taken."""
        reported = time.monotonic()
        while not self._lock.acquire(timeout=min(UNLESS_ASKED_SECONDS, self._report_seconds)):
            if stop():
                return False
            if time.monotonic() - reported >= self._report_seconds:
                report_progress(self.waited_for)
                reported = time.monotonic()
        return True

    def __exit__(self, *_exc: object) -> None:
        self.release()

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
                self.taken_unless(lambda: False)
            self._holder = holder

    def release(self) -> None:
        """Let go of the lock this thread took once."""
        self._depth -= 1
        if self._depth == 0:
            self._holder = None
        self._lock.release()

    def _taken(self) -> None:
        """Count one more taking by the thread that holds the lock, keeping the call it answers when it is the first."""
        self._depth += 1
        if self._depth == 1:
            self._holder = CALLS_BEING_ANSWERED.current

    @property
    def waited_for(self) -> str:
        """What a call waiting for the lock tells its caller: the tool of the call holding it, and what that call last
        said it is doing."""
        holder = self._holder
        if holder is None:
            return "Waiting for another change of the graph to finish"
        doing = f": {holder.last_progress}" if holder.last_progress else ""
        return f"Waiting for {holder.request.tool or 'another call'} to finish with the graph{doing}"

    @property
    def is_held_here(self) -> bool:
        """Whether this thread holds the lock now."""
        return self._lock._is_owned()

    @property
    def is_held_elsewhere(self) -> bool:
        """Whether another thread holds the lock now, so taking it would wait; this thread holding it is not."""
        if not self._lock.acquire(blocking=False):
            return True
        self._lock.release()
        return False
