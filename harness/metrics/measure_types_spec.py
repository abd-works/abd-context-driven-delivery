"""A measure type: the kind of figure a target limits and a fact records, and which way is better."""
from expects import be_false, be_true, equal, expect, raise_error
from mamba import context, description, it

from harness.metrics.measure_types import MAINTAINABILITY, SPEED, MeasureType, UnknownMeasureType

with description("a measure type") as self:
    with it("should be found by its name"):
        expect(MeasureType.from_name("speed")).to(equal(SPEED))

    with it("should name each of the nine types"):
        expect(tuple(each.name for each in MeasureType.every())).to(equal(("speed", "memory", "complexity", "size", "coupling", "cohesion",
                                              "duplication", "maintainability", "reuse")))

    with it("should refuse a name no type has, listing the names it could be"):
        expect(lambda: MeasureType.from_name("sped")).to(raise_error(UnknownMeasureType, "no measure type is called 'sped': choose one of speed, memory, complexity, size, coupling, cohesion, duplication, maintainability, reuse"))

    with context("that is better lower"):
        with it("should keep a figure at its limit within it"):
            expect(SPEED.is_within(0.3, 0.3)).to(be_true)

        with it("should not keep a figure above its limit within it"):
            expect(SPEED.is_within(0.31, 0.3)).to(be_false)

    with context("that is better higher"):
        with it("should keep a figure above its limit within it"):
            expect(MAINTAINABILITY.is_within(35, 20)).to(be_true)
