"""A measure type: the kind of figure a target limits and a fact records, and which way is better."""
from expects import equal, expect, raise_error
from mamba import description, it

from harness.metrics.measure_types import COMPLEXITY, MEMORY, SPEED, MeasureType, UnknownMeasureType

with description("a measure type") as self:
    with it("should be found by its name"):
        expect(MeasureType.from_name("speed")).to(equal(SPEED))

    with it("should need a dataset for speed and memory alone"):
        expect([SPEED.needs_dataset, MEMORY.needs_dataset, COMPLEXITY.needs_dataset]).to(equal([True, True, False]))

    with it("should refuse a name no type has, listing the names it could be"):
        expect(lambda: MeasureType.from_name("sped")).to(raise_error(UnknownMeasureType, "no measure type is called 'sped': choose one of speed, memory, complexity, size, coupling, cohesion, duplication, maintainability, reuse"))
