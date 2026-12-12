"""A model made from the knowledge graph while work holds the graph still, made once (card 6c070de9e1fc), or not made at
all when the work already holds one made from the graph as held (card 900007e4b7d3)."""

from expects import be, equal, expect
from mamba import before, context, description, it

from harness.graph.held_still import HeldStill


class _Maker:
    """Makes a new model each time it is asked, counting how often."""

    def __init__(self) -> None:
        self.made = 0

    def make(self) -> object:
        self.made += 1
        return object()


with description("a model made from the knowledge graph") as self:
    with before.each:
        self.maker = _Maker()

    with context("with the graph held still"):
        with it("should make the model once for one key"):
            with HeldStill.held():
                first = HeldStill.made("map", self.maker.make)
                expect(HeldStill.made("map", self.maker.make)).to(be(first))

        with it("should make a model for each key"):
            with HeldStill.held():
                HeldStill.made("map", self.maker.make)
                HeldStill.made("slice", self.maker.make)
            expect(self.maker.made).to(equal(2))

        with it("should keep what an outer hold made inside an inner one"):
            with HeldStill.held():
                first = HeldStill.made("map", self.maker.make)
                with HeldStill.held():
                    expect(HeldStill.made("map", self.maker.make)).to(be(first))

    with context("with the graph held still and a model already made of it kept"):
        with it("should answer the model kept rather than make one"):
            kept = object()
            with HeldStill.held():
                HeldStill.keep("map", kept)
                expect(HeldStill.made("map", self.maker.make)).to(be(kept))

        with it("should make none"):
            with HeldStill.held():
                HeldStill.keep("map", object())
                HeldStill.made("map", self.maker.make)
            expect(self.maker.made).to(equal(0))

        with it("should keep the model made first for a key"):
            with HeldStill.held():
                first = HeldStill.made("map", self.maker.make)
                HeldStill.keep("map", object())
                expect(HeldStill.made("map", self.maker.make)).to(be(first))

    with context("with a model kept while the graph is not held still"):
        with it("should make the model when asked, since the graph may change before then"):
            HeldStill.keep("map", object())
            HeldStill.made("map", self.maker.make)
            expect(self.maker.made).to(equal(1))

    with context("with the graph no longer held still"):
        with it("should make the model again, since the graph may have changed"):
            with HeldStill.held():
                HeldStill.made("map", self.maker.make)
            HeldStill.made("map", self.maker.make)
            expect(self.maker.made).to(equal(2))

    # Card 2f5349326f11: the writes of a node edit in its other formats drew each drawing from a model made again, four
    # times for a story's rename, while the graph changed in nothing between them.
    with context("with the graph held still while it counts no change"):
        with before.each:
            self.changes = 0
            self.first = None
            with HeldStill.held(lambda: self.changes):
                self.first = HeldStill.made("map", self.maker.make)
                self.again = HeldStill.made("map", self.maker.make)

        with it("should make the model once"):
            expect(self.again).to(be(self.first))

    with context("with the graph held still while it counts a change"):
        with before.each:
            self.changes = 0
            with HeldStill.held(lambda: self.changes):
                HeldStill.made("map", self.maker.make)
                self.changes += 1
                HeldStill.made("map", self.maker.make)

        with it("should make the model again for the graph as it is after the change"):
            expect(self.maker.made).to(equal(2))
