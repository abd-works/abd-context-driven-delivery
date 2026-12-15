"""HeapCollections: the garbage collections the interpreter made, each with when it began and ended.

A collection holds the one interpreter for as long as it walks the heap, so while it runs no thread of the process runs
Python: on the cdd server a collection of a heap of 1 GB stops every call for seconds, and the server watch saw only calls
that waited "with nothing else running" (card fa6d7e4925af). Kept here, a wait can be laid to the collections it went
through."""

from __future__ import annotations

import gc
import time
from collections import deque
from collections.abc import Callable
from typing import Any, NamedTuple


class CollectionsHeld(NamedTuple):
    """The collections made in some seconds: how many, the seconds they held the interpreter in all, and the longest."""

    count: int
    seconds: float
    longest: float


class HeapCollections:
    """The latest collections of the process's heap, listened for on the interpreter's collector (``gc.callbacks``); the
    process keeps one (``HEAP_COLLECTIONS``), which the cdd server listens with as it serves. Each is noted in a few
    microseconds, so listening costs a collection nothing it would feel."""

    # How many of the latest collections are kept: the young ones come every few hundred objects made, so older ones
    # are let go of, which leaves minutes of them on a busy server.
    KEPT = 2_000

    def __init__(self, clock: Callable[[], float] = time.perf_counter) -> None:
        self._clock = clock
        # When the collection running now began; none while none runs.
        self._began: float | None = None
        # Each collection made, as the seconds it began and ended, the latest last.
        self._made: deque[tuple[float, float]] = deque(maxlen=self.KEPT)

    def listen(self) -> None:
        """Note each collection the interpreter makes from now on; listening twice notes each once."""
        if self.called not in gc.callbacks:
            gc.callbacks.append(self.called)

    def stop_listening(self) -> None:
        if self.called in gc.callbacks:
            gc.callbacks.remove(self.called)

    def called(self, phase: str, _info: dict[str, Any]) -> None:
        """What the collector says as a collection starts and stops."""
        if phase == "start":
            self._began = self._clock()
        elif self._began is not None:
            self._made.append((self._began, self._clock()))
            self._began = None

    def held_within(self, seconds: float) -> CollectionsHeld:
        """The collections that ran in the last seconds, one still running among them, each counted for the part of it
        within those seconds."""
        now = self._clock()
        since = now - seconds
        running = [(self._began, now)] if self._began is not None else []
        parts = [min(ended, now) - max(began, since) for began, ended in [*self._made, *running] if ended > since]
        return CollectionsHeld(len(parts), sum(parts), max(parts, default=0.0))


HEAP_COLLECTIONS = HeapCollections()
