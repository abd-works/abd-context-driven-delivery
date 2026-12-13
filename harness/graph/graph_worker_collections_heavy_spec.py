"""The garbage a kept graph worker collects between orders, in the collections that walk everything: after an order that
made a graph of its own, and after as many orders on the graph it held as it collects between walking it all. Each
walks every object the process holds, which in a unit tier's process, holding the objects of every spec file it ran,
took 250 to 500 ms an example, so these run here, one file to a process (card 0691998bc64e)."""

import weakref

from expects import equal, expect
from mamba import context, description, it

from harness.graph.graph_worker import COLLECTIONS_BETWEEN_WHOLE, CollectedBetweenOrders


class _Cycle:
    """An object that refers to itself, so only the garbage collector frees it."""

    def __init__(self) -> None:
        self.itself = self


def _cycle_freed_after(kept_graph: list[bool]) -> bool:
    """Whether garbage made of an object that refers to itself, kept by the worker until an order is answered and let
    go of after it, is freed once the worker has collected after each order of kept_graph, each saying whether the
    order was carried out on the graph the worker held."""
    collection = CollectedBetweenOrders().__enter__()
    cycle = _Cycle()
    watched = weakref.ref(cycle)
    try:
        collection.collect(kept_graph=True)
        del cycle
        for kept in kept_graph:
            collection.collect(kept_graph=kept)
        return watched() is None
    finally:
        collection.__exit__(None, None, None)


with description("the garbage a kept graph worker collects between orders"):
    with context("after an order that made a graph of its own"):
        with it("should collect the garbage among what it kept"):
            expect(_cycle_freed_after([False])).to(equal(True))

    with context("after as many orders on the graph it held as it collects between walking it all"):
        with it("should collect the garbage among what it kept"):
            expect(_cycle_freed_after([True] * COLLECTIONS_BETWEEN_WHOLE)).to(equal(True))
