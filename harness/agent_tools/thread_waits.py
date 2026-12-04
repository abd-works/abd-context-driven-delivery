"""ThreadWaits: the seconds each thread has spent waiting, rather than running Python, so the cdd server's slow-call watch
tells a call that holds the interpreter every chat shares from one that only waits.

A call that answers a chat runs a graph build in a worker process (*WorkerProcess*) and waits for it, or waits for the
lock another call's build holds (*WaitedLock*). A waiting thread gives up the interpreter, so it slows no other chat;
the watch counts only the time a call's thread was not waiting (defect #125)."""

from __future__ import annotations

import threading
import time
from contextlib import contextmanager
from typing import Iterator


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


class WaitedLock:
    """A reentrant lock whose taking counts as the thread waiting, for a lock a call holds while a worker process
    builds, such as the one a graph's reads hold while they change it (``GraphReads.changing``): a call that waits for
    another call's build holds no interpreter."""

    def __init__(self) -> None:
        self._lock = threading.RLock()

    def __enter__(self) -> WaitedLock:
        if not self._lock.acquire(blocking=False):
            with THREAD_WAITS.waiting():
                self._lock.acquire()
        return self

    def __exit__(self, *_exc: object) -> None:
        self.release()

    def take_if_free(self) -> bool:
        """Take the lock when no other thread holds it, never waiting; whether it was taken. A caller that took it
        releases it (``release``)."""
        return self._lock.acquire(blocking=False)

    def release(self) -> None:
        """Let go of the lock this thread took once."""
        self._lock.release()

    @property
    def is_held_elsewhere(self) -> bool:
        """Whether another thread holds the lock now, so taking it would wait; this thread holding it is not."""
        if not self._lock.acquire(blocking=False):
            return True
        self._lock.release()
        return False
