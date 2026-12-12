import gc
import threading
import weakref

from expects import be_above, be_false, be_none, be_true, equal, expect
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

    # Issue #205: py-spy of the cdd server showed the after-edit check holding the interpreter in settle_new, a full
    # collection of every object the server made since the last settle, after each worker's answer.
    with describe("with a cycle made since the last settle, kept through a collection, then let go of"):

        with before.each:
            SETTLED_HEAP.settle()
            first, second = Held(), Held()
            first.other, second.other = second, first
            self.cycle = weakref.ref(first)
            gc.collect()
            del first, second

        with it("leaves it to the next whole settle when only what is new is settled"):
            SETTLED_HEAP.settle_new()
            expect(self.cycle()).not_to(be_none)

        with it("frees it at the next whole settle"):
            SETTLED_HEAP.settle_new()
            SETTLED_HEAP.settle()
            expect(self.cycle()).to(be_none)

    with describe("with a cycle made and let go of since the last collection"):

        with before.each:
            SETTLED_HEAP.settle()
            first, second = Held(), Held()
            first.other, second.other = second, first
            self.cycle = weakref.ref(first)
            del first, second

        with it("frees it when only what is new is settled"):
            SETTLED_HEAP.settle_new()
            expect(self.cycle()).to(be_none)

    # Issue #207: the cdd server's warm-up restored the saved graph with the collector running, and the collections the
    # objects it made set off took 6.4 s of the 10.4 s restore, while every call waited for the interpreter.
    with describe("with the collector paused while a graph is made"):

        with it("keeps the collector from running inside the block"):
            with SETTLED_HEAP.paused():
                expect(gc.isenabled()).to(be_false)

        with it("runs the collector again after the block"):
            with SETTLED_HEAP.paused():
                pass
            expect(gc.isenabled()).to(be_true)

        with it("keeps it paused until the last of two blocks on two threads ends"):
            first_ended, second_began = threading.Event(), threading.Event()
            seen = []

            def second() -> None:
                with SETTLED_HEAP.paused():
                    second_began.set()
                    first_ended.wait(5)
                    seen.append(gc.isenabled())

            other = threading.Thread(target=second)
            with SETTLED_HEAP.paused():
                other.start()
                second_began.wait(5)
            first_ended.set()
            other.join(5)
            expect(seen).to(equal([False]))

        with it("leaves the collector off after the block when it was off before"):
            gc.disable()
            try:
                with SETTLED_HEAP.paused():
                    pass
                expect(gc.isenabled()).to(be_false)
            finally:
                gc.enable()
