"""EveryFileRead. The read of every file of the working copy a graph opened by names has not read, then a run of every
rule left not run: what the rules that compare files need to see the whole working copy, which a check of named files
never reads (*WholeCheck*). It is long by nature, four minutes on this repository (card 23b4b00b0916), so it runs on the
process's one background worker (*BackgroundWorker*), only when asked: at hardening, or with Rules turned on."""

from __future__ import annotations

import logging
import threading
from typing import TYPE_CHECKING, Callable

from harness.graph.graph_sources import GraphSources
from harness.process.background_worker import BACKGROUND_WORKER, WorkerJob

if TYPE_CHECKING:
    from harness.graph.graph import Graph

logger = logging.getLogger(__name__)


class EveryFileRead:
    """The read of every file a practice of a graph opened by names reads and the graph has not read, then the rules not
    yet run, on the background worker. It takes the graph's reads for one file, or one batch of rules, at a time and holds
    none between them, so a call made while it runs waits on no more than the file read now. Started by a check that
    asks for it (``start``); a start while it runs leaves it running, and one after it ended reads what came or changed
    since. ``said`` tells a caller how far it is."""

    def __init__(self, graph: Graph, ended: Callable[[], None]) -> None:
        self._graph = graph
        # Called on the worker, with the graph's reads held, once every file is read and every rule has run.
        self._ended = ended
        self._guard = threading.Lock()
        self._job: WorkerJob | None = None
        # Called on the worker once the read ended, for each start that asked: such as a save and a page told the counts.
        self._then: list[Callable[[], None]] = []
        # How many files the read has read so far, of how many it found unread; none until it has looked.
        self._read = 0
        self._found: int | None = None
        self._failure: BaseException | None = None

    def start(self, then: Callable[[], None] | None = None) -> WorkerJob:
        """Give the read to the background worker, unless it is running already, with then called once it ended; the
        caller does not wait for it. Answers the read's job."""
        with self._guard:
            if then is not None:
                self._then.append(then)
            if self._job is not None and self._job.is_alive():
                return self._job
            self._read, self._found, self._failure = 0, None, None
            self._job = BACKGROUND_WORKER.run("every file read, for the rules that compare files", self._run)
            return self._job

    @property
    def is_running(self) -> bool:
        return self._job is not None and self._job.is_alive()

    @property
    def files_found(self) -> int | None:
        """How many files the last read found the graph had not read, or held as changed since it was saved, which it read;
        none before it has looked."""
        return self._found

    def wait(self, seconds: float | None = None) -> None:
        """Wait until the read has ended, or for seconds at most."""
        job = self._job
        if job is not None:
            job.join(seconds)

    @property
    def said(self) -> str:
        """What a check says of the read while it runs, or when it failed; nothing before it began or once it ended well,
        when the check itself says no file is left unread."""
        if self._failure is not None:
            return f"The read of every file for the rules that compare files failed: {type(self._failure).__name__}: {self._failure}."
        if not self.is_running:
            return ""
        found = "" if self._found is None else f": {self._read} of {self._found} files read"
        return f"A read of every file for the rules that compare files is under way{found}. Check again once it ends."

    def _run(self) -> None:
        try:
            self._read_then_ruled()
        finally:
            with self._guard:
                then, self._then = self._then, []
            for each in then:
                each()

    def _read_then_ruled(self) -> None:
        from harness.graph.graph_reads import GraphLetGo

        reads = self._graph.reads
        try:
            with reads.taken():
                files = reads.waiting_among(GraphSources(self._graph).files)
            self._found = len(files)
            logger.info("Every file read: %d files not read yet", len(files))
            for file in files:
                reads.open_files_linked_after([file])
                self._read += 1
            while reads.run_rules_batch_not_yet_run():
                pass
            with reads.taken():
                self._ended()
            logger.info("Every file read: %d files read and every rule run", len(files))
        except GraphLetGo:
            return
        except Exception as failure:
            # Kept to be told by every check that asks for the read (``said``): nobody waits on the worker to hear it.
            self._failure = failure
            logger.exception("The read of every file for the rules that compare files failed")
