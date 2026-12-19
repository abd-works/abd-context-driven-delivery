from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect, raise_error

from guidance_page_project import GuidancePageProject, write_checkout_flow
from space.session.practices.guidance_selection import UnknownSelectionPart
from story_test import and_, but_, given, pending, scenario, story, then, when

# checkout-flow's fidelities by slug, of Stories and DDD, the practices it has on, in stage order: those the chat bar's
# dots stand for (GuidanceSelection.fidelities).
DISCOVERY = ["stories-story-map", "ddd-bounded-context"]
DISCOVERY_AND_SPECIFICATION = [*DISCOVERY, "stories-scenarios", "ddd-model"]
SESSION = "session=.sessions/checkout-flow/session.json"
FIDELITY_NOT_SELECTABLE = (
    "Not built: the guidance panel offers no control for a fidelity of its own (FidelitySessionOutput.select is in the "
    "panel model only), and \"Offer a switch for each stage and practice and none for a fidelity\" says it offers none; "
    "a stage and a practice together name the fidelities. Walked 2026-12-19: no fidelity control on the panel."
)
PANES_FOLLOW_THE_STAGES = (
    "The panes' drawing is proven by show-only-chosen-stages-and-fidelities.story.ui_e2e_spec.py beside "
    "show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.py. Walked 2026-12-19: each pane drops the "
    "Specification nodes and files, but the Knowledge Graph does so 2.6 to 7 s after the press, not within a second."
)


def fidelities_counted(selection: dict) -> list[str]:
    """The fidelities the stages and practices chosen name, by slug, which every action runs on."""
    return selection["fidelities"]


def open_on_discovery() -> GuidancePageProject:
    """checkout-flow with the stage Discovery chosen, with Stories and DDD on."""
    page = GuidancePageProject()
    write_checkout_flow(page.repository)
    return page


# Epic: Filter All UIs By Stage And Fidelity
# Orders: 0.9.2.2

# Story: Toggle Fidelities
# Actor: Person
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
# | ### Evidence
# |
# | | Source | Note |
# | |--------|------|
# | | `.context/story-map.md`, Toggle Fidelities | replaces Select Fidelity and Select Several Fidelities, whose scenarios move here |
# | | `.context/story-map.md` before 5a3313a68, Select Fidelity | Observed: pressing a dot selects that fidelity; nothing is sent to the chat |
# | | `.context/story-map.md` before 5a3313a68, Select Several Fidelities | Observed (commit a585473e3): a press adds a fidelity to the selection or takes it out, and an action runs one command on every selected fidelity |
# | | `space/session/practices/.context/practices-model.md`, FidelitySessionOutput | `fidelity-session-output.select`: the fidelity shown in every window; selecting a fidelity of a stage not chosen chooses its stage too |
# | | `space/session/practices/guidance_selection.py` `commands_on` | one command for every fidelity selected, naming the session, so the chat works on them in one turn |
# |
# | Intended: the guidance selection derives its fidelities from the stages and practices today; selecting a fidelity of its own is `FidelitySessionOutput.select`, which the panel model adds.
with story("Toggle Fidelities"):
    with scenario("Select a fidelity"):
        pending(FIDELITY_NOT_SELECTABLE)
        with given("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stage Discovery chosen"):
            pending(FIDELITY_NOT_SELECTABLE)
        with but_("no [fidelity](../../../space/session/practices/.context/practices-model.md#fidelitysessionoutput) selected"):
            pending(FIDELITY_NOT_SELECTABLE)
        with when("the **Person** selects the fidelity ++story map++ in the guidance panel"):
            pending(FIDELITY_NOT_SELECTABLE)
        with then("the guidance panel shows ++story map++ selected"):
            pending(FIDELITY_NOT_SELECTABLE)
        with but_("nothing is sent to the chat"):
            pending(FIDELITY_NOT_SELECTABLE)
    with scenario("Select a second fidelity for one command on both"):
        pending(FIDELITY_NOT_SELECTABLE)
        with given("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the [fidelity](../../../space/session/practices/.context/practices-model.md#fidelitysessionoutput) ++story map++ selected"):
            pending(FIDELITY_NOT_SELECTABLE)
        with when("the **Person** selects the fidelity ++bounded context++ too in the guidance panel"):
            pending(FIDELITY_NOT_SELECTABLE)
        with then("the guidance panel shows ++story map++ and ++bounded context++ selected"):
            pending(FIDELITY_NOT_SELECTABLE)
        with and_("the generate command reads */actions-generate stories-story-map ddd-bounded-context session=.sessions/checkout-flow/session.json*, with the formats chosen"):
            pending(FIDELITY_NOT_SELECTABLE)
    with scenario("Take a fidelity out of the selection"):
        pending(FIDELITY_NOT_SELECTABLE)
        with given("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the [fidelities](../../../space/session/practices/.context/practices-model.md#fidelitysessionoutput) ++story map++ and ++bounded context++ selected"):
            pending(FIDELITY_NOT_SELECTABLE)
        with when("the **Person** takes ++bounded context++ out of the selection in the guidance panel"):
            pending(FIDELITY_NOT_SELECTABLE)
        with then("the guidance panel shows only ++story map++ selected"):
            pending(FIDELITY_NOT_SELECTABLE)
        with and_("the generate command names *stories-story-map* alone"):
            pending(FIDELITY_NOT_SELECTABLE)
    with scenario("Selecting a fidelity of a stage not chosen chooses its stage"):
        pending(FIDELITY_NOT_SELECTABLE)
        with given("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has only the stage Discovery chosen"):
            pending(FIDELITY_NOT_SELECTABLE)
        with when("the **Person** selects the [fidelity](../../../space/session/practices/.context/practices-model.md#fidelitysessionoutput) ++scenarios++ in the guidance panel"):
            pending(FIDELITY_NOT_SELECTABLE)
        with then("the guidance panel shows the stages Discovery and Specification chosen"):
            pending(FIDELITY_NOT_SELECTABLE)
        with and_("++scenarios++ selected"):
            pending(FIDELITY_NOT_SELECTABLE)
    with scenario("Every open pane shows only the stages and fidelities chosen"):
        # examples: example-1, example-2, example-3, example-4
        # outline-examples: {"example-1": {"pane": "File Explorer", "what it shows": "the story map's files, *.context/story-map.md* and *.context/thin-slice.md*", "what it hides": "the scenario files and the domain model files"}, "example-2": {"pane": "Knowledge Graph app", "what it shows": "the epics, sub-epics, stories and increments", "what it hides": "the scenarios, steps and domain classes"}, "example-3": {"pane": "Story UI", "what it shows": "the epics, sub-epics and stories of the story map", "what it hides": "the scenarios and steps under the stories"}, "example-4": {"pane": "Content Viewer", "what it shows": "the rules of the story map as callouts beside *.context/story-map.md*", "what it hides": "the callouts of other fidelities' rules"}}
        pending(PANES_FOLLOW_THE_STAGES)
        with given("the File Explorer, the Knowledge Graph app, the Story UI and the Content Viewer are open under the guidance panel"):
            pending(PANES_FOLLOW_THE_STAGES)
        with and_("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stages Discovery and Specification chosen"):
            pending(PANES_FOLLOW_THE_STAGES)
        with when("the **Person** turns the stage Specification off in the guidance panel"):
            pending(PANES_FOLLOW_THE_STAGES)
        with then("within a second the {pane} shows {what it shows}"):
            pending(PANES_FOLLOW_THE_STAGES)
        with but_("it shows {what it hides}"):
            pending(PANES_FOLLOW_THE_STAGES)
    with scenario("A stage turned off leaves every open pane"):
        pending(PANES_FOLLOW_THE_STAGES)
        with given("the File Explorer, the Knowledge Graph app and the Story UI are open under the guidance panel"):
            pending(PANES_FOLLOW_THE_STAGES)
        with and_("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stages Discovery and Specification chosen"):
            pending(PANES_FOLLOW_THE_STAGES)
        with when("the **Person** turns Specification off in the guidance panel"):
            pending(PANES_FOLLOW_THE_STAGES)
        with then("within a second none of the three panes shows a file, node or scenario of a Specification fidelity"):
            pending(PANES_FOLLOW_THE_STAGES)
    with scenario("Offer a switch for each stage and practice and none for a fidelity"):
        with given("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stage Discovery chosen, with Stories and DDD on"):
            self.page = open_on_discovery()
        with when("the **Person** opens the guidance page on checkout-flow"):
            self.drawn = self.page.guidance()
        with then("the guidance panel draws a switch for each stage, Discovery, Specification, Implementation and Hardening, and one for each practice"):
            expect(([stage["title"] for stage in self.drawn["stages"]], [practice["key"] for practice in self.drawn["practices"]])).to(equal((["Discovery", "Specification", "Implementation", "Hardening"], ["stories", "ddd", "ux", "clean_engineering", "bdd"])))
        with but_("no switch for a fidelity, since a stage and a practice together name each fidelity"):
            expect(lambda: self.page.press("fidelity", "stories-story-map")).to(raise_error(UnknownSelectionPart))
        with and_("the fidelities that count are ++story map++ and ++bounded context++, those Discovery names of Stories and DDD"):
            expect(fidelities_counted(self.drawn)).to(equal(DISCOVERY))
    with scenario("Choosing a stage adds its fidelities to every action"):
        with given("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stage Discovery chosen, with Stories and DDD on"):
            self.page = open_on_discovery()
        with when("the **Person** chooses the stage Specification too in the guidance panel"):
            self.drawn = self.page.press("stage", "specification")
        with then("the fidelities that count are ++story map++, ++bounded context++, ++scenarios++ and ++domain model++"):
            expect(fidelities_counted(self.drawn)).to(equal(DISCOVERY_AND_SPECIFICATION))
        with and_("the generate command reads */actions-generate stories-story-map ddd-bounded-context stories-scenarios ddd-model session=.sessions/checkout-flow/session.json*, with the formats chosen"):
            expect(self.drawn["commands"]["generate"]).to(contain(f"/actions-generate {' '.join(DISCOVERY_AND_SPECIFICATION)} {SESSION}"))
    with scenario("Turning a practice off takes its fidelities out of every action"):
        with given("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stages Discovery and Specification chosen, with Stories and DDD on"):
            self.page = open_on_discovery()
            self.page.press("stage", "specification")
        with when("the **Person** turns DDD off in the guidance panel"):
            self.drawn = self.page.press("practice", "ddd")
        with then("the fidelities that count are ++story map++ and ++scenarios++"):
            expect(fidelities_counted(self.drawn)).to(equal(["stories-story-map", "stories-scenarios"]))
        with and_("the generate command names *stories-story-map stories-scenarios* alone"):
            expect(self.drawn["commands"]["generate"]).to(contain(f"/actions-generate stories-story-map stories-scenarios {SESSION}"))
    with scenario("Refuse a fidelity chosen on its own"):
        with given("checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stage Discovery chosen, with Stories and DDD on"):
            self.page = open_on_discovery()
            self.before = self.page.guidance()
        with when("the **Person** has a chat choose the fidelity ++story map++ on its own in checkout-flow's guidance selection"):
            self.refused = lambda: self.page.press("fidelity", "stories-story-map")
        with then("the guidance selection refuses it, naming the parts it takes: stage, practice, format, master, files, rules, rule, cross_file and rules_counted"):
            expect(self.refused).to(raise_error(UnknownSelectionPart, contain("the parts are stage, practice, format, master, files, rules, rule, cross_file, rules_counted")))
        with and_("it still counts ++story map++ and ++bounded context++, its version unchanged"):
            self.after = self.page.guidance()
            expect((fidelities_counted(self.after), self.after["version"])).to(equal((DISCOVERY, self.before["version"])))
