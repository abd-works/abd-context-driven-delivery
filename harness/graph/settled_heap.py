"""SettledHeap - the interpreter's heap, settled after a graph is built so a collection never walks the graph."""

from __future__ import annotations

import gc
import threading
import time
from contextlib import contextmanager
from typing import Any, Callable, Iterator

from harness.agent_tools.thread_waits import BACKGROUND_RUNS, QUIET_SECONDS_BEFORE_HEAP_WALK

# How many more objects may be frozen than right after the last whole settle, or the last restore settled without
# walking, before a settle of what is new settles the whole heap instead: each check and node tool's read on this
# repository's graph froze about 23,000 objects of garbage, 3.5 to 4 MB, among them the Stories model it made again,
# which only a whole settle frees (card e7b35642083b). This many is about 75 MB, settled whole every 20 or so edits, for
# a collection of 1 to 3 s.
FROZEN_GROWTH_WORTH_SETTLING = 500_000
# The collector's two older generations, which hold, beside the youngest, the objects made since the last freeze.
_OLDER_YOUNG_GENERATIONS = (1, 2)
# How many more objects may be frozen since the last whole settle before a whole settle left to do, having waited its
# longest for a quiet moment, walks the heap at the first moment no call is answered: about 750 MB, some 200 edits of a
# busy day. Below it the walk waits for a quiet moment however long that takes, since a walk made between two calls held
# the call that came next for the whole walk, about 10 s on the live server (card 594188cee54d).
FROZEN_GROWTH_FORCING_WALK = 5_000_000
# The multiple of the last whole walk's length for which no call must have been answered before the next walk: a walk is
# one collection no call can come between, so it waits for a quiet stretch long enough that the person has stopped, not
# for a pause between two of a chat's calls (card 594188cee54d).
QUIET_MULTIPLE_OF_LAST_WALK = 3.0
# How often a whole settle left to do looks whether it may walk the heap now.
WHOLE_SETTLE_LOOK_SECONDS = 0.5
# How long a whole settle left to do waits for a quiet moment before it walks the heap at the first moment no call is
# answered, however soon after the last: a cdd server some chat calls every second or two is never quiet that long, and the
# garbage frozen meanwhile, 3.5 to 4 MB an edit, is freed by nothing else (card e7b35642083b).
WHOLE_SETTLE_LONGEST_WAIT_SECONDS = 60.0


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

    A whole settle is one collection no call can come between, seconds on the cdd server's heap, so it is made only at
    a quiet moment (walks, ``BackgroundRuns.may_walk_heap``): a settle asked for at any other moment, on a call's
    thread, a run in the background such as a session's put-off reads taking a worker's answer (#219), or the idle
    graph workers' thread, freezes what is new without walking it and leaves the whole settle to a thread of its own,
    which looks every look_seconds for a quiet moment and walks the heap then. The after-edit check, answering a chat,
    walked the heap the put-off reads had left to settle on its own thread, 10 s in which every other chat waited (#221).
    A quiet moment is one in which no call was answered for ``QUIET_MULTIPLE_OF_LAST_WALK`` as long as the last walk took: a
    walk made at the first moment between two calls held the call that came next for the whole walk, so board.overview
    and a ping took 12 to 24 s on the live server (card 594188cee54d). Only once more than ``FROZEN_GROWTH_FORCING_WALK``
    objects were frozen since the last whole settle, and the wait has gone on longest_wait_seconds, is the heap walked at
    the first moment no call is answered, so a server that is never quiet still frees its garbage."""

    def __init__(self, collector: Any = gc, walks: Callable[..., bool] = BACKGROUND_RUNS.may_walk_heap, look_seconds: float = WHOLE_SETTLE_LOOK_SECONDS,
                 longest_wait_seconds: float = WHOLE_SETTLE_LONGEST_WAIT_SECONDS, clock: Callable[[], float] = time.perf_counter) -> None:
        self._collector = collector
        self._walks = walks
        self._clock = clock
        # How long the last whole walk of the heap took; the next walk waits for a quiet stretch that is a multiple of it.
        self._last_walk_seconds = 0.0
        self._look_seconds = look_seconds
        self._longest_wait_seconds = longest_wait_seconds
        # Whether a whole settle was asked for at a moment the heap might not be walked, and is still to do.
        self._whole_settle_not_yet_run = False
        # The thread waiting for a moment to make the whole settle left to do; none while none waits.
        self._waiting: threading.Thread | None = None
        # Set to end the wait, as a spec's heap asks once its example ends.
        self._stopped = threading.Event()
        # Held while the heap is walked or frozen, so a settle of what is new never freezes in the middle of a walk; taken
        # again on its own thread by a finalizer the walk runs that settles, which then waits for no one.
        self._settling = threading.RLock()
        # How many objects settles of what is new froze since the last whole settle, or the last restore settled without
        # walking, counted as each froze them: counting every frozen object (``get_freeze_count``) walks them all, 0.09 s
        # on this repository's graph after every worker's answer (card 0a45fcb26c4c).
        self._frozen_since_settle = 0
        self._guard = threading.Lock()
        # How many blocks, on any thread, keep the collector paused now, and whether it ran before the first of them.
        self._pauses = 0
        # How many of them collect what is new as they begin (``paused``), so a restore beside a decode still collects.
        self._collecting_pauses = 0
        self._was_on = False

    @contextmanager
    def paused(self) -> Iterator[None]:
        """Keep the collector from running while the block makes the objects of a whole graph, which a settle walks once
        after it: every few hundred objects made set off a collection walking every young object the process holds,
        and restoring this repository's saved graph of 97 000 nodes set off 6 000 of them, 6.4 s of a 10.4 s restore
        (#207). The collector, if it ran before, runs again once the last block that paused it ends, on any thread.
        The first such block collects what was made since the last freeze before it pauses the collector, since what such a
        block makes is frozen without being walked (``settle_held``), and the garbage made before it, such as the board
        and tickets a call let go of, would be frozen with it (card 03161d30b750)."""
        with self._paused(collects_first=True):
            yield

    @contextmanager
    def paused_while_decoding(self) -> Iterator[None]:
        """Keep the collector from running while the block decodes a saved document, such as a saved or checked graph
        or a validation report's graph, as ``paused`` does, without collecting anything first: nothing a decode makes is
        frozen without being walked, so the garbage made before it is collected as any other is. The whole collection a
        pause began with held the interpreter for every call 1.5 s of a 5 s validate decoding its checked graph of 2.8 MB,
        and the board reading each report's graph spent 4.9 s of 25 s in them (card 498e030004f5)."""
        with self._paused(collects_first=False):
            yield

    @contextmanager
    def _paused(self, collects_first: bool) -> Iterator[None]:
        """Pause the collector for the block, collecting what is new first when collects_first and no other block that
        collects is paused now."""
        with self._guard:
            if collects_first and self._collecting_pauses == 0:
                self._collect_new()
            if self._pauses == 0:
                self._was_on = self._collector.isenabled()
                self._collector.disable()
            self._pauses += 1
            self._collecting_pauses += collects_first
        try:
            yield
        finally:
            with self._guard:
                self._pauses -= 1
                self._collecting_pauses -= collects_first
                if self._pauses == 0 and self._was_on:
                    self._collector.enable()

    def settle(self) -> None:
        """Collect what is no longer held, frozen objects included, then freeze everything still held; at a moment the
        heap may not be walked, freeze what is new without walking it and leave the whole settle to the thread that waits
        for a quiet moment (``_whole_settled_when_quiet``): collecting what one worker's answer of 20,000 nodes made held
        the interpreter 0.24 s (#219), and the whole heap of the cdd server 10 s (#221)."""
        if not self._may_walk():
            with self._settling:
                self._freeze_counting_young()
            self._leave_whole_settle()
            return
        self._settled_whole()

    def settle_new(self) -> None:
        """Collect the objects made since the last freeze that are no longer held, then freeze everything still held:
        the frozen objects are left out of the collection, so it walks only what was made since, never the graph. What
        a call let go of after a collection of the youngest objects kept it while the call used it, such as a board and
        its tickets, each a cycle, is freed here; collecting only the youngest froze it dead, and the cdd server held 604
        boards and 38,000 tickets 40 minutes after its start (card 03161d30b750). An object frozen and let go of since
        in a cycle waits for the next ``settle``, which this is once the objects
        frozen have grown by ``FROZEN_GROWTH_WORTH_SETTLING`` since the last, or a whole settle is left to do, at a
        moment the heap may be walked; at any other moment it is left to the thread that waits for one. What it freezes
        is counted as the young objects still held once it has collected, every one made since the last freeze, so
        nothing walks the frozen."""
        if self._whole_settle_not_yet_run or self._frozen_since_settle > FROZEN_GROWTH_WORTH_SETTLING:
            if self._may_walk():
                self._settled_whole()
                return
            self._leave_whole_settle()
        with self._settling:
            self._collect_new()
            self._freeze_counting_young()

    def _collect_new(self) -> None:
        """Collect every object made since the last freeze that is no longer held, cycles among them: every generation
        of the collector, which walks none of the frozen objects (``gc.freeze``)."""
        self._collector.collect()

    def _freeze_counting_young(self) -> None:
        """Freeze every object held, counting those made since the last freeze: the youngest generation by the count the
        collector keeps of it, the objects made less those let go of since it last ran, never by listing them, since a
        list of them is made in one call no other thread can come between, and after a worker's whole answer is taken
        with the collector paused every object of the answer is in it (#228); the two older generations, which hold only
        what survived a collection since the last freeze, by listing them."""
        young = self._collector.get_count()[0] + sum(len(self._collector.get_objects(generation)) for generation in _OLDER_YOUNG_GENERATIONS)
        self._frozen_since_settle += young
        self._collector.freeze()

    def stop_waiting(self) -> None:
        """End the wait for a quiet moment, leaving the whole settle undone, as a spec's heap asks once its example ends."""
        self._stopped.set()
        waiting = self._waiting
        if waiting is not None:
            waiting.join(5)

    def _may_walk(self) -> bool:
        """Whether the whole heap may be walked now: no call answered for ``QUIET_MULTIPLE_OF_LAST_WALK`` as long as the last
        walk took, and never for less than the quiet every walk asks (``QUIET_SECONDS_BEFORE_HEAP_WALK``)."""
        return self._walks(max(QUIET_SECONDS_BEFORE_HEAP_WALK, QUIET_MULTIPLE_OF_LAST_WALK * self._last_walk_seconds))

    def _settled_whole(self) -> None:
        collector = self._collector
        with self._settling:
            began = self._clock()
            collector.unfreeze()
            collector.collect()
            collector.freeze()
            self._last_walk_seconds = self._clock() - began
            self._frozen_since_settle = 0
            self._whole_settle_not_yet_run = False

    def _leave_whole_settle(self) -> None:
        """Leave the whole settle to the thread that waits for a moment to make it, starting one when none waits."""
        with self._settling:
            self._whole_settle_not_yet_run = True
            if self._waiting is not None or self._stopped.is_set():
                return
            self._waiting = threading.Thread(target=self._whole_settled_when_quiet, name="settled heap, waiting for a quiet moment", daemon=True)
        self._waiting.start()

    def _whole_settled_when_quiet(self) -> None:
        """Look every ``look_seconds`` for a quiet moment and make the whole settle left to do then (``_may_walk``), or,
        once the wait has gone on ``longest_wait_seconds`` and more than ``FROZEN_GROWTH_FORCING_WALK`` objects were frozen
        since the last whole settle, at the first moment no call is answered; end once it is made, by this thread or
        another, or the wait is stopped."""
        began = self._clock()
        try:
            while self._whole_settle_not_yet_run and not self._stopped.wait(self._look_seconds):
                forced = self._clock() - began >= self._longest_wait_seconds and self._frozen_since_settle > FROZEN_GROWTH_FORCING_WALK
                if self._may_walk() or (forced and self._walks(0.0)):
                    self._settled_whole()
        finally:
            with self._settling:
                self._waiting = None
            if self._whole_settle_not_yet_run and not self._stopped.is_set():
                self._leave_whole_settle()

    def settle_held(self) -> None:
        """Freeze everything held now without walking it, as after a saved graph is restored with the collector paused
        (``paused``): what the restore made is the graph it holds, so a collection walking it would find nothing to
        free, and the whole collection ``settle`` makes held every call of the cdd server for over a second after a
        warm read restored a graph of 214 MB (#210). Garbage made in a cycle since the last collection waits for the
        next ``settle``. What it froze is held, so the objects frozen from here on are counted from it."""
        with self._settling:
            self._collector.freeze()
            self._frozen_since_settle = 0

    @property
    def frozen(self) -> int:
        """How many objects the collector does not walk."""
        return self._collector.get_freeze_count()


SETTLED_HEAP = SettledHeap()
