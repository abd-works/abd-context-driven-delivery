"""The measured fact log: each commit's facts in a file of their own, only ever added to, read back in commit order."""
import shutil
from pathlib import Path

from expects import be_none, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.metrics.measure_types import MAINTAINABILITY, SPEED
from harness.metrics.measured_fact import CleanCodeMeasurement, PerformanceMeasurement
from harness.metrics.measured_fact_log import FactAlreadyRecorded, MeasuredFactLog, MeasuredFactLogUnreadable
from harness.metrics.spec_support.fake_commit_history import FakeCommitHistory
from space.session.spec_support.spec_folders import SPEC_FOLDERS

RENAME = "rename-story/rename-a-story/then-the-story-is-renamed"


def _speed(figure: float, commit: str, dataset: str = "cdd-story-map") -> PerformanceMeasurement:
    return PerformanceMeasurement(RENAME, SPEED, figure, commit, 0.3, product="cdd-knowledge-graph", dataset=dataset)


with description("the measured fact log") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="measured-facts-"))
        self.history = FakeCommitHistory("c1", "c2")
        self.log = MeasuredFactLog(self.folder, self.history)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with a speed fact recorded on c1"):
        with before.each:
            self.log.record(_speed(2.8, "c1"))

        with it("should keep it in c1's own file"):
            expect([file.name for file in self.folder.iterdir()]).to(equal(["c1.jsonl"]))

        with it("should read it back as the fact that was recorded"):
            expect(self.log.latest(RENAME, SPEED)).to(equal(_speed(2.8, "c1")))

        with it("should refuse a second figure for the node on c1"):
            expect(lambda: self.log.record(_speed(2.5, "c1"))).to(raise_error(FactAlreadyRecorded, f"{RENAME} already has a speed figure on commit c1"))

        with it("should keep another dataset's figure on c1"):
            self.log.record(_speed(4.1, "c1", dataset="five-thousand-lines"))
            expect([fact.figure for fact in self.log.facts_of(RENAME, SPEED)]).to(equal([2.8, 4.1]))

        with context("and another on c2"):
            with before.each:
                self.log.record(_speed(0.17, "c2"))

            with it("should read them back oldest commit first"):
                expect([fact.commit for fact in self.log.facts_of(RENAME, SPEED)]).to(equal(["c1", "c2"]))

            with it("should answer the c2 figure as the latest"):
                expect(self.log.latest(RENAME, SPEED).figure).to(equal(0.17))

    with context("with facts of several nodes on c1 and c2"):
        with before.each:
            for node in ("rename", "add", "remove"):
                for commit in ("c1", "c2"):
                    MeasuredFactLog(self.folder, self.history).record(PerformanceMeasurement(node, SPEED, 0.2, commit, 0.3, product="cdd-knowledge-graph", dataset="cdd-story-map"))
            self.latest = [self.log.latest(node, SPEED).commit for node in ("rename", "add", "remove")]

        with it("should answer each node's latest fact"):
            expect(self.latest).to(equal(["c2", "c2", "c2"]))

        with it("should ask the history for its commits once, however many nodes are asked for"):
            expect(self.history.times_asked).to(equal(1))

        with it("should answer a fact recorded after it was read"):
            self.history.committed("c3")
            self.log.record(_speed(0.1, "c3"))
            expect(self.log.latest(RENAME, SPEED).commit).to(equal("c3"))

    with it("should answer no latest fact for a node never measured"):
        expect(self.log.latest(RENAME, SPEED)).to(be_none)

    with it("should ask the history nothing while no fact is kept"):
        self.log.latest(RENAME, SPEED)
        expect(self.history.times_asked).to(equal(0))

    with it("should leave out a fact of a commit the history does not hold"):
        self.log.record(_speed(2.8, "of-another-branch"))
        expect(self.log.latest(RENAME, SPEED)).to(be_none)

    with it("should keep a maintainability fact of its own pair"):
        self.log.record(CleanCodeMeasurement("harness/metrics/target.py", MAINTAINABILITY, 35, "c2", 20))
        expect(self.log.latest("harness/metrics/target.py", MAINTAINABILITY)).to(equal(CleanCodeMeasurement("harness/metrics/target.py", MAINTAINABILITY, 35, "c2", 20)))

    with context("with a line cut off part way"):
        with before.each:
            self.folder.mkdir(parents=True, exist_ok=True)
            (self.folder / "c2.jsonl").write_text('{"node": "rename step", "figure":\n', encoding="utf-8")

        with it("should refuse to read it, naming the file and line"):
            expect(lambda: self.log.facts_of(RENAME, SPEED)).to(raise_error(MeasuredFactLogUnreadable))

        with it("should name line 1 of c2's file"):
            try:
                self.log.facts_of(RENAME, SPEED)
            except MeasuredFactLogUnreadable as error:
                expect(str(error)).to(contain(f"{self.folder / 'c2.jsonl'}:1 is not a measured fact"))
