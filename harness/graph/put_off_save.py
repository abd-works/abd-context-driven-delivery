"""PutOffSave - a graph's save to its JSON file, put off until the chat's call that changed the graph has answered."""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.graph_reads import GraphReads


class PutOffSave:
    """The save of a graph to its JSON file (``Graph.save_json``) that a chat's call asked for after changing the graph
    in place, as a Story UI move does, put off until the call answers: writing the whole graph takes seconds, and the
    move answers in one. One thread of the graph's own saves it, taking the graph as any other change does, so it never
    writes a graph half changed; calls that ask while a save waits share that save."""

    def __init__(self, reads: GraphReads) -> None:
        self._reads = reads
        self._guard = threading.Lock()
        # Whether a save was asked for that no thread has started writing yet.
        self._waiting = False
        self._saved = threading.Event()
        self._saved.set()

    def add(self) -> None:
        """Save the graph after this call answers, unless a save asked for earlier has not started yet."""
        with self._guard:
            if self._waiting:
                return
            self._waiting = True
            self._saved.clear()
        threading.Thread(target=self._run, name="put-off-save", daemon=True).start()

    def wait_until_saved(self) -> None:
        """Wait until every save asked for so far has been written."""
        self._saved.wait()

    def _run(self) -> None:
        try:
            with self._reads.changing:
                with self._guard:
                    self._waiting = False
                self._reads.save_whole()
        finally:
            with self._guard:
                if not self._waiting:
                    self._saved.set()
