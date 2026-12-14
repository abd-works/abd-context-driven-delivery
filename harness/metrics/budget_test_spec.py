"""A budget test: one measured fact recorded for a target's node on the head commit, and whether it meets the target."""
import shutil
from pathlib import Path

from expects import be_true, equal, expect, raise_error
from mamba import after, before, description, it

from harness.metrics.budget_test import BudgetTest, TargetNamesNoDataset
from harness.metrics.measure_types import COMPLEXITY, SPEED
from harness.metrics.measured_fact import ComplexityMeasurement
from harness.metrics.measured_fact_log import MeasuredFactLog
from harness.metrics.spec_support.fake_commit_history import FakeCommitHistory
from harness.metrics.target import Target
from space.session.spec_support.spec_folders import SPEC_FOLDERS

RENAME = "rename-story/rename-a-story/then-the-story-is-renamed"
TARGET = Target.from_type(RENAME, SPEED, 0.3, "cdd-story-map")

with description("a budget test") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="budget-test-"))
        self.history = FakeCommitHistory("c1", "c2")
        self.log = MeasuredFactLog(self.folder, self.history)
        self.budget = BudgetTest(self.log, self.history, machine="jeff-laptop")

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should record the figure on the head commit, machine and dataset"):
        self.budget.recorded(TARGET, 0.17)
        fact = self.log.latest(RENAME, SPEED)
        expect([fact.figure, fact.commit, fact.machine, fact.dataset, fact.target_limit]).to(equal([0.17, "c2", "jeff-laptop", "cdd-story-map", 0.3]))

    with it("should answer that a figure within the target meets it"):
        expect(self.budget.recorded(TARGET, 0.17).is_met).to(be_true)

    with it("should still record a figure that misses the target"):
        result = self.budget.recorded(TARGET, 2.8)
        expect([result.is_met, self.log.latest(RENAME, SPEED).figure]).to(equal([False, 2.8]))

    with it("should keep the person's word for a raised target"):
        self.budget.recorded(Target.from_type(RENAME, SPEED, 0.5, "cdd-story-map"), 0.4, raised_by="the person, 2026-12-15")
        expect(self.log.latest(RENAME, SPEED).raised_by).to(equal("the person, 2026-12-15"))

    with it("should refuse a speed target that names no dataset"):
        expect(lambda: self.budget.recorded(Target.from_type(RENAME, SPEED, 0.3), 0.17)).to(raise_error(TargetNamesNoDataset, f"the speed target of {RENAME} names no dataset to measure on"))

    with it("should record a complexity fact of its own pair"):
        self.budget.recorded(Target.from_type("harness.metrics.target.Target.met_by", COMPLEXITY, 10), 2)
        expect(self.log.latest("harness.metrics.target.Target.met_by", COMPLEXITY)).to(equal(ComplexityMeasurement("harness.metrics.target.Target.met_by", COMPLEXITY, 2, "c2", 10)))

    with it("should time an action and record the seconds it took"):
        result = self.budget.timed(TARGET, lambda: None)
        expect(result.is_met).to(be_true)
