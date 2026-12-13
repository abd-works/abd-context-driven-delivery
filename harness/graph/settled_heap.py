"""SettledHeap - the interpreter's heap, settled after a graph is built so a collection never walks the graph."""

from __future__ import annotations

import gc
import threading
from contextlib import contextmanager
from typing import Any, Callable, Iterator

from harness.agent_tools.thread_waits import BACKGROUND_RUNS

# How many more objects may be frozen than right after the last whole settle, or the last restore settled without
# walking, before a settle of what is new settles the whole heap instead: each check and node tool's read on this
# repository's graph froze about 23,000 objects of garbage, 3.5 to 4 MB, among them the Stories model it made again,
# which only a whole settle frees (card e7b35642083b). This many is about 75 MB, settled whole every 20 or so edits, for
# a collection of 1 to 3 s.
FROZEN_GROWTH_WORTH_SETTLING = 500_000
# The collector's generations, which hold only the objects made since the last freeze.
_YOUNG_GENERATIONS = (0, 1, 2)


class SettledHeap:
    """The objects the interpreter holds, settled once a whole graph is built: every object still held is moved out of
    the collector's reach (``gc.freeze``), so a full collection, which an edit's few new objects set off every few
    edits, walks only what was made since rather than the million objects of the graph; on a map the size of this
    repository's, such a collection held an edit for half a second. An object frozen and later let go of is freed as
    soon as nothing holds it, but one in a cycle, such as a node and its parent, waits for the next settle, which first
    gives the frozen objects back to the collector and collects them (``settle``), so the nodes of a graph built again
    are freed then. The process keeps one (``SETTLED_HEAP``), settling through Python's collector (collector).

    The frozen objects that are garbage are freed by nothing else, so a whole settle comes as well once the objects
    frozen have grown by ``FROZEN_GROWTH_WORTH_SETTLING`` since the last, and when a graph is let go of
    (``settle``): a session's graph the idle sweep let go of stayed in the cdd server whole, about 750 MB of this
    repository's, until the next whole read (card e7b35642083b).

    A whole settle is one collection no call can come between, seconds on the cdd server's heap, so it is made only on
    a thread that may walk the heap now (walks, ``BackgroundRuns.may_walk_heap``): a run in the background, such as a
    session's put-off reads taking a worker's answer, freezes what is new without walking it and keeps the whole
    settle, which the next settle on a thread that may walk the heap makes (#219)."""

    def __init__(self, collector: Any = gc, walks: Callable[[], bool] = BACKGROUND_RUNS.may_walk_heap) -> None:
        self._collector = collector
        self._walks = walks
        # Whether a whole settle was asked for on a thread that might not walk the heap then, and is still to do.
        self._whole_settle_not_yet_run = False
        # How many objects settles of what is new froze since the last whole settle, or the last restore settled without
        # walking, counted as each froze them: counting every frozen object (``get_freeze_count``) walks them all, 0.09 s
        # on this repository's graph after every worker's answer (card 0a45fcb26c4c).
        self._frozen_since_settle = 0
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
                self._was_on = self._collector.isenabled()
                self._collector.disable()
            self._pauses += 1
        try:
            yield
        finally:
            with self._guard:
                self._pauses -= 1
                if self._pauses == 0 and self._was_on:
                    self._collector.enable()

    def settle(self) -> None:
        """Collect what is no longer held, frozen objects included, then freeze everything still held; on a thread that
        may not walk the heap now, freeze what is new without walking it and keep the whole settle to do, which frees what is
        garbage among it: collecting what one worker's answer of 20,000 nodes made held the interpreter 0.24 s (#219)."""
        if not self._walks():
            self._whole_settle_not_yet_run = True
            self._collector.freeze()
            return
        collector = self._collector
        collector.unfreeze()
        collector.collect()
        collector.freeze()
        self._frozen_since_settle = 0
        self._whole_settle_not_yet_run = False

    def settle_new(self) -> None:
        """Collect the youngest objects no longer held, those made since the collector last ran, then freeze everything
        still held: the frozen objects are left out of the collection, and so are the older ones a collection kept, so
        it walks only the few the last moments made. A full collection of everything the server made since the last
        settle held the interpreter after each worker's answer (#205). An object frozen let go of since in a cycle,
        or one let go of after a collection kept it, waits for the next ``settle``, which this is once the objects
        frozen have grown by ``FROZEN_GROWTH_WORTH_SETTLING`` since the last. What it freezes is counted as the young
        objects still held once it has collected, every one made since the last freeze, so nothing walks the frozen."""
        if self._whole_settle_not_yet_run or self._frozen_since_settle > FROZEN_GROWTH_WORTH_SETTLING:
            self.settle()
            return
        collector = self._collector
        collector.collect(0)
        self._frozen_since_settle += sum(len(collector.get_objects(generation)) for generation in _YOUNG_GENERATIONS)
        collector.freeze()

    def settle_held(self) -> None:
        """Freeze everything held now without walking it, as after a saved graph is restored with the collector paused
        (``paused``): what the restore made is the graph it holds, so a collection walking it would find nothing to
        free, and the whole collection ``settle`` makes held every call of the cdd server for over a second after a
        warm read restored a graph of 214 MB (#210). Garbage made in a cycle since the last collection waits for the
        next ``settle``. What it froze is held, so the objects frozen from here on are counted from it."""
        self._collector.freeze()
        self._frozen_since_settle = 0

    @property
    def frozen(self) -> int:
        """How many objects the collector does not walk."""
        return self._collector.get_freeze_count()


SETTLED_HEAP = SettledHeap()
