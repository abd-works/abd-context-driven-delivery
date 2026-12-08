"""PutOffSave - a graph's save to its JSON file, put off until its changes stop or someone reads the file."""

from __future__ import annotations

import threading
import time
from typing import TYPE_CHECKING

from harness.graph.graph_build import answers_a_chat
from harness.graph.unsaved_graphs import UNSAVED_GRAPHS

if TYPE_CHECKING:
    from harness.graph.graph import Graph
    from harness.graph.graph_reads import GraphReads

# How long a graph the cdd server holds stays unchanged before its changes are written: a Story UI edit, or a run of
# them, answers without writing the whole graph, and the server writes it once the edits stop.
QUIET_SECONDS = 2.0


class PutOffSave:
    """The save of a graph to its JSON file (``Graph.save_json``) after a refresh or a change made in place, put off so
    a run of changes writes the file once: writing the whole graph takes seconds, and a refresh of one file far less.
    The graph is held in memory (CDR 0005); the file is what another process, a render, or a validate reads, so the
    changes are written before any of them reads it:

    - in the cdd server, which answers chats, by a thread of the graph's own once no change has come for
      ``QUIET_SECONDS``;
    - before this process reads the file (*SavedGraph.from_file*, *SavedGraphFile.read*: ``save_before_reading``);
    - when the session lets go of the graph, and when the process exits;
    - whenever a caller asks (``wait_until_saved``), as a spec does, with no thread and no wait.

    A write takes the graph as any change does, so it never writes a graph half changed. The file and the manifest it
    keeps are written together, so a file written before the last changes is an older graph whose manifest says what it
    was read from, and the next process to open it reads again the files changed since."""

    def __init__(self, reads: GraphReads, graph: Graph) -> None:
        self._reads = reads
        self._graph = graph
        self._guard = threading.Lock()
        # Whether the graph changed since it was last written.
        self._waiting = False
        self._changed_at = 0.0
        self._writer: threading.Thread | None = None

    @property
    def is_waiting(self) -> bool:
        """Whether the graph holds changes its file does not."""
        return self._waiting

    def add(self) -> None:
        """The graph changed: write it once the changes stop, or before its file is read. Called while the change holds
        the graph, so a write that takes the graph after it sees the change."""
        with self._guard:
            self._waiting = True
            self._changed_at = time.monotonic()
            UNSAVED_GRAPHS.keep(self._graph.saved_file.path, self)
            if not answers_a_chat() or self._writer is not None:
                return
            self._writer = threading.Thread(target=self._write_when_quiet, name="put-off-save", daemon=True)
            self._writer.start()

    def wait_until_saved(self) -> None:
        """Write the graph now when it holds changes its file does not, waiting while another call changes it; when it
        holds none, answer at once."""
        with self._guard:
            if not self._waiting:
                return
        with self._reads.changing:
            with self._guard:
                if not self._waiting:
                    return
                self._waiting = False
            try:
                self._reads.save_whole()
            except BaseException:
                with self._guard:
                    self._waiting = True
                raise

    def _write_when_quiet(self) -> None:
        """Write the graph each time no change has come for ``QUIET_SECONDS``, until it holds none unwritten."""
        while True:
            with self._guard:
                if not self._waiting:
                    self._writer = None
                    return
                quiet_for = time.monotonic() - self._changed_at
            if quiet_for < QUIET_SECONDS:
                time.sleep(QUIET_SECONDS - quiet_for)
                continue
            self.wait_until_saved()
