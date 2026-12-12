"""SettledHeap - the interpreter's heap, settled after a graph is built so a collection never walks the graph."""

from __future__ import annotations

import gc
import threading
from contextlib import contextmanager
from typing import Iterator


class SettledHeap:
    """The objects the interpreter holds, settled once a whole graph is built: every object still held is moved out of
    the collector's reach (``gc.freeze``), so a full collection, which an edit's few new objects set off every few
    edits, walks only what was made since rather than the million objects of the graph; on a map the size of this
    repository's, such a collection held an edit for half a second. An object frozen and later let go of is freed as
    soon as nothing holds it, but one in a cycle, such as a node and its parent, waits for the next settle, which first
    gives the frozen objects back to the collector and collects them (``settle``), so the nodes of a graph built again
    are freed then. The process keeps one (``SETTLED_HEAP``)."""

    def __init__(self) -> None:
        self._guard = threading.Lock()
        # How many blocks, on any thread, keep the collector paused now, and whether it ran before the first of them.
        self._pauses = 0
        self._was_on = False

    @contextmanager
    def paused(self) -> Iterator[None]:
        """Keep the collector from running while the block makes the objects of a whole graph, which a settle walks once
        after it: every few hundred objects made set off a collection walking every young object the process holds,
        and restoring this repository's saved graph of 97 000 nodes set off 6 000 of them, 6.4 s of a 10.4 s restore
        (#207). The collector, if it ran before, runs again once the last block that paused it ends, on any thread."""
        with self._guard:
            if self._pauses == 0:
                self._was_on = gc.isenabled()
                gc.disable()
            self._pauses += 1
        try:
            yield
        finally:
            with self._guard:
                self._pauses -= 1
                if self._pauses == 0 and self._was_on:
                    gc.enable()

    def settle(self) -> None:
        """Collect what is no longer held, frozen objects included, then freeze everything still held."""
        gc.unfreeze()
        gc.collect()
        gc.freeze()

    def settle_new(self) -> None:
        """Collect the youngest objects no longer held, those made since the collector last ran, then freeze everything
        still held: the frozen objects are left out of the collection, and so are the older ones a collection kept, so
        it walks only the few the last moments made. A full collection of everything the server made since the last
        settle held the interpreter after each worker's answer (#205). An object frozen let go of since in a cycle,
        or one let go of after a collection kept it, waits for the next ``settle``."""
        gc.collect(0)
        gc.freeze()

    def settle_held(self) -> None:
        """Freeze everything held now without walking it, as after a saved graph is restored with the collector paused
        (``paused``): what the restore made is the graph it holds, so a collection walking it would find nothing to
        free, and the whole collection ``settle`` makes held every call of the cdd server for over a second after a
        warm read restored a graph of 214 MB (#210). Garbage made in a cycle since the last collection waits for the
        next ``settle``."""
        gc.freeze()

    @property
    def frozen(self) -> int:
        """How many objects the collector does not walk."""
        return gc.get_freeze_count()


SETTLED_HEAP = SettledHeap()
