"""Validate Fidelity Outputs: the shared scenarios the Python tiers replay.

Scenarios: story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/validate-fidelity-outputs-on-board/validate_fidelity_outputs_on_board_story.test.md.
Map: .context/story-map.md#e-validate-fidelity-outputs. Model: .context/kanban-model.md.

Steps reach the board, the session, and the Validate action only through the namespace a tier hands them
(`world.Ticket`, `world.Validate`, `world.sessions`), so the domain spec and the cdd tools spec replay the same steps.

Covered by the board app's TypeScript client specs in space/kanban/app, not here, because they have no Python
operation: Display Violations Band (both: board-page-view.tsx draws the band); Fix Report Violations (all four: the
board app writes the fix message, and reads an open report again after a tool call); Open Validation Report "Open a
violation's file at its line" (the Files app marks the line); Validate Fidelity "Send the fidelity to validate" (the
board app writes the command) and "Keep Validate off with nothing to check". Comment On Report Violation "Comment
on a violation of a folder" is covered by space/kanban/report_prompts_spec.py, which builds a violation on a folder
with no line, as no seeded report holds one; the board's comment box and its button are covered by the board's
story_tests/interact-with-knowledge-graph-using-ui-components/review-violations-in-a-violations-window/act-on-violations-in-the-violations-window/act-on-violations-in-the-violations-window.story.ui.spec.ts.
"""

from __future__ import annotations

import re


from expects import contain, equal, expect

from space.kanban.session_board_examples import (
    CHECKOUT_FLOW,
    ENTITY_ROOT_FILE,
    PET_VISITS,
    STORY_FILE,
    STORY_MAP,
    generated,
    seed_checkout_flow_held_on_violations,
    seed_checkout_flow_open,
)
from space.kanban.story_test import SharedStories, expect_action, expect_held_on_violations, progress_in
from harness.graph.saved_graph import SavedGraph

shared_stories = SharedStories("Validate Fidelity Outputs")

REPORTS = f".sessions/{CHECKOUT_FLOW.name}/validation-reports"
EARLIER_TACTICS_GRAPH =f"{REPORTS}/ddd-tactics-20200101T000000.json"
EARLIER_TACTICS_GRAPH_TEXT = "[]"
# Validate dates each report by the clock, so a report's name is matched, not spelled out.
TACTICS_REPORT_NAME = re.compile(r"^ddd-tactics-\d{8}T\d{6}\.md$")
@shared_stories.scenario("Validate Fidelity", "Count Validate done only with no graph-rule violations")  # id:st-uspxr3 id:sc-ujdy7t
def _(s):
    @s.given("pet-visits' story map is generated")
    def _(world):
        world.project.seed_session(PET_VISITS.with_log(generated("stories", "story_map")))
        world.session = world.sessions.held.load(world.project.sessions / PET_VISITS.name)
        world.stories = world.session.practice("stories").fidelities["story_map"].session_output

    @s.when("Claude Code validates the story map and finds no graph-rule violation")
    def _(world):
        world.session.log.by(None).validation(world.stories, [])

    @s.then("the session log ends with validate Stories story_map")
    def _(world):
        last = (world.project.sessions / PET_VISITS.name / "session.log").read_text(encoding="utf-8").splitlines()[-1]
        expect((last.split()[1:4], "graph-rule" in last)).to(equal((["validate", "Stories", "story_map"], False)))

    # A ticket reads its session's log once per read, as the board reads it afresh each time it draws the tile.
    @s.and_("the story_map tile marks Validate ✓")
    def _(world):
        expect_action(world.data_of(world.Ticket.load(PET_VISITS.name)), STORY_MAP, "validate", "done")

    @s.when("Claude Code validates it again and finds actor-named-in-step on map.md line 12")
    def _(world):
        world.session.log.by(None).validation(world.stories, ["graph-rule actor-named-in-step map.md:12"])

    @s.then("the session log ends with validate Stories story_map graph-rule actor-named-in-step map.md:12")
    def _(world):
        last = (world.project.sessions / PET_VISITS.name / "session.log").read_text(encoding="utf-8").splitlines()[-1]
        expect(last).to(contain(" validate Stories story_map graph-rule actor-named-in-step map.md:12"))

    @s.and_("the story_map tile marks Validate as violations again")
    def _(world):
        expect_held_on_violations(world.data_of(world.Ticket.load(PET_VISITS.name)), STORY_MAP)


@shared_stories.scenario("Validate Fidelity", "Allow Validate again on the same output")  # id:st-uspxr3 id:sc-sivgi8
def _(s):
    @s.given("checkout-flow's story map has violations")
    def _(world):
        seed_checkout_flow_held_on_violations(world.project)

    @s.when("the session board reads checkout-flow")
    def _(world):
        world.read = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name))

    @s.then("validate is on for story_map")
    def _(world):
        expect(progress_in(world.read, STORY_MAP)["allowed_actions"]).to(contain("validate"))


@shared_stories.scenario("Save Validation Report", "Save the report and the graph it checked")  # id:st-jdzczx id:sc-sbau7x
def _(s):
    @s.given("the session checkout-flow has an entity root with a private-method-naming violation")
    def _(world):
        world.project.seed_graph_example(ENTITY_ROOT_FILE)
        seed_checkout_flow_open(world.project)

    @s.when("Claude Code validates ddd-tactics on that file")
    def _(world):
        world.reply = world.Validate().validate(guidance=["ddd-tactics"], paths=[ENTITY_ROOT_FILE])
        world.reports = sorted((world.project.root / REPORTS).glob("ddd-tactics-*.md"))

    @s.then("the validation report is saved as validation-reports/ddd-tactics-20261101T100000.md naming private-method-naming")
    def _(world):
        saved = [(bool(TACTICS_REPORT_NAME.match(path.name)), "private-method-naming" in path.read_text(encoding="utf-8")) for path in world.reports]
        expect(saved).to(equal([(True, True)]))

    @s.and_("the graph it checked is saved beside it as ddd-tactics-20261101T100000.json, with the rule hits on its nodes")
    def _(world):
        hits = [hit.rule for hit in SavedGraph.from_file(world.reports[0].with_suffix(".json")).violations(["ddd"])]
        expect(hits).to(contain("private-method-naming"))

    @s.and_("Claude Code's reply says where the report is saved")
    def _(world):
        expect(str(world.reply)).to(contain(str(world.reports[0])))


@shared_stories.scenario("Save Validation Report", "Save one report for each listed guidance")  # id:st-jdzczx id:sc-xr6jdg
def _(s):
    @s.given("the session checkout-flow has edited files for ddd-tactics and stories-scenarios")
    def _(world):
        world.project.seed_graph_example(ENTITY_ROOT_FILE)
        world.project.seed_graph_example(STORY_FILE)
        seed_checkout_flow_open(world.project)

    @s.when("Claude Code validates ddd-tactics and stories-scenarios together")
    def _(world):
        world.Validate().validate(guidance=["ddd-tactics", "stories-scenarios"], paths=[ENTITY_ROOT_FILE, STORY_FILE])

    @s.then("validation-reports holds one stories-scenarios report and one ddd-tactics report")
    def _(world):
        reports = world.project.root / REPORTS
        expect((len(list(reports.glob("stories-scenarios-*.md"))), len(list(reports.glob("ddd-tactics-*.md"))))).to(equal((1, 1)))


@shared_stories.scenario("Save Validation Report", "Leave an earlier report's graph as it was")  # id:st-jdzczx id:sc-4cltbl
def _(s):
    @s.given("validation-reports holds ddd-tactics-20200101T000000.json")
    def _(world):
        world.project.seed_graph_example(ENTITY_ROOT_FILE)
        seed_checkout_flow_open(world.project)
        world.project.seed_file(EARLIER_TACTICS_GRAPH, EARLIER_TACTICS_GRAPH_TEXT)

    @s.when("Claude Code validates ddd-tactics again")
    def _(world):
        world.Validate().validate(guidance=["ddd-tactics"], paths=[ENTITY_ROOT_FILE])

    @s.then("ddd-tactics-20200101T000000.json is unchanged")
    def _(world):
        expect((world.project.root / EARLIER_TACTICS_GRAPH).read_text(encoding="utf-8")).to(equal(EARLIER_TACTICS_GRAPH_TEXT))
