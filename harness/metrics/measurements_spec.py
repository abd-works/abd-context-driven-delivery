"""A checkout's measurements: a figure recorded against a target on the head commit, the latest fact of a node read
back, and a target checked against it, met, missed, not measured, or made stale by a later commit."""
import shutil
from pathlib import Path

from expects import be_true, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.metrics.measure_types import COMPLEXITY, SPEED
from harness.metrics.measured_fact import CleanCodeMeasurement
from harness.metrics.measurements import Measurements, TargetNamesNoDataset
from harness.metrics.spec_support.fake_commit_history import FakeCommitHistory
from harness.metrics.target import Target
from space.session.spec_support.spec_folders import SPEC_FOLDERS

RENAME = "rename-story/rename-a-story/then-the-story-is-renamed"
TARGET = Target(RENAME, SPEED, 0.3, "cdd-story-map")
FILES = ["harness/graph/story_node.py"]

with description("a checkout's measurements") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="measurements-"))
        self.history = FakeCommitHistory("c1", "c2")
        self.measurements = Measurements(self.root, self.history)

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("recording a figure"):
        with it("should record it on the head commit and the dataset, under the checkout's measured facts and the generic name of what is measured"):
            self.measurements.record(TARGET, 0.17)
            fact = self.measurements.latest(RENAME, SPEED)
            expect([fact.figure, fact.commit, fact.product, fact.dataset, fact.target_limit]).to(equal([0.17, "c2", "cdd-knowledge-graph", "cdd-story-map", 0.3]))
            expect((self.root / ".context" / "measured-facts" / "c2.jsonl").is_file()).to(be_true)

        with it("should record it under the name a product gives itself"):
            Measurements(self.root, self.history, product="bookshop").record(TARGET, 0.17)
            expect(self.measurements.latest(RENAME, SPEED).product).to(equal("bookshop"))

        with it("should answer that a figure within the target meets it"):
            expect(self.measurements.record(TARGET, 0.17).is_met).to(be_true)

        with it("should still record a figure that misses the target"):
            result = self.measurements.record(TARGET, 2.8)
            expect([result.is_met, self.measurements.latest(RENAME, SPEED).figure]).to(equal([False, 2.8]))

        with it("should keep the person's word for a raised target"):
            self.measurements.record(Target(RENAME, SPEED, 0.5, "cdd-story-map"), 0.4, raised_by="the person, 2026-12-15")
            expect(self.measurements.latest(RENAME, SPEED).raised_by).to(equal("the person, 2026-12-15"))

        with it("should refuse a speed target that names no dataset"):
            expect(lambda: self.measurements.record(Target(RENAME, SPEED, 0.3), 0.17)).to(raise_error(TargetNamesNoDataset, f"the speed target of {RENAME} names no dataset to measure on"))

        with it("should record a complexity fact of its own pair"):
            self.measurements.record(Target("harness.metrics.target.Target.met_by", COMPLEXITY, 10), 2)
            expect(self.measurements.latest("harness.metrics.target.Target.met_by", COMPLEXITY)).to(equal(CleanCodeMeasurement("harness.metrics.target.Target.met_by", COMPLEXITY, 2, "c2", 10)))

        with it("should time an action and record the seconds it took"):
            expect(self.measurements.timed(TARGET, lambda: None).is_met).to(be_true)

    with it("should answer the latest fact of every node measured, one for each of its types and datasets"):
        Measurements(self.root, FakeCommitHistory("c1")).record(TARGET, 2.8)
        fast = self.measurements.record(TARGET, 0.17).fact
        small = self.measurements.record(Target(RENAME, SPEED, 0.3, "ten-story-map"), 0.05).fact
        paths = self.measurements.record(Target("harness.metrics.target.Target.met_by", COMPLEXITY, 10), 2).fact
        expect(self.measurements.latest_of_every_node()).to(equal([fast, small, paths]))

    with context("checking a target"):
        with it("should find a target never measured not measured"):
            result = self.measurements.checked(TARGET)
            expect([result.is_measured, result.summary()]).to(equal([False, f"{RENAME}: speed at most 0.3 s on dataset cdd-story-map is not measured"]))

        with context("whose latest fact is within it"):
            with before.each:
                self.measurements.record(TARGET, 0.17)

            with it("should find it met by the latest figure"):
                expect(self.measurements.checked(TARGET).is_met).to(be_true)

            with it("should find it current when no later commit changed its files"):
                expect(self.measurements.checked(TARGET, FILES).is_current).to(be_true)

            with it("should find it stale when a later commit changed its files, naming that commit"):
                self.history.committed("c3", FILES)
                result = self.measurements.checked(TARGET, FILES)
                expect([result.is_current, result.stale_after]).to(equal([False, "c3"]))

        with context("whose latest fact is past it"):
            with before.each:
                self.measurements = Measurements(self.root, FakeCommitHistory("c1"))
                self.measurements.record(TARGET, 2.8)

            with it("should find it missed"):
                expect(self.measurements.checked(TARGET).is_met).to(equal(False))

            with it("should name the figure, the limit and the commit"):
                expect(self.measurements.checked(TARGET).summary()).to(equal(f"{RENAME}: 2.8 s on c1 misses by 2.5 s speed at most 0.3 s on dataset cdd-story-map"))
