from __future__ import annotations

import shutil
from pathlib import Path

from expects import be_none, contain, equal, expect

import cdd_guidance.practices  # noqa: F401 - registers the practices and the Performance overlay
from cdd_guidance.practices.performance.graph_overlay import LATEST_FACT, RAISED_FACT, TARGET_FACT, WrittenTarget
from cdd_guidance.practices.performance.performance import Performance
from cdd_guidance.practices.performance.rules import BY_SLUG
from cdd_guidance.practices.performance.spec_support import NodeWithFacts, latest_facts, target_facts
from harness.metrics.measure_types import SPEED
from harness.metrics.measured_fact import PerformanceMeasurement
from harness.metrics.spec_support.metrics_examples import RENAME_STEP, RENAME_TARGET, rename_speed, seed_measurements
from harness.metrics.target import Target
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from story_test import and_, but_, given, scenario, story, then, when

# Epic: Deliver Work With Context Guidance
# Sub-epic: Deliver Work With Overlays › Hold Work To Performance Targets
# Scenarios: hold_work_to_performance_targets_story.test.md
# The rules read the facts the overlay records on a node; the overlay's real read of a scenarios file over a throwaway
# git repository is tested in cdd_guidance/practices/performance/performance_graph_heavy_spec.py.

RENAME_STEP_TEXT = "the story is renamed on the map (target: speed at most 0.3 s on dataset cdd-story-map)"


def _step(*facts: dict[str, object]) -> NodeWithFacts:
    merged: dict[str, object] = {}
    for each in facts:
        merged.update(each)
    return NodeWithFacts("then the story is renamed on the map", RENAME_STEP, merged)


# Story: Name Performance Target Where Risk Is Real
# Actor: Agent
with story("Name Performance Target Where Risk Is Real"):
    with scenario("Name a target on a story whose source shows a slowdown"):
        with given("the session has the Performance overlay on"):
            self.performance = Performance()
        with and_("the source records that renaming a story took 2.8 s"):
            self.source = "renaming a story took 2.8 s on the CDD story map (2026-12-11)"
        with when("the agent generates stories-story-map"):
            self.guidance = self.performance.section_text("Guidance")
        with then("the instructions it follows tell it to name a speed target on Rename Story and on no story whose source shows no risk"):
            expect(self.guidance).to(contain("name a speed or memory target on an epic or a story only where a source shows the risk"))


# Story: Put Target Figure In Scenario Then Step
# Actor: Agent
# background-examples: {"rename target": {"target": "target", "example": "rename target", "written in": "the rename step: \"the story is renamed on the map (target: speed at most 0.3 s on dataset cdd-story-map)\"", "type": "speed", "limit": "0.3 s", "dataset": "cdd-story-map", "group": "target"}, "target with no dataset": {"target": "target", "example": "target with no dataset", "written in": "the rename step: \"the story is renamed on the map (target: speed at most 0.3 s)\"", "type": "speed", "limit": "0.3 s", "dataset": "(none)", "group": "target"}, "raised rename target": {"target": "target", "example": "raised rename target", "written in": "the rename step: \"the story is renamed on the map (target: speed at most 0.5 s on dataset cdd-story-map)\"", "type": "speed", "limit": "0.5 s", "dataset": "cdd-story-map", "group": "target"}, "batch memory target": {"target": "target", "example": "batch memory target", "written in": "the docstring of `Graph.batch`: \"Target: memory at most 6 MB on dataset twenty-story-edits\"", "type": "memory", "limit": "6 MB", "dataset": "twenty-story-edits", "group": "target"}, "no target": {"target": "target", "example": "no target", "written in": "the rename step: \"the story is renamed on the map\"", "type": "(none)", "limit": "(none)", "dataset": "(none)", "group": "target"}}
with story("Put Target Figure In Scenario Then Step"):
    with scenario("Read a target from a Then step onto its node"):
        with given("the session has the Performance overlay on"):
            self.overlay = Performance().graph_overlay
        with when("the agent writes the rename target into the rename step"):
            self.target = WrittenTarget.in_step(RENAME_STEP_TEXT).on(RENAME_STEP, "change_stories_story.test.md")
        with then("the rename step's node holds a speed target of at most 0.3 s on dataset cdd-story-map"):
            expect(self.target.wording()).to(equal("speed at most 0.3 s on dataset cdd-story-map"))

    with scenario("Read a memory target from an operation's docstring"):
        with given("the session has the Performance overlay on"):
            self.overlay = Performance().graph_overlay
        with when("the agent writes the line \"Target: memory at most 6 MB on dataset twenty-story-edits\" into the docstring of the operation `Graph.batch`"):
            self.target = WrittenTarget.in_docstring("Target: memory at most 6 MB on dataset twenty-story-edits").on("harness.graph.graph.Graph.batch", "graph.py")
        with then("the operation's node holds the batch memory target, memory at most 6 MB on dataset twenty-story-edits"):
            expect(self.target.wording()).to(equal("memory at most 6 MB on dataset twenty-story-edits"))

    with scenario("Leave a step with no target notation alone"):
        with given("the session has the Performance overlay on"):
            self.overlay = Performance().graph_overlay
        with when('the agent writes the rename step as "the story is renamed on the map", with no target notation'):
            self.written = WrittenTarget.in_step("the story is renamed on the map")
        with then("the step's node holds no target"):
            expect(self.written).to(be_none)


# Story: Refuse Target Without Dataset
# Actor: Validate
with story("Refuse Target Without Dataset"):
    with scenario("Report a speed target that names no dataset"):
        with given("the rename step holds the target with no dataset"):
            self.step = _step({TARGET_FACT: target_facts(Target(RENAME_STEP, SPEED, 0.3))})
        with when("Claude Code validates stories-scenarios with the Performance overlay on"):
            self.reports = [finding.message for finding in BY_SLUG["target-names-its-dataset"].check(self.step, None)]
        with then("`target-names-its-dataset` reports the rename step: its speed target names no dataset to measure on"):
            expect(self.reports).to(equal(["Its speed target names no dataset to measure on: write `(target: speed at most 0.3 s on dataset <name>)`."]))


# Story: Record Speed Fact On Each Commit
# Actor: Heavy Budget Test
with story("Record Speed Fact On Each Commit"):
    with scenario("Record the timed figure as a fact on the current commit"):
        with given("the rename step holds the rename target"):
            self.project = Path(SPEC_FOLDERS.made(prefix="speed-fact-"))
            self.target = RENAME_TARGET
        with and_("the checkout is at commit c2"):
            self.measurements, self.history = seed_measurements(self.project)
        with when("the budget test times a rename at 0.17 s"):
            self.result = self.measurements.record(self.target, 0.17)
        with then("the measured fact log holds 0.17 s of speed for the rename step on c2, of the product cdd-knowledge-graph, dataset cdd-story-map"):
            expect(self.measurements.latest(RENAME_STEP, SPEED)).to(equal(rename_speed(0.17, "c2")))
        with and_("the budget test answers that the target is met"):
            expect(self.result.is_met).to(equal(True))
            shutil.rmtree(self.project, ignore_errors=True)

    with scenario("Fail the budget test when the figure misses the target"):
        with given("the rename step holds the rename target"):
            self.project = Path(SPEC_FOLDERS.made(prefix="speed-fact-"))
            self.measurements, self.history = seed_measurements(self.project)
        with when("the budget test times a rename at 2.8 s"):
            self.result = self.measurements.record(RENAME_TARGET, 2.8)
        with then("the fact of 2.8 s is still recorded"):
            expect(self.measurements.latest(RENAME_STEP, SPEED).figure).to(equal(2.8))
        with and_("the budget test answers that the target is missed by 2.5 s"):
            expect([self.result.is_met, RENAME_TARGET.missed_by(self.result.fact.figure)]).to(equal([False, 2.5]))
            shutil.rmtree(self.project, ignore_errors=True)


# Story: Report Target Without Budget Test
# Actor: Validate
with story("Report Target Without Budget Test"):
    with scenario("Report a target no fact was ever recorded for"):
        with given("the rename step holds the rename target"):
            self.facts = {TARGET_FACT: target_facts(RENAME_TARGET)}
        with but_("the measured fact log holds no fact for the rename step"):
            self.facts[LATEST_FACT] = None
        with when("Claude Code validates stories-acceptance-tests with the Performance overlay on"):
            self.reports = [finding.message for finding in BY_SLUG["target-has-budget-test"].check(_step(self.facts), None)]
        with then("`target-has-budget-test` reports the rename step: no budget test has recorded its speed"):
            expect(self.reports[0]).to(contain("No budget test has recorded its target (speed at most 0.3 s on dataset cdd-story-map)"))

    with scenario("Pass a target a budget test has recorded"):
        with given("the rename step holds the rename target"):
            self.facts = {TARGET_FACT: target_facts(RENAME_TARGET)}
        with and_("the log holds 0.17 s for the rename step on c2"):
            self.facts[LATEST_FACT] = latest_facts(rename_speed(0.17, "c2"), True, "met")
        with when("Claude Code validates stories-acceptance-tests with the Performance overlay on"):
            self.reports = [finding.message for finding in BY_SLUG["target-has-budget-test"].check(_step(self.facts), None)]
        with then("`target-has-budget-test` reports nothing for the rename step"):
            expect(self.reports).to(equal([]))


# Story: Refuse Target Raised Without Person
# Actor: Validate
RAISED_TARGET = Target(RENAME_STEP, SPEED, 0.5, "cdd-story-map")
with story("Refuse Target Raised Without Person"):
    with scenario("Report a target looser than the last one measured against"):
        with given("the log holds 0.17 s for the rename step on c2, measured against a limit of 0.3 s"):
            self.fact = rename_speed(0.17, "c2")
        with and_("the rename step now holds the raised rename target"):
            self.target = RAISED_TARGET
        with but_("no fact records who raised it"):
            expect(self.fact.raised_by).to(equal(""))
        with when("Claude Code validates stories-scenarios with the Performance overlay on"):
            raised = Performance().graph_overlay.raised_without_person(self.target, self.fact)
            self.reports = [finding.message for finding in BY_SLUG["budget-raised-only-by-person"].check(_step({RAISED_FACT: raised}), None)]
        with then("`budget-raised-only-by-person` reports the rename step: its limit went from 0.3 s to 0.5 s with no person's word recorded"):
            expect(self.reports[0]).to(contain("its limit went from 0.3 s to 0.5 s with no person's word recorded"))

    with scenario("Pass a raise the person's word is recorded for"):
        with given("the rename step holds the raised rename target"):
            self.target = RAISED_TARGET
        with and_('the log holds 0.4 s for the rename step on c3, measured against 0.5 s, raised by "the person, 2026-12-15: renames of 5,000-line maps may take 0.5 s"'):
            self.fact = PerformanceMeasurement(RENAME_STEP, SPEED, 0.4, "c3", 0.5, "the person, 2026-12-15: renames of 5,000-line maps may take 0.5 s",
                                               product="cdd-knowledge-graph", dataset="cdd-story-map")
        with when("Claude Code validates stories-scenarios with the Performance overlay on"):
            raised = Performance().graph_overlay.raised_without_person(self.target, self.fact)
            self.reports = [finding.message for finding in BY_SLUG["budget-raised-only-by-person"].check(_step({RAISED_FACT: raised}), None)]
        with then("`budget-raised-only-by-person` reports nothing for the rename step"):
            expect(self.reports).to(equal([]))
