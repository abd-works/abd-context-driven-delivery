import gc

from expects import be_false, be_true, equal, expect
from mamba import after, before, context, description, it

from harness.process.heap_collections import CollectionsHeld, HeapCollections


class FakeClock:
    """Seconds that pass only when the spec says so."""

    def __init__(self) -> None:
        self.seconds = 100.0

    def now(self) -> float:
        return self.seconds


with description("the collections of the heap a process made") as self:
    with before.each:
        self.clock = FakeClock()
        self.collections = HeapCollections(self.clock.now)

        def collected(began: float, seconds: float, generation: int = 2) -> None:
            self.clock.seconds = began
            self.collections.called("start", {"generation": generation})
            self.clock.seconds = began + seconds
            self.collections.called("stop", {"generation": generation})

        self.collected = collected

    with context("with none made"):
        with it("should say none held the threads"):
            expect(self.collections.held_within(10)).to(equal(CollectionsHeld(0, 0.0, 0.0)))

    with context("with one long collection in the last seconds asked of"):
        with before.each:
            self.collected(100, 7.5)
            self.clock.seconds = 110

        with it("should count it, with its seconds and the longest"):
            expect(self.collections.held_within(10)).to(equal(CollectionsHeld(1, 7.5, 7.5)))

        with it("should count only the part of it within the seconds asked of"):
            expect(self.collections.held_within(5)).to(equal(CollectionsHeld(1, 2.5, 2.5)))

        with it("should leave it out of seconds that began after it ended"):
            expect(self.collections.held_within(2)).to(equal(CollectionsHeld(0, 0.0, 0.0)))

    with context("with several collections"):
        with before.each:
            self.collected(100, 3.0)
            self.collected(104, 0.5, generation=0)
            self.collected(105, 4.0)
            self.clock.seconds = 110

        with it("should add up their seconds and name the longest"):
            expect(self.collections.held_within(10)).to(equal(CollectionsHeld(3, 7.5, 4.0)))

    with context("with a collection still running"):
        with it("should count it up to now"):
            self.clock.seconds = 105
            self.collections.called("start", {"generation": 2})
            self.clock.seconds = 108
            expect(self.collections.held_within(10)).to(equal(CollectionsHeld(1, 3.0, 3.0)))

    with context("with very many short collections"):
        with it("should keep no more than it holds room for, the latest"):
            for each in range(HeapCollections.KEPT + 10):
                self.collected(100 + each, 0.5)
            self.clock.seconds = 100 + HeapCollections.KEPT + 10
            expect(self.collections.held_within(10**6).count).to(equal(HeapCollections.KEPT))

    with context("listening to the interpreter's collector"):
        with after.each:
            self.collections.stop_listening()

        with it("should listen once, however often it is asked to"):
            self.collections.listen()
            self.collections.listen()
            expect(sum(1 for callback in gc.callbacks if callback == self.collections.called)).to(equal(1))

        with it("should count a collection the interpreter makes"):
            self.collections.listen()
            gc.collect()
            expect(self.collections.held_within(10**6).count >= 1).to(be_true)

        with it("should stop listening when asked"):
            self.collections.listen()
            self.collections.stop_listening()
            expect(self.collections.called in gc.callbacks).to(be_false)
