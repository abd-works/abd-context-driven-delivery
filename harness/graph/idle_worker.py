"""IdleWorkerStop. A graph's kept worker stopped once it has had no order for ``IDLE_WORKER_SECONDS``.

A kept worker holds a whole graph between orders, 1.1 GB restored on this repository and up to 4.4 GB once its orders
have warmed it, so a session nobody works in kept gigabytes for nothing. Stopped, it frees them; the next order starts a
worker of a new generation (*KeptWorkerProcess*), which restores the graph from the graph's saved file, or from the
graph written into the order, in about 10 s, plus about 3 s for its first check with cold caches
(`.sessions/main/memory-breakdown.md`). Ten minutes pays that at most once every ten minutes of quiet."""

from __future__ import annotations

import threading
import time
import weakref
from collections.abc import Callable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.agent_tools.thread_waits import WaitedTurn
    from harness.agent_tools.worker_process import KeptWorkerProcess

# How long a kept worker may have had no order before it is stopped.
IDLE_WORKER_SECONDS = 10 * 60
# How often the process looks for workers idle that long.
SECONDS_BETWEEN_IDLE_CHECKS = 60


class IdleWorkerStop:
    """One graph's kept worker, watched for having no order: told when each order ends (``order_ended``), it stops the
    worker once the idle time has passed since (``stop_if_idle``), but never while a build carries out an order on it or
    waits for its turn of it (builds_running), nor while another holds the worker's turn, so no order loses the graph it
    was made for. stopped tells the graph's answers, which then stand on what the next worker can read."""

    def __init__(self, worker: KeptWorkerProcess, turn: WaitedTurn, builds_running: Callable[[], bool], stopped: Callable[[], None]) -> None:
        self._worker = worker
        self._turn = turn
        self._builds_running = builds_running
        self._stopped = stopped
        # When the worker's last order ended, on the clock order_ended is given; none while it holds no graph to free.
        self._last_order_at: float | None = None

    def order_ended(self, now: float) -> None:
        """Count the idle time from now, when an order the worker carried out ended, and have the process look at it."""
        self._last_order_at = now
        IDLE_WORKERS.watch(self)

    def stop_if_idle(self, now: float) -> bool:
        """Stop the worker when it has had no order for the idle time by now and no build runs on it or waits for it;
        whether it stopped it."""
        if self._last_order_at is None or now - self._last_order_at < IDLE_WORKER_SECONDS:
            return False
        if self._builds_running() or not self._turn.acquire(blocking=False):
            return False
        try:
            self._worker.stop()
            self._last_order_at = None
            self._stopped()
        finally:
            self._turn.release()
        return True


class IdleWorkers:
    """Every kept worker of this process watched for having no order, looked at once a minute on one thread of its own,
    started with the first worker watched. A worker's graph let go of is no longer watched. The process keeps one
    (``IDLE_WORKERS``)."""

    def __init__(self) -> None:
        self._watched: weakref.WeakSet[IdleWorkerStop] = weakref.WeakSet()
        self._lock = threading.Lock()
        self._looking: threading.Thread | None = None

    def watch(self, idle: IdleWorkerStop) -> None:
        with self._lock:
            self._watched.add(idle)
            if self._looking is None:
                self._looking = threading.Thread(target=self._look, name="idle graph workers", daemon=True)
                self._looking.start()

    def stop_idle(self, now: float) -> None:
        """Stop each watched worker that has had no order for the idle time by now."""
        with self._lock:
            watched = list(self._watched)
        for idle in watched:
            idle.stop_if_idle(now)

    def _look(self) -> None:
        while True:
            time.sleep(SECONDS_BETWEEN_IDLE_CHECKS)
            self.stop_idle(time.monotonic())


IDLE_WORKERS = IdleWorkers()
