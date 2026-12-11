"""SettledHeap - the interpreter's heap, settled after a graph is built so a collection never walks the graph."""

from __future__ import annotations

import gc


class SettledHeap:
    """The objects the interpreter holds, settled once a whole graph is built: every object still held is moved out of
    the collector's reach (``gc.freeze``), so a full collection, which an edit's few new objects set off every few
    edits, walks only what was made since rather than the million objects of the graph; on a map the size of this
    repository's, such a collection held an edit for half a second. An object frozen and later let go of is freed as
    soon as nothing holds it, but one in a cycle, such as a node and its parent, waits for the next settle, which first
    gives the frozen objects back to the collector and collects them (``settle``), so the nodes of a graph built again
    are freed then. The process keeps one (``SETTLED_HEAP``)."""

    def settle(self) -> None:
        """Collect what is no longer held, frozen objects included, then freeze everything still held."""
        gc.unfreeze()
        gc.collect()
        gc.freeze()

    def settle_new(self) -> None:
        """Collect what was made since the last settle and is no longer held, then freeze what of it is still held: the
        frozen objects are left out of the collection, so it walks only the few a refresh's answer made. An object
        frozen before and let go of since in a cycle waits for the next ``settle``."""
        gc.collect()
        gc.freeze()

    @property
    def frozen(self) -> int:
        """How many objects the collector does not walk."""
        return gc.get_freeze_count()


SETTLED_HEAP = SettledHeap()
