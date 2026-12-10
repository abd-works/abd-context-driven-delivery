"""A model made from the knowledge graph while work holds the graph still, made once (card 6c070de9e1fc)."""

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

    with context("with the graph no longer held still"):
        with it("should make the model again, since the graph may have changed"):
            with HeldStill.held():
                HeldStill.made("map", self.maker.make)
            HeldStill.made("map", self.maker.make)
            expect(self.maker.made).to(equal(2))
