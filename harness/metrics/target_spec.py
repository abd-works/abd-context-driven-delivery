"""A target: a limit of one measure type on one node, set by the person in the node's own source."""
from expects import be_a, be_false, be_true, equal, expect
from mamba import context, description, it

from harness.metrics.measure_types import COMPLEXITY, MAINTAINABILITY, SPEED
from harness.metrics.target import ComplexityTarget, PerformanceTarget, Target

RENAME = "rename-story/rename-a-story/then-the-story-is-renamed"

with description("a target") as self:
    with it("should be made as the pair of its measure type"):
        expect(Target.from_type(RENAME, SPEED, 0.3, "cdd-story-map")).to(be_a(PerformanceTarget))

    with it("should read as a person writes it"):
        expect(Target.from_type(RENAME, SPEED, 0.3, "cdd-story-map").wording()).to(equal("speed at most 0.3 s on dataset cdd-story-map"))

    with context("of speed"):
        with it("should be met by a figure within its limit"):
            expect(Target.from_type(RENAME, SPEED, 0.3, "cdd-story-map").met_by(0.17)).to(be_true)

        with it("should say how far a figure past its limit misses it"):
            expect(Target.from_type(RENAME, SPEED, 0.3, "cdd-story-map").missed_by(2.8)).to(equal(2.5))

        with it("should not name its dataset when it names none"):
            expect(Target.from_type(RENAME, SPEED, 0.3).names_its_dataset).to(be_false)

        with it("should be looser than a smaller limit"):
            expect(Target.from_type(RENAME, SPEED, 0.5, "cdd-story-map").is_looser_than(0.3)).to(be_true)

    with context("of complexity"):
        with it("should need no dataset"):
            target = Target.from_type("harness.metrics.target.Target.met_by", COMPLEXITY, 10)
            expect([type(target), target.names_its_dataset]).to(equal([ComplexityTarget, True]))

    with context("of maintainability"):
        with it("should be met by a figure above its lower limit"):
            expect(Target.from_type("harness/metrics/target.py", MAINTAINABILITY, 20).met_by(35)).to(be_true)

        with it("should be looser than a larger limit"):
            expect(Target.from_type("harness/metrics/target.py", MAINTAINABILITY, 15).is_looser_than(20)).to(be_true)
