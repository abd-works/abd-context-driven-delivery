"""PutOffSave - a graph's save to its JSON file, put off until someone reads the file or the process ends."""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING, Callable

from harness.graph.unsaved_graphs import UNSAVED_GRAPHS

if TYPE_CHECKING:
    from harness.graph.graph import Graph
    from harness.graph.graph_reads import GraphReads


class PutOffSave:
    """The save of a graph to its JSON file (``Graph.save_json``) after a refresh or a change made in place, put off so
    a run of changes writes the file once: writing the whole graph takes seconds, and a refresh of one file far less.
    The graph is held in memory (CDR 0005); the file is what another process, a render, or a validate reads, so the
    changes are written before any of them reads it:

    - before this process reads the file (*SavedGraph.from_file*, *SavedGraphFile.read*: ``save_before_reading``);
    - when the session lets go of the graph, and when the process exits;
    - whenever a caller asks (``wait_until_saved``), as a spec does, with no thread and no wait.

    A write takes the graph as any change does, so it never writes a graph half changed. The file and the manifest it
    keeps are written together, so a file written before the last changes is an older graph whose manifest says what it
    was read from, and the next process to open it reads again the files changed since. The cdd server never writes it
    on a timer after edits: writing the whole graph takes seconds of the one interpreter every chat's call runs on,
    and the file only makes a load faster, which may read the files changed since."""

    def __init__(self, reads: GraphReads, graph: Graph) -> None:
        self._reads = reads
        self._graph = graph
        self._guard = threading.Lock()
        # Whether the graph changed since it was last written.
        self._waiting = False
        # Called each time the graph's file holds what the graph does, while the graph's reads are held, as the whole
        # check keeps what it found beside the file (*KeptFindings*).
        self.once_written: Callable[[], None] = lambda: None

    @property
    def is_waiting(self) -> bool:
        """Whether the graph holds changes its file does not."""
        return self._waiting

    def add(self) -> None:
        """The graph changed: write it before its file is read, or as the process ends. Called while the change holds
        the graph, so a write that takes the graph after it sees the change."""
        with self._guard:
            self._waiting = True
            UNSAVED_GRAPHS.keep(self._graph.saved_file.path, self)

    def written(self) -> None:
        """The graph's file holds every change waiting, as a save of the graph it holds now writes it, whether the
        graph's kept worker made it (card cfed10d7d049) or a build in this process did (card c72051e28691): nothing is
        left to write, so the server writes no whole graph again in its interpreter before the file is read or as the
        process ends. A change after it waits again (``add``). Called while the graph's reads are held, so no change
        comes between the save and this."""
        with self._guard:
            self._waiting = False
        self.once_written()

    def drop(self) -> None:
        """Write none of the changes waiting, as a graph let go of asks (``GraphReads.let_go``): its practices hold none
        of its nodes, so a write would put a graph of nothing over its file. The file keeps the older graph, whose
        manifest names the files to read again."""
        with self._guard:
            self._waiting = False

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
            self.once_written()
