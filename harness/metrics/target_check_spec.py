"""A target check: whether the latest measured fact meets its target, and whether a later commit made it stale."""
import shutil
from pathlib import Path

from expects import be_false, be_true, equal, expect
from mamba import after, before, context, description, it

from harness.metrics.measure_types import SPEED
from harness.metrics.measured_fact import PerformanceMeasurement
from harness.metrics.measured_fact_log import MeasuredFactLog
from harness.metrics.spec_support.fake_commit_history import FakeCommitHistory
from harness.metrics.target import Target
from harness.metrics.target_check import TargetCheck
from space.session.spec_support.spec_folders import SPEC_FOLDERS

RENAME = "rename-story/rename-a-story/then-the-story-is-renamed"
TARGET = Target.from_type(RENAME, SPEED, 0.3, "cdd-story-map")
FILES = ["harness/graph/story_node.py"]

with description("a target check") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="target-check-"))
        self.history = FakeCommitHistory("c1", "c2")
        self.log = MeasuredFactLog(self.folder, self.history)
        self.check = TargetCheck(self.log, self.history)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    def _measured(self, figure, commit):
        self.log.record(PerformanceMeasurement(RENAME, SPEED, figure, commit, 0.3, machine="jeff-laptop", dataset="cdd-story-map"))

    with it("should find a target never measured not measured"):
        result = self.check.checked(TARGET)
        expect([result.is_measured, result.summary()]).to(equal([False, f"{RENAME}: speed at most 0.3 s on dataset cdd-story-map is not measured"]))

    with context("whose latest fact is within it"):
        with before.each:
            self._measured(2.8, "c1")
            self._measured(0.17, "c2")

        with it("should find it met by the latest figure"):
            expect(self.check.checked(TARGET).is_met).to(be_true)

        with it("should find it current when no later commit changed its files"):
            expect(self.check.checked(TARGET, FILES).is_current).to(be_true)

        with it("should find it stale when a later commit changed its files, naming that commit"):
            self.history.committed("c3", FILES)
            result = self.check.checked(TARGET, FILES)
            expect([result.is_current, result.stale_after]).to(equal([False, "c3"]))

    with context("whose latest fact is past it"):
        with before.each:
            self._measured(2.8, "c1")

        with it("should find it missed"):
            expect(self.check.checked(TARGET).is_met).to(be_false)

        with it("should name the figure, the limit and the commit"):
            expect(self.check.checked(TARGET).summary()).to(equal(f"{RENAME}: 2.8 s on c1 misses by 2.5 s speed at most 0.3 s on dataset cdd-story-map"))
