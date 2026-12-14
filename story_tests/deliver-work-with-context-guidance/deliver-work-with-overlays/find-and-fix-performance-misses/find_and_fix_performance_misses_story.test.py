from __future__ import annotations

import shutil
from pathlib import Path

from expects import contain, equal, expect

import cdd_guidance.practices  # noqa: F401 - registers the practices and the Performance overlay
from cdd_guidance.practices.performance.graph_overlay import LATEST_FACT, PROFILE_FACT, TARGET_FACT
from cdd_guidance.practices.performance.rules import BY_SLUG
from cdd_guidance.practices.performance.spec_support import NodeWithFacts, latest_facts, target_facts
from harness.metrics.budget_test import BudgetTest
from harness.metrics.measure_types import MEMORY
from harness.metrics.spec_support.metrics_examples import RENAME_STEP, RENAME_TARGET, rename_speed, seed_fact_log
from harness.metrics.target import Target
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from story_test import and_, given, scenario, story, then, when

# Epic: Deliver Work With Context Guidance
# Sub-epic: Deliver Work With Overlays › Find And Fix Performance Misses
# Scenarios: find_and_fix_performance_misses_story.test.md
# Set Operation Target From Fixed Figure and Profile Release On Throwaway Copy are the agent following the overlay's
# Implementation and Hardening guidance, judged by validate's optimisation-cites-profile and profile-a-throwaway-copy;
# no code decides them, so they have no story test here. The overlay's real listing of the operations behind a step is
# tested in cdd_guidance/practices/performance/performance_graph_heavy_spec.py.

RENAME_OPERATION = "cdd_guidance.practices.stories.model.story_map.StoryNode.rename"
GRAPH_WORKER = "harness.graph.graph_worker.GraphWorker"


# Story: Trace Missed Scenario Target To Operations
# Actor: Agent
with story("Trace Missed Scenario Target To Operations"):
    with scenario("List the operations behind a step whose target was missed"):
        with given("the rename step holds a speed target of at most 0.3 s on dataset cdd-story-map"):
            self.facts = {TARGET_FACT: target_facts(RENAME_TARGET)}
        with and_("the log's latest fact for it is 2.8 s"):
            summary = f"{RENAME_STEP}: 2.8 s on c1 misses by 2.5 s speed at most 0.3 s on dataset cdd-story-map"
            self.facts[LATEST_FACT] = latest_facts(rename_speed(2.8, "c1"), False, summary)
            self.facts[PROFILE_FACT] = [RENAME_OPERATION]
        with when("the agent asks which operations to profile for the rename step"):
            self.step = NodeWithFacts("then the story is renamed on the map", RENAME_STEP, self.facts)
            self.to_profile = self.step.get_fact(PROFILE_FACT)
        with then("the rename step's node lists `StoryNode.rename` as an operation behind it, to profile"):
            expect(self.to_profile).to(equal([RENAME_OPERATION]))
        with and_("`latest-measurement-meets-target` reports the rename step: 2.8 s is past its limit of 0.3 s"):
            reports = [finding.message for finding in BY_SLUG["latest-measurement-meets-target"].check(self.step, None)]
            expect(reports[0]).to(contain(f"2.8 s on c1 misses by 2.5 s speed at most 0.3 s on dataset cdd-story-map. Profile the operations behind it: {RENAME_OPERATION}."))

    with scenario("List no operations behind a step whose target is met"):
        with given("the rename step's latest fact is 0.17 s against its 0.3 s target"):
            self.step = NodeWithFacts("then the story is renamed on the map", RENAME_STEP, {
                TARGET_FACT: target_facts(RENAME_TARGET), LATEST_FACT: latest_facts(rename_speed(0.17, "c2"), True, "met"), PROFILE_FACT: []})
        with when("the agent asks which operations to profile for the rename step"):
            self.to_profile = self.step.get_fact(PROFILE_FACT)
        with then("the rename step's node lists no operation to profile"):
            expect(self.to_profile).to(equal([]))


# Story: Measure Memory Growth Over Many Edits
# Actor: Agent
with story("Measure Memory Growth Over Many Edits"):
    with scenario("Record the memory a throwaway server grew over twenty edits"):
        with given("the graph worker's target is memory at most 10 MB on dataset twenty-story-edits"):
            self.project = Path(SPEC_FOLDERS.made(prefix="memory-growth-"))
            self.target = Target.from_type(GRAPH_WORKER, MEMORY, 10, "twenty-story-edits")
            self.log, self.history = seed_fact_log(self.project)
        with when("the agent runs the budget test that makes twenty story edits on a throwaway copy and measures the worker grown by 6 MB"):
            self.result = BudgetTest(self.log, self.history, machine="jeff-laptop").recorded(self.target, 6)
        with then("the log holds 6 MB of memory for the graph worker on the current commit, dataset twenty-story-edits"):
            fact = self.log.latest(GRAPH_WORKER, MEMORY)
            expect([fact.figure, fact.commit, fact.dataset]).to(equal([6, "c2", "twenty-story-edits"]))
        with and_("the target is met"):
            expect(self.result.is_met).to(equal(True))
            shutil.rmtree(self.project, ignore_errors=True)
