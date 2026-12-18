from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect

from guidance_page_project import CHECKOUT_FLOW, GuidancePageProject, write_checkout_flow
from space.kanban.graph_view_examples import SCENARIOS, SCENARIOS_TEXT, STORY_MAP, STORY_MAP_TEXT
from story_test import and_, background, but_, given, scenario, story, then, when

# checkout-flow's fidelities by slug, of Stories and DDD, the practices it has on, in stage order: those the chat bar's
# dots stand for (GuidanceSelection.fidelities).
DISCOVERY = ["stories-story-map", "ddd-bounded-context"]
SPECIFICATION = ["stories-scenarios", "ddd-model"]
DISCOVERY_AND_SPECIFICATION = [*DISCOVERY, *SPECIFICATION]
EVERY_STAGE = [*DISCOVERY_AND_SPECIFICATION, "stories-acceptance-tests", "ddd-tactics", "stories-hardening"]
# The collections of rules of the story map and of the scenarios, by the key the session offers them under.
STORY_MAP_RULES = "stories/story_map"
SCENARIOS_RULES = "stories/scenarios"
# Seed: checkout-flow's scenarios ending at a When no Then answers, the one violation of the scenarios' rules
# (and-chaining); its story map's two epics each hold a single child, the story map's two (child-count-fits-layer).
SCENARIOS_ENDING_AT_WHEN = SCENARIOS_TEXT + "*When* the Person restores the ticket's card  \n"


def chosen(selection: dict) -> list[str]:
    """The stages the guidance panel draws pressed, by title, in the board's order."""
    return [stage["title"] for stage in selection["stages"] if stage["is_selected"]]


def stories_on(selection: dict) -> bool:
    return next(practice["is_selected"] for practice in selection["practices"] if practice["key"] == "stories")


def stories_count(selection: dict) -> int:
    """The one count the Stories chip shows (PracticeSelection.violation_count)."""
    return next(practice["violation_count"] for practice in selection["practices"] if practice["key"] == "stories")


def rules_offered(selection: dict) -> list[str]:
    """The keys of the collections of rules the selection offers every pane."""
    return [rules["key"] for rules in selection["rules"]]


def write_checkout_flow_with_no_stage(repository: Path) -> None:
    """checkout-flow's record before anyone chose a stage: its guidance keeps no stages at all."""
    write_checkout_flow(repository)
    file = repository / CHECKOUT_FLOW
    record = json.loads(file.read_text(encoding="utf-8"))
    del record["guidance"]["stages"]
    file.write_text(json.dumps(record), encoding="utf-8")

# Epic: Filter All UIs By Stage And Fidelity
# Orders: 0.9.2.1

# Story: Toggle Stages
# Actor: Person
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
# | ### Domain terms
# |
# | - [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) — the stages chosen, the practices and patterns on, the fidelities selected under them and the format groups chosen, which one session shows in every pane.
# | - [stage](../../../../space/session/practices/.context/practices-model.md#stageselection) — one stage of the CDD approach in the session, such as Discovery or Specification, and whether it is chosen; choosing a stage shows the fidelities of every practice at that stage.
# |
# | ### Evidence
# |
# | | Source | Note |
# | |--------|------|
# | | `.context/story-map.md`, Toggle Stages | Requested 2026-12-07, "toggle stages (select multiple if desired)"; replaces Display Stage Strip and Display Stage Fidelities, whose scenarios move here |
# | | `.context/story-map.md` before 5a3313a68, Display Stage Fidelities | Observed: pressing a stage shows that stage's fidelities, tinted while it is not the stage in progress |
# | | `space/session/practices/guidance_selection.py` `GuidanceSelection.toggle`, `fidelities` | a stage toggles beside those chosen; before anyone chose stages, it toggles beside the one the session's ticket stands in; no stage chosen means every stage; a press another chat or page makes at the same moment is kept beside this one |
# | | `space/session/practices/.context/practices-model.md`, StageSelection | `stage-selection.toggle`: several stages may be chosen at once |
with story("Toggle Stages"):
    with scenario("Choose a second stage beside the first"):
        with given("checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has the [stage](../../../../space/session/practices/.context/practices-model.md#stageselection) Discovery chosen"):
            self.page = GuidancePageProject()
            write_checkout_flow(self.page.repository)
            expect(chosen(self.page.guidance())).to(equal(["Discovery"]))
        with when("the **Person** chooses the stage Specification too in the guidance panel"):
            # GuidancePanel.toggleGuidance -> Session.toggle_guidance -> GuidanceSelection.toggle
            self.drawn = self.page.press("stage", "specification")
        with then("the guidance panel shows Discovery and Specification chosen"):
            expect(chosen(self.drawn)).to(equal(["Discovery", "Specification"]))
        with and_("the chat bar shows the fidelities ++story map++, ++bounded context++, ++scenarios++ and ++domain model++"):
            # What the chat bar's dots stand for: the fidelities the stages and practices chosen cover (GuidanceSelection.fidelities).
            expect(self.drawn["fidelities"]).to(equal(DISCOVERY_AND_SPECIFICATION))
        with and_("++scenarios++ and ++domain model++ are tinted, since checkout-flow stands in Discovery"):
            # The tint is the chat bar's own drawing, of a fidelity whose stage is not the one the ticket stands in; the chat bar
            # is deferred (the person, 2026-12-17), so only the stage the tint compares with is checked: Discovery, the ticket's.
            # A ticket answers the stage it stands in as its column (Ticket.column).
            expect(self.page.ask(self.page.repository, "ticket.show", {"ticket": "checkout-flow"})["column"]["name"]).to(equal("Discovery"))
    with scenario("Turn a stage off"):
        with given("checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stages Discovery and Specification chosen"):
            self.page = GuidancePageProject()
            write_checkout_flow(self.page.repository)
            self.page.press("stage", "specification")
            expect(chosen(self.page.guidance())).to(equal(["Discovery", "Specification"]))
        with when("the **Person** turns the stage Discovery off in the guidance panel"):
            self.drawn = self.page.press("stage", "discovery")
        with then("the guidance panel shows only Specification chosen"):
            expect(chosen(self.drawn)).to(equal(["Specification"]))
        with and_("the chat bar shows the fidelities ++scenarios++ and ++domain model++"):
            expect(self.drawn["fidelities"]).to(equal(SPECIFICATION))
        with but_("not ++story map++ or ++bounded context++"):
            expect(self.drawn["fidelities"]).not_to(contain(*DISCOVERY))
    with scenario("Choose a stage beside the one the ticket stands in before any stage was chosen"):
        with given("checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has no stage chosen yet"):
            self.page = GuidancePageProject()
            write_checkout_flow_with_no_stage(self.page.repository)
            expect(self.page.guidance()["is_stage_chosen"]).to(equal(False))
        with when("the **Person** chooses the stage Specification in the guidance panel"):
            self.drawn = self.page.press("stage", "specification")
        with then("the guidance panel shows Discovery and Specification chosen"):
            # Before anyone chose, the stage the ticket stands in shows chosen (GuidanceSelection._chosen_stages), so the press
            # chooses beside it.
            expect(chosen(self.drawn)).to(equal(["Discovery", "Specification"]))
    with scenario("Turn the last stage off to show every stage"):
        with given("checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has only the stage Specification chosen"):
            self.page = GuidancePageProject()
            write_checkout_flow(self.page.repository)
            self.page.press("stage", "specification")
            self.page.press("stage", "discovery")
            expect(chosen(self.page.guidance())).to(equal(["Specification"]))
        with when("the **Person** turns the stage Specification off in the guidance panel"):
            self.drawn = self.page.press("stage", "specification")
        with then("the guidance panel shows no stage chosen"):
            expect([chosen(self.drawn), self.drawn["is_stage_chosen"]]).to(equal([[], True]))
        with and_("the chat bar shows the fidelities of every stage: ++story map++, ++bounded context++, ++scenarios++ and ++domain model++, and those of Implementation and Hardening"):
            # No stage chosen filters nothing, so every stage's fidelities of the practices on show, in stage order.
            expect(self.drawn["fidelities"]).to(equal(EVERY_STAGE))
    with scenario("Keep two stage presses made at the same moment"):
        with given("checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stage Discovery chosen"):
            self.page = GuidancePageProject()
            write_checkout_flow(self.page.repository)
            self.drawn_before = self.page.guidance()
            expect(chosen(self.drawn_before)).to(equal(["Discovery"]))
        with when("the **Person** chooses the stage Specification in the guidance panel while another chat chooses the stage Implementation on the same session"):
            # The other chat's press lands after the Person's page drew Discovery alone; the Person's press reads session.json
            # again while it holds it (GuidanceSelection._select_while_held), so it chooses beside both, never from what its page drew.
            self.page.press("stage", "implementation")
            self.drawn = self.page.press("stage", "specification")
        with then("the guidance panel shows Discovery, Specification and Implementation chosen"):
            expect(chosen(self.drawn)).to(equal(["Discovery", "Specification", "Implementation"]))
    with scenario("A stage turned off no longer counts the violations of its fidelities' rules"):
        with given("checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stages Discovery and Specification chosen, with Stories on"):
            self.page = GuidancePageProject()
            write_checkout_flow(self.page.repository)
            self.page.press("stage", "specification")
            expect([chosen(self.page.guidance()), stories_on(self.page.guidance())]).to(equal([["Discovery", "Specification"], True]))
        with and_("checkout-flow's live graph holds 2 violations of the story map's rules, two epics that each hold a single child, and 1 of the scenarios' rules, a When no Then answers"):
            self.page.write(STORY_MAP, STORY_MAP_TEXT)
            self.page.write(SCENARIOS, SCENARIOS_ENDING_AT_WHEN)
            # Each file read with its own rules, as the File Explorer and the Content Viewer read an open file, with no validate run.
            self.page.ask(self.page.repository, "session.graph_trees", {"session": "checkout-flow", "paths": [STORY_MAP, SCENARIOS]})
            for path in (STORY_MAP, SCENARIOS):
                self.page.ask(self.page.repository, "session.file", {"session": "checkout-flow", "path": path, "rules": True})
        with and_("the Stories chip in the guidance panel counts 3 violations"):
            # PracticeViolationsView draws PracticeSelection.violation_count inside the Stories chip.
            expect(stories_count(self.page.guidance())).to(equal(3))
        with when("the **Person** turns the stage Specification off in the guidance panel"):
            # Every When of a scenario runs before its first Then (story_test), so each keeps its own answer.
            self.turned_off = self.page.press("stage", "specification")
        with then("the Stories chip counts 2 violations, those of the story map's rules alone"):
            expect(stories_count(self.turned_off)).to(equal(2))
        with and_("every pane leaves out the scenarios' rules, so none shows a callout of them"):
            # Every pane reads its callouts and counts from the rules the selection offers (GuidanceSelection.rules).
            expect([STORY_MAP_RULES in rules_offered(self.turned_off), SCENARIOS_RULES in rules_offered(self.turned_off)]).to(equal([True, False]))
        with when("the **Person** chooses the stage Specification again"):
            self.drawn = self.page.press("stage", "specification")
        with then("the Stories chip counts 3 violations again, with no validate run"):
            expect([stories_count(self.drawn), (self.page.repository / ".sessions" / "checkout-flow" / "validation-reports").exists()]).to(equal([3, False]))
    with scenario("Show every stage in the guidance panel, the chosen ones pressed"):
        with given("checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stage Specification chosen"):
            self.page = GuidancePageProject()
            write_checkout_flow(self.page.repository)
            self.page.press("stage", "specification")
            self.page.press("stage", "discovery")
        with when("the **Person** opens the guidance page on checkout-flow"):
            # GuidancePanel reads the open session's stages (session.guidance_selection) and draws each with StageSelectionView.
            # Every When of a scenario runs before its first Then (story_test), so each keeps its own answer.
            self.opened = self.page.guidance()
        with then("the guidance panel draws the stages Discovery, Specification, Implementation and Hardening in that order, each with its mark"):
            # The marks are the page's to draw; the page tier of this story checks them.
            expect([stage["title"] for stage in self.opened["stages"]]).to(equal(["Discovery", "Specification", "Implementation", "Hardening"]))
        with and_("only Specification is drawn pressed, filled orange"):
            # The look is the page's; what is pressed is the session's answer.
            expect(chosen(self.opened)).to(equal(["Specification"]))
        with when("the **Person** chooses the stage Implementation too in the guidance panel"):
            self.drawn = self.page.press("stage", "implementation")
        with then("Specification and Implementation are drawn pressed, as the session answers the press"):
            expect(chosen(self.drawn)).to(equal(["Specification", "Implementation"]))
