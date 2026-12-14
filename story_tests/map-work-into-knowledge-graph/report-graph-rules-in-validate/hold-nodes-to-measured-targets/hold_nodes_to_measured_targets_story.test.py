from __future__ import annotations

import shutil
from pathlib import Path

from expects import be_none, contain, equal, expect, raise_error

from harness.metrics.measure_types import SPEED
from harness.metrics.measured_fact_log import FactAlreadyRecorded, MeasuredFactLogUnreadable
from harness.metrics.target import Target
from harness.metrics.spec_support.metrics_examples import (
    MAINTAINABILITY_TARGET,
    RENAME_STEP,
    RENAME_STEP_FILES,
    RENAME_TARGET,
    module_maintainability,
    rename_speed,
    seed_measurements,
)
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from story_test import and_, given, scenario, story, then, when

# Epic: Map Work Into Knowledge Graph
# Sub-epic: Report Graph Rules In Validate › Hold Nodes To Measured Targets
# Scenarios: hold_nodes_to_measured_targets_story.test.md


def _project() -> Path:
    return Path(SPEC_FOLDERS.made(prefix="measured-targets-"))


# Story: Record Measured Fact For Commit
# Actor: Knowledge Graph
with story("Record Measured Fact For Commit"):
    with scenario("Record a speed fact for the commit it measured"):
        with given("the measured fact log holds no fact"):
            self.project = _project()
            self.measurements, self.history = seed_measurements(self.project)
        with when("a budget test records 0.17 s of speed for the rename step on commit c2, of the product cdd-knowledge-graph and dataset cdd-story-map"):
            self.measurements.record(RENAME_TARGET, 0.17)
        with then("the log holds one fact, the ++[fast rename fact](#map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/record-measured-fact-for-commit/fast-rename-fact)++, naming the rename step's path identity, speed, 0.17 s, commit c2, the product cdd-knowledge-graph and dataset cdd-story-map"):
            expect(self.measurements.facts_of(RENAME_STEP, SPEED)).to(equal([rename_speed(0.17, "c2")]))
            shutil.rmtree(self.project, ignore_errors=True)

    with scenario("Refuse a second figure for the same node on one commit"):
        with given("the log holds the ++[fast rename fact](#map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/record-measured-fact-for-commit/fast-rename-fact)++, 0.17 s of speed for the rename step on commit c2, product cdd-knowledge-graph, dataset cdd-story-map"):
            self.project = _project()
            self.measurements, _ = seed_measurements(self.project, rename_speed(0.17, "c2"))
        with when("a budget test records 0.19 s for the same step, type, product and dataset on commit c2"):
            self.record = lambda: self.measurements.record(RENAME_TARGET, 0.19)
        with then("the record is refused with FactAlreadyRecorded naming the step's path identity and commit c2, and the log still holds 0.17 s"):
            expect(self.record).to(raise_error(FactAlreadyRecorded, f"{RENAME_STEP} already has a speed figure on commit c2"))
            expect(self.measurements.latest(RENAME_STEP, SPEED).figure).to(equal(0.17))
            shutil.rmtree(self.project, ignore_errors=True)

    with scenario("Keep a figure of another dataset on the same commit"):
        with given("the log holds the 0.17 s speed fact of the rename step on commit c2 for dataset cdd-story-map"):
            self.project = _project()
            self.measurements, _ = seed_measurements(self.project, rename_speed(0.17, "c2"))
        with when("a budget test records 0.05 s for the same step on commit c2 for dataset ten-story-map"):
            self.measurements.record(Target(RENAME_STEP, SPEED, 0.3, "ten-story-map"), 0.05)
        with then("the log holds both facts"):
            expect(self.measurements.facts_of(RENAME_STEP, SPEED)).to(equal([rename_speed(0.17, "c2"), rename_speed(0.05, "c2", dataset="ten-story-map")]))
            shutil.rmtree(self.project, ignore_errors=True)


# Story: Keep Measured Facts In Repository
# Actor: Knowledge Graph
with story("Keep Measured Facts In Repository"):
    with scenario("Write each commit's facts to its own file"):
        with given("the log holds the rename step's facts on commits c1 and c2"):
            self.project = _project()
            seed_measurements(self.project, rename_speed(2.8, "c1"), rename_speed(0.17, "c2"))
        with when("the log's folder is listed"):
            folder = self.project / ".context" / "measured-facts"
            self.files = {file.name: len(file.read_text(encoding="utf-8").splitlines()) for file in sorted(folder.iterdir())}
        with then("it holds `.context/measured-facts/c1.jsonl` and `.context/measured-facts/c2.jsonl`, each one line"):
            expect(self.files).to(equal({"c1.jsonl": 1, "c2.jsonl": 1}))
            shutil.rmtree(self.project, ignore_errors=True)

    with scenario("Read the facts back across commits in commit order"):
        with given("the log holds the rename step's facts on commits c1 and c2"):
            self.project = _project()
            self.measurements, _ = seed_measurements(self.project, rename_speed(2.8, "c1"), rename_speed(0.17, "c2"))
        with when("the facts of the rename step's speed are read"):
            self.facts = self.measurements.facts_of(RENAME_STEP, SPEED)
        with then("they are 2.8 s on c1 then 0.17 s on c2, and the latest is 0.17 s on c2"):
            expect([(fact.figure, fact.commit) for fact in self.facts]).to(equal([(2.8, "c1"), (0.17, "c2")]))
            expect(self.measurements.latest(RENAME_STEP, SPEED)).to(equal(rename_speed(0.17, "c2")))
            shutil.rmtree(self.project, ignore_errors=True)

    with scenario("Refuse a line the log cannot read"):
        with given('the measured fact log\'s file for commit c2 holds a line cut off part way, `{"node": "rename step", "figure":`'):
            self.project = _project()
            self.measurements, _ = seed_measurements(self.project)
            folder = self.project / ".context" / "measured-facts"
            folder.mkdir(parents=True)
            (folder / "c2.jsonl").write_text('{"node": "rename step", "figure":\n', encoding="utf-8")
        with when("the facts of the rename step's speed are read"):
            try:
                self.measurements.facts_of(RENAME_STEP, SPEED)
                self.refusal = None
            except MeasuredFactLogUnreadable as error:
                self.refusal = error
        with then("the read is refused with MeasuredFactLogUnreadable naming `.context/measured-facts/c2.jsonl` and line 1"):
            expect([Path(self.refusal.file).as_posix().endswith(".context/measured-facts/c2.jsonl"), self.refusal.line]).to(equal([True, 1]))
            shutil.rmtree(self.project, ignore_errors=True)


# Story: Check Latest Fact Against Node Target
# Actor: Validate
with story("Check Latest Fact Against Node Target"):
    with scenario("Pass a target the latest fact meets"):
        with given("the rename step's target is speed at most 0.3 s on dataset cdd-story-map"):
            self.project = _project()
            self.target = RENAME_TARGET
        with and_("the log holds 2.8 s on c1 and 0.17 s on c2"):
            self.measurements, self.history = seed_measurements(self.project, rename_speed(2.8, "c1"), rename_speed(0.17, "c2"))
        with when("the target is checked"):
            self.result = self.measurements.checked(self.target)
        with then("it is met by 0.17 s on c2"):
            expect([self.result.is_met, self.result.fact.figure, self.result.fact.commit]).to(equal([True, 0.17, "c2"]))
            shutil.rmtree(self.project, ignore_errors=True)

    with scenario("Miss a target the latest fact is past"):
        with given("the rename step's target is speed at most 0.3 s on dataset cdd-story-map"):
            self.project = _project()
            self.target = RENAME_TARGET
        with and_("the log holds 2.8 s on c1 alone"):
            self.measurements, self.history = seed_measurements(self.project, rename_speed(2.8, "c1"), commits=("c1",))
        with when("the target is checked"):
            self.result = self.measurements.checked(self.target)
        with then("it is missed, naming 2.8 s, the limit 0.3 s and commit c1"):
            expect(self.result.is_met).to(equal(False))
            expect(self.result.summary()).to(contain("2.8 s on c1 misses by 2.5 s speed at most 0.3 s"))
            shutil.rmtree(self.project, ignore_errors=True)

    with scenario("Meet a target where a higher figure is better"):
        with given("a module's target is maintainability at least 20"):
            self.project = _project()
            self.target = MAINTAINABILITY_TARGET
        with and_("the log holds a maintainability figure of 35 for the module on c2"):
            self.measurements, self.history = seed_measurements(self.project, module_maintainability(35, "c2"))
        with when("the target is checked"):
            self.result = self.measurements.checked(self.target)
        with then("it is met by 35 on c2"):
            expect([self.result.is_met, self.result.fact.figure, self.result.fact.commit]).to(equal([True, 35, "c2"]))
            shutil.rmtree(self.project, ignore_errors=True)

    with scenario("Say a target has no measured fact yet"):
        with given("the rename step's target is speed at most 0.3 s on dataset cdd-story-map"):
            self.project = _project()
            self.target = RENAME_TARGET
        with and_("the log holds no fact for the rename step"):
            self.measurements, self.history = seed_measurements(self.project)
        with when("the target is checked"):
            self.result = self.measurements.checked(self.target)
        with then("it is not measured"):
            expect([self.result.is_measured, self.result.fact]).to(equal([False, None]))
            shutil.rmtree(self.project, ignore_errors=True)


# Story: Report Stale Measurement
# Actor: Validate
with story("Report Stale Measurement"):
    with scenario("Call a fact current when no later commit changed the node's files"):
        with given("the log holds 0.17 s on c2 for the rename step"):
            self.project = _project()
            self.measurements, self.history = seed_measurements(self.project, rename_speed(0.17, "c2"))
        with and_("the history is c1, c2, and no commit after c2"):
            expect(self.history.order()).to(equal(["c1", "c2"]))
        with when("the target is checked"):
            self.result = self.measurements.checked(RENAME_TARGET, RENAME_STEP_FILES)
        with then("the measurement is current"):
            expect(self.result.is_current).to(equal(True))
            shutil.rmtree(self.project, ignore_errors=True)

    with scenario("Call a fact stale when a later commit changed the node's files"):
        with given("the log holds 0.17 s on c2 for the rename step"):
            self.project = _project()
            self.measurements, self.history = seed_measurements(self.project, rename_speed(0.17, "c2"))
        with and_("commit c3, after c2, changes the rename step's files"):
            self.history.committed("c3", RENAME_STEP_FILES)
        with when("the target is checked"):
            self.result = self.measurements.checked(RENAME_TARGET, RENAME_STEP_FILES)
        with then("the measurement is stale, naming commit c3"):
            expect([self.result.is_current, self.result.stale_after]).to(equal([False, "c3"]))
            shutil.rmtree(self.project, ignore_errors=True)
