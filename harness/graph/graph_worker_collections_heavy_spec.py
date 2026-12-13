"""The garbage a kept graph worker collects between orders, in the collections that walk everything: after an order that
made a graph of its own, at the first moment with no order once as many orders on the graph it held passed as it
collects between walking it all, and after the most orders a due walk waits for such a moment. Each walks every object
the process holds, which in a unit tier's process, holding the objects of every spec file it ran, took 250 to 500 ms an
example, so these run here, one file to a process (card 0691998bc64e).

A walk that is due never holds an order already waiting: walked after every 21st order, a catch-up's batches, one behind
another, each waited 1.1 s every 5 to 7 s on this repository's graph of 2.9 million objects (card 07bd591e640d)."""

import gc
import time
import weakref

from expects import be_below, equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph_worker import COLLECTIONS_BETWEEN_WHOLE, IDLE_SECONDS_BEFORE_WHOLE, MOST_COLLECTIONS_BEFORE_WHOLE, CollectedBetweenOrders, OrderLines

# Objects kept frozen as a kept worker keeps its graph: enough that a walk of them all takes far longer than taking an
# order already waiting. This repository's graph keeps about 2.9 million.
_KEPT_OBJECTS = 2_000_000
# How long a worker due to walk everything it keeps may take to hand over an order already waiting.
_ORDER_TAKEN_SECONDS = 0.05


class _Cycle:
    """An object that refers to itself, so only the garbage collector frees it."""

    def __init__(self) -> None:
        self.itself = self


class _QuietThenClosed:
    """A kept worker's stdin with no order for seconds, then closed."""

    def __init__(self, seconds: float) -> None:
        self._seconds = seconds

    def __iter__(self):
        time.sleep(self._seconds)
        yield from ()


def _cycle_freed_after(kept_graph: list[bool], quiet_seconds: float | None = None) -> bool:
    """Whether garbage made of an object that refers to itself, kept by the worker until an order is answered and let
    go of after it, is freed once the worker has collected after each order of kept_graph, each saying whether the
    order was carried out on the graph the worker held, and, given quiet_seconds, has then waited for its next order
    that long with none coming."""
    collection = CollectedBetweenOrders().__enter__()
    cycle = _Cycle()
    watched = weakref.ref(cycle)
    try:
        collection.collect(kept_graph=True)
        del cycle
        for kept in kept_graph:
            collection.collect(kept_graph=kept)
        if quiet_seconds is not None:
            OrderLines(_QuietThenClosed(quiet_seconds)).next_line(collection)
        return watched() is None
    finally:
        collection.__exit__(None, None, None)


class _WaitingOrderTaken:
    """A kept worker holding many objects frozen, a walk of them all due, and its next order already waiting: how long
    it took to hand that order over."""

    def __init__(self) -> None:
        self.kept = [[number] for number in range(_KEPT_OBJECTS)]
        self.collection = CollectedBetweenOrders().__enter__()
        self.collection.collect_whole()
        for _order in range(COLLECTIONS_BETWEEN_WHOLE):
            self.collection.collect(kept_graph=True)
        lines = OrderLines(["order\n"])
        time.sleep(0.05)
        started = time.monotonic()
        lines.next_line(self.collection)
        self.seconds = time.monotonic() - started

    def leave(self) -> None:
        self.collection.__exit__(None, None, None)
        self.kept = []
        gc.collect()


with description("the garbage a kept graph worker collects between orders"):
    with context("after an order that made a graph of its own"):
        with it("should collect the garbage among what it kept"):
            expect(_cycle_freed_after([False])).to(equal(True))

    with context("after as many orders on the graph it held as it collects between walking it all"):
        with context("that waits a moment with no order"):
            with it("should collect the garbage among what it kept"):
                expect(_cycle_freed_after([True] * COLLECTIONS_BETWEEN_WHOLE, quiet_seconds=IDLE_SECONDS_BEFORE_WHOLE * 2)).to(equal(True))

    with context("after the most orders on the graph it held that a walk of everything waits for a moment with no order"):
        with it("should collect the garbage among what it kept"):
            expect(_cycle_freed_after([True] * MOST_COLLECTIONS_BEFORE_WHOLE)).to(equal(True))


with description("a kept graph worker due to walk everything it keeps, with its next order already waiting") as self:
    with before.all:
        self.taken = _WaitingOrderTaken()

    with after.all:
        self.taken.leave()

    with it("should hand the order over without walking what it keeps, within 50 ms"):
        expect(self.taken.seconds).to(be_below(_ORDER_TAKEN_SECONDS))
