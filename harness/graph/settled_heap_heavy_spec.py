"""The heap settled after a graph is built, settled whole: ``settle`` collects every object the process holds, frozen ones
included, before it freezes what is still held. In a unit tier's process, which holds the objects of every spec file it
ran, one such collection took 300 to 500 ms, so what a whole settle frees is proven here, one file to a process."""

import gc
import weakref

from expects import be_above, be_none, expect
from mamba import after, before, describe, it

from harness.graph.settled_heap import SETTLED_HEAP


class Held:
    def __init__(self) -> None:
        self.other: Held | None = None


with describe("the heap settled after a graph is built"):

    with after.each:
        gc.unfreeze()

    with it("keeps every object held out of the collector's reach"):
        SETTLED_HEAP.settle()
        expect(SETTLED_HEAP.frozen).to(be_above(0))

    with describe("with a cycle settled, then let go of"):

        with before.each:
            first, second = Held(), Held()
            first.other, second.other = second, first
            self.cycle = weakref.ref(first)
            SETTLED_HEAP.settle()
            del first, second

        with it("frees the cycle at the next settle"):
            SETTLED_HEAP.settle()
            expect(self.cycle()).to(be_none)

    # Issue #205: settle_new collects only what is new, so a cycle a collection kept waits for the next whole settle.
    with describe("with a cycle made since the last settle, kept through a collection, then let go of"):

        with before.each:
            SETTLED_HEAP.settle()
            first, second = Held(), Held()
            first.other, second.other = second, first
            self.cycle = weakref.ref(first)
            gc.collect()
            del first, second

        with it("frees it at the next whole settle"):
            SETTLED_HEAP.settle_new()
            SETTLED_HEAP.settle()
            expect(self.cycle()).to(be_none)
