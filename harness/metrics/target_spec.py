"""A target: a limit of one measure type on one node, set by the person in the node's own source."""
from expects import be_false, be_true, equal, expect
from mamba import context, description, it

from harness.metrics.measure_types import COMPLEXITY, MAINTAINABILITY, SPEED
from harness.metrics.target import Target

RENAME = "rename-story/rename-a-story/then-the-story-is-renamed"

with description("a target") as self:
    with it("should read as a person writes it"):
        expect(Target(RENAME, SPEED, 0.3, "cdd-story-map").wording()).to(equal("speed at most 0.3 s on dataset cdd-story-map"))

    with context("of speed"):
        with it("should be met by a figure at its limit"):
            expect(Target(RENAME, SPEED, 0.3, "cdd-story-map").met_by(0.3)).to(be_true)

        with it("should not be met by a figure just above its limit"):
            expect(Target(RENAME, SPEED, 0.3, "cdd-story-map").met_by(0.31)).to(be_false)

        with it("should be met by a figure within its limit"):
            expect(Target(RENAME, SPEED, 0.3, "cdd-story-map").met_by(0.17)).to(be_true)

        with it("should say how far a figure past its limit misses it"):
            expect(Target(RENAME, SPEED, 0.3, "cdd-story-map").missed_by(2.8)).to(equal(2.5))

        with it("should not name its dataset when it names none"):
            expect(Target(RENAME, SPEED, 0.3).names_its_dataset).to(be_false)

        with it("should be looser than a smaller limit"):
            expect(Target(RENAME, SPEED, 0.5, "cdd-story-map").is_looser_than(0.3)).to(be_true)

    with context("of complexity"):
        with it("should need no dataset"):
            expect(Target("harness.metrics.target.Target.met_by", COMPLEXITY, 10).names_its_dataset).to(be_true)

    with context("of maintainability"):
        with it("should be met by a figure above its lower limit"):
            expect(Target("harness/metrics/target.py", MAINTAINABILITY, 20).met_by(35)).to(be_true)

        with it("should be looser than a larger limit"):
            expect(Target("harness/metrics/target.py", MAINTAINABILITY, 15).is_looser_than(20)).to(be_true)
