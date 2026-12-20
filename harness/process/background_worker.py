"""BackgroundWorker. The one thread a process runs its work that is long by nature on, such as counting the rules over
every file: one job after another, in the order they came, so long work never takes more than one thread and never runs
two at once. A job takes the graph's reads only for each small piece of its work, so no call waits on the worker."""

from __future__ import annotations

import logging
import queue
import threading
from typing import Callable

logger = logging.getLogger(__name__)

WORKER_THREAD = "background-worker"


class WorkerJob:
    """One piece of long work given to the worker (``BackgroundWorker.run``): what it is, whether it is still waiting or
    running (``is_alive``), and the failure it ended with, if any. A caller waits for it with ``join``."""

    def __init__(self, name: str, work: Callable[[], None]) -> None:
        self.name = name
        self._work = work
        self._ended = threading.Event()
        self.failure: BaseException | None = None

    def is_alive(self) -> bool:
        return not self._ended.is_set()

    def join(self, seconds: float | None = None) -> None:
        """Wait until the job has ended, or for seconds at most."""
        self._ended.wait(seconds)

    def run(self) -> None:
        try:
            self._work()
        except BaseException as failure:
            # Kept for whoever asks the job: nobody waits on the worker's thread to hear it.
            self.failure = failure
            logger.exception("The background work %s failed", self.name)
        finally:
            self._ended.set()


class BackgroundWorker:
    """The one thread of the process for long work (``WorkerJob``), started with its first job and kept while the
    process lives. The process holds one (``BACKGROUND_WORKER``)."""

    def __init__(self) -> None:
        self._jobs: queue.SimpleQueue[WorkerJob] = queue.SimpleQueue()
        self._guard = threading.Lock()
        self._thread: threading.Thread | None = None

    def run(self, name: str, work: Callable[[], None]) -> WorkerJob:
        """Give work, called name, to the worker, after every job given before it; answer at once with its job."""
        job = WorkerJob(name, work)
        self._jobs.put(job)
        with self._guard:
            if self._thread is None or not self._thread.is_alive():
                self._thread = threading.Thread(target=self._worked, name=WORKER_THREAD, daemon=True)
                self._thread.start()
        return job

    @property
    def waiting(self) -> int:
        """How many jobs wait for the worker, the one it runs left out."""
        return self._jobs.qsize()

    def _worked(self) -> None:
        while True:
            self._jobs.get().run()


BACKGROUND_WORKER = BackgroundWorker()
