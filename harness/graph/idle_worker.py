"""IdleWorkerStop. A graph's kept worker stopped once it has had no order for ``IDLE_WORKER_SECONDS``.

A kept worker holds a whole graph between orders, 1.1 GB restored on this repository and up to 4.4 GB once its orders
have warmed it, so a session nobody works in kept gigabytes for nothing. Stopped, it frees them; the next order starts a
worker of a new generation (*KeptWorkerProcess*), which restores the graph from the graph's saved file, or from the
graph written into the order, in about 10 s, plus about 3 s for its first check with cold caches
(`.sessions/main/memory-breakdown.md`). Two minutes of quiet is worth that wait: the person would rather wait seconds for
a worker than have one hold gigabytes for ten minutes (card c293e45a0c72)."""

from __future__ import annotations

import logging
import threading
import time
import weakref
from collections.abc import Callable
from typing import TYPE_CHECKING

from harness.process.process_ending import PROCESS_ENDING

if TYPE_CHECKING:
    from harness.agent_tools.thread_waits import WaitedTurn
    from harness.agent_tools.worker_process import KeptWorkerProcess

_LOG = logging.getLogger(__name__)

# How long a kept worker may have had no order before it is stopped.
IDLE_WORKER_SECONDS = 2 * 60
# How often the process looks for workers idle that long, so a worker stops within the idle time and one look of it.
SECONDS_BETWEEN_IDLE_CHECKS = 15
# How long closing waits for a look under way to end, past the wait between looks.
SECONDS_TO_END_A_LOOK = 5.0


class IdleWorkerStop:
    """One graph's kept worker, watched for having no order: told when each order ends (``order_ended``), it stops the
    worker once its watcher's idle time has passed since (``stop_if_idle``), but never while a build carries out an order
    on it or waits for its turn of it (builds_running), nor while another holds the worker's turn, so no order loses the
    graph it was made for. Before it stops the worker it has the graph saved (saved_first), by the worker, when its saved
    file is behind it, and stops the worker only once the file holds what the graph holds: the answer the worker gave is
    removed once the graph takes it, so the next worker restores the graph from the saved file, never from the whole
    graph written into its order in the server's interpreter (card a963a4743e81). stopped tells the graph's answers,
    which then stand on what the next worker can read. A worker its holder stopped (``worker_stopped``) is not stopped
    again. Its watcher is the process's (``IDLE_WORKERS``) unless another is given."""

    def __init__(
        self,
        worker: KeptWorkerProcess,
        turn: WaitedTurn,
        builds_running: Callable[[], bool],
        saved_first: Callable[[], bool],
        stopped: Callable[[], None],
        watched_by: IdleWorkers | None = None,
    ) -> None:
        self._worker = worker
        self._turn = turn
        self._builds_running = builds_running
        self._saved_first = saved_first
        self._stopped = stopped
        self._watched_by = watched_by if watched_by is not None else IDLE_WORKERS
        # When the worker's last order ended, on the clock order_ended is given; none while it holds no graph to free.
        self._last_order_at: float | None = None

    def order_ended(self, now: float) -> None:
        """Count the idle time from now, when an order the worker carried out ended, and have the watcher look at it."""
        self._last_order_at = now
        self._watched_by.watch(self)

    def worker_stopped(self) -> None:
        """Note that the worker's holder stopped it, so it holds no graph to free until its next order ends."""
        self._last_order_at = None

    def stop_if_idle(self, now: float) -> bool:
        """Stop the worker when it has had no order for the idle time by now, no build runs on it or waits for it, and
        the graph's saved file holds what the graph holds, saved first when it was behind; whether it stopped it. The
        save is made before the worker's turn is taken, since it takes the graph's reads, which come before the turn. A
        save that fails, as on a full disk, a graph that could not be saved, a stop that fails, or answers that fail to
        be told, leave the worker counted idle, so the next look tries again: stopping a worker already stopped does
        nothing, and the answers are told then."""
        if self._last_order_at is None or now - self._last_order_at < self._watched_by.idle_seconds:
            return False
        if self._builds_running() or not self._saved_before_stop():
            return False
        if self._last_order_at is None or self._builds_running() or not self._turn.acquire(blocking=False):
            return False
        try:
            self._worker.stop()
            self._stopped()
            self._last_order_at = None
        finally:
            self._turn.release()
        return True


    def _saved_before_stop(self) -> bool:
        """Whether the graph's saved file holds the graph. A save that fails because the worker was stopped meanwhile by
        its holder (``worker_stopped``) is no failure: there is nothing left to stop, so the answer is no."""
        from harness.graph.graph_build import GraphBuildFailed  # graph_build imports this module, so only at the call

        try:
            return self._saved_first()
        except GraphBuildFailed:
            if self._last_order_at is None:
                return False
            raise


class IdleWorkers:
    """Every kept worker of this process watched for having no order for idle_seconds, looked at every
    seconds_between_looks by one thread of its own, started with the first worker watched, on clock's time. A worker
    whose stop fails is logged and tried again at the next look, so one failure never ends the looking. Closed as the
    process ends or is about to be stopped (``close``), it ends its thread and starts none, until a stop called off opens
    it again (``open_again``). A worker's graph let go of is no longer watched. The process keeps one
    (``IDLE_WORKERS``)."""

    def __init__(
        self,
        idle_seconds: float = IDLE_WORKER_SECONDS,
        seconds_between_looks: float = SECONDS_BETWEEN_IDLE_CHECKS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.idle_seconds = idle_seconds
        self._seconds_between_looks = seconds_between_looks
        self._clock = clock
        self._watched: weakref.WeakSet[IdleWorkerStop] = weakref.WeakSet()
        self._lock = threading.Lock()
        self._looking: threading.Thread | None = None
        # Set to end the thread looking now; each thread is given its own, so one closed never ends the next.
        self._ending = threading.Event()
        self._closed = False

    @property
    def looking(self) -> threading.Thread | None:
        """The thread looking for idle workers, none while nothing is watched or it is closed."""
        return self._looking

    def watch(self, idle: IdleWorkerStop) -> None:
        with self._lock:
            self._watched.add(idle)
            self._start_looking()

    def stop_idle(self, now: float) -> None:
        """Stop each watched worker that has had no order for the idle time by now, logging a stop that fails."""
        with self._lock:
            watched = list(self._watched)
        for idle in watched:
            self._stop_if_idle(idle, now)

    def close(self) -> None:
        """End the thread looking, waiting for a look under way, and start none until opened again."""
        with self._lock:
            self._closed = True
            looking, self._looking = self._looking, None
            self._ending.set()
        if looking is not None and looking is not threading.current_thread():
            looking.join(self._seconds_between_looks + SECONDS_TO_END_A_LOOK)

    def open_again(self) -> None:
        """Look again, as a stop that never came leaves the process running, at once when a worker is watched."""
        with self._lock:
            self._closed = False
            if len(self._watched) > 0:
                self._start_looking()

    def _start_looking(self) -> None:
        if self._closed or self._looking is not None:
            return
        self._ending = threading.Event()
        self._looking = threading.Thread(target=self._look, args=(self._ending,), name="idle graph workers", daemon=True)
        self._looking.start()

    def _look(self, ending: threading.Event) -> None:
        while not ending.wait(self._seconds_between_looks):
            self.stop_idle(self._clock())

    def _stop_if_idle(self, idle: IdleWorkerStop, now: float) -> None:
        try:
            idle.stop_if_idle(now)
        except Exception:  # noqa: BLE001 - the thread looking logs what no caller is left to catch, and looks again.
            _LOG.exception("Stopping an idle graph worker failed; it is tried again at the next look")


IDLE_WORKERS = IdleWorkers()
# The thread ends with the process, and before a stop that may end it at once; a stop called off looks again.
PROCESS_ENDING.before_ending(IDLE_WORKERS.close)
PROCESS_ENDING.when_stopping(IDLE_WORKERS.close)
PROCESS_ENDING.when_stop_called_off(IDLE_WORKERS.open_again)
