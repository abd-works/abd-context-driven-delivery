"""EveryFileRead. The read of every file of the working copy a graph opened by names has not read, then a run of every
rule left not run, in the background: what the rules that compare files need to see the whole working copy, which a
check of named files never reads (*WholeCheck*). It runs only when asked, at hardening or with the guidance panel's
Cross-file switch on (the person, 2026-12-16), since it took this repository four minutes (card 23b4b00b0916)."""

from __future__ import annotations

import logging
import threading
from typing import TYPE_CHECKING, Callable

from harness.graph.graph_sources import GraphSources

if TYPE_CHECKING:
    from harness.graph.graph import Graph

logger = logging.getLogger(__name__)

# How many files one step reads before it gives way to the calls waiting for the graph's reads: an edit or a view waits
# out at most one step.
FILES_A_STEP = 25


class EveryFileRead:
    """The read of every file a practice of a graph opened by names reads and the graph has not read, a step of files at
    a time, then the rules not yet run a batch at a time, on a thread of its own that gives way before each step to every
    call waiting for the graph's reads (``GraphReads.give_way``), so no call waits out the whole read. Started by a check
    that asks for it (``start``); a start while it runs leaves it running, and one after it ended reads what came or
    changed since. ``said`` tells a caller how far it is."""

    def __init__(self, graph: Graph, ended: Callable[[], None]) -> None:
        self._graph = graph
        # Called on the read's thread, with the graph's reads held, once every file is read and every rule has run.
        self._ended = ended
        self._guard = threading.Lock()
        self._thread: threading.Thread | None = None
        # How many files the read has read so far, of how many it found unread; none until it has looked.
        self._read = 0
        self._found: int | None = None
        self._failure: BaseException | None = None

    def start(self) -> None:
        """Begin the read on a thread of its own, unless it is running already; the caller does not wait for it."""
        with self._guard:
            if self.is_running:
                return
            self._read, self._found, self._failure = 0, None, None
            self._thread = threading.Thread(target=self._run, name="every-file-read", daemon=True)
            self._thread.start()

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    @property
    def files_found(self) -> int | None:
        """How many files the last read found the graph had not read, or held as changed since it was saved, which it read;
        none before it has looked."""
        return self._found

    def wait(self, seconds: float | None = None) -> None:
        """Wait until the read has ended, or for seconds at most."""
        thread = self._thread
        if thread is not None:
            thread.join(seconds)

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
        from harness.graph.graph_reads import GraphLetGo

        reads = self._graph.reads
        try:
            with reads.in_background(behind_every_read=True), reads.taken():
                files = reads.waiting_among(GraphSources(self._graph).files)
                self._found = len(files)
                logger.info("Every file read: %d files not read yet", len(files))
                for at in range(0, len(files), FILES_A_STEP):
                    reads.give_way()
                    reads.open_files(files[at:at + FILES_A_STEP])
                    self._read = min(at + FILES_A_STEP, len(files))
                reads.give_way()
                while reads.run_rules_batch_not_yet_run():
                    reads.give_way()
                self._ended()
                logger.info("Every file read: %d files read and every rule run", len(files))
        except GraphLetGo:
            return
        except Exception as failure:
            # Kept to be told by every check that asks for the read (``said``): nobody waits on this thread to hear it.
            self._failure = failure
            logger.exception("The read of every file for the rules that compare files failed")
