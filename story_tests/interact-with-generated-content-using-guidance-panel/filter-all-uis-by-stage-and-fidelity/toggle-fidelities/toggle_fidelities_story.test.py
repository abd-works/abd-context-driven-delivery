from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import be_false, equal, expect, start_with

from guidance_page_project import CHECKOUT_FLOW, GuidancePageProject, write_checkout_flow
from harness.chat.chat import ChatMailbox
from story_test import and_, but_, given, scenario, story, then, when

# Epic: Filter All UIs By Stage And Fidelity
# The panel draws each fidelity as FidelitySessionOutputView, whose press is proven in guidance-page.test.tsx; the steps
# here call what its generated client calls, and read the selection again as a page opened later does.

STORY_MAP = ("stories", "story_map")
BOUNDED_CONTEXT = ("ddd", "bounded_context")
SCENARIOS = ("stories", "scenarios")


def open_panel() -> GuidancePageProject:
    page = GuidancePageProject()
    write_checkout_flow(page.repository)
    return page


def select(page: GuidancePageProject, fidelity: tuple[str, str], is_selected: bool = True) -> None:
    """The press on fidelity's button: FidelitySessionOutputClientGenerated.select."""
    practice, name = fidelity
    page.ask(page.repository, "fidelity-session-output.select", {"session": CHECKOUT_FLOW, "practice": practice, "fidelity": name, "is_selected": is_selected})


def shown(page: GuidancePageProject) -> dict:
    return page.ask(page.repository, "session.guidance_selection", {"session": "checkout-flow"})


def selected(guidance: dict) -> list[tuple[str, str]]:
    return [(fidelity["practice_name"], fidelity["name"]) for practice in guidance["practices"] for fidelity in practice["fidelity_outputs"] if fidelity["is_selected"]]


def chosen_stages(guidance: dict) -> list[str]:
    return [stage["title"] for stage in guidance["stages"] if stage["is_selected"]]


# Story: Toggle Fidelities
# Actor: Person
with story("Toggle Fidelities"):
    with scenario("Select a fidelity"):
        with given("checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stage Discovery chosen"):
            self.page = open_panel()
            expect(chosen_stages(shown(self.page))).to(equal(["Discovery"]))
        with but_("no [fidelity](../../../../space/session/practices/.context/practices-model.md#fidelitysessionoutput) selected"):
            expect(selected(shown(self.page))).to(equal([]))
        with when("the Person selects the fidelity ++story map++ in the guidance panel"):
            with patch.object(ChatMailbox, "put") as self.sent:
                select(self.page, STORY_MAP)
        with then("the guidance panel shows ++story map++ selected"):
            expect(selected(shown(self.page))).to(equal([STORY_MAP]))
            saved = json.loads((self.page.repository / CHECKOUT_FLOW).read_text(encoding="utf-8"))
            expect(saved["practices"]["stories"]["fidelities"]["story_map"]["selected"]).to(equal(True))
        with but_("nothing is sent to the chat"):
            # every message to a chat goes through ChatMailbox.put
            expect(self.sent.called).to(be_false)

    with scenario("Select a second fidelity for one command on both"):
        with given("checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has the [fidelity](../../../../space/session/practices/.context/practices-model.md#fidelitysessionoutput) ++story map++ selected"):
            self.page = open_panel()
            select(self.page, STORY_MAP)
        with when("the Person selects the fidelity ++bounded context++ too in the guidance panel"):
            select(self.page, BOUNDED_CONTEXT)
        with then("the guidance panel shows ++story map++ and ++bounded context++ selected"):
            expect(sorted(selected(shown(self.page)))).to(equal(sorted([STORY_MAP, BOUNDED_CONTEXT])))
        with and_("the generate command reads */actions-generate stories-story-map ddd-bounded-context session=.sessions/checkout-flow/session.json*, with the formats chosen"):
            expect(shown(self.page)["commands"]["generate"]).to(start_with("/actions-generate stories-story-map ddd-bounded-context session=.sessions/checkout-flow/session.json format="))

    with scenario("Take a fidelity out of the selection"):
        with given("checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has the [fidelities](../../../../space/session/practices/.context/practices-model.md#fidelitysessionoutput) ++story map++ and ++bounded context++ selected"):
            self.page = open_panel()
            select(self.page, STORY_MAP)
            select(self.page, BOUNDED_CONTEXT)
        with when("the Person takes ++bounded context++ out of the selection in the guidance panel"):
            select(self.page, BOUNDED_CONTEXT, is_selected=False)
        with then("the guidance panel shows only ++story map++ selected"):
            expect(selected(shown(self.page))).to(equal([STORY_MAP]))
        with and_("the generate command names *stories-story-map* alone"):
            expect(shown(self.page)["commands"]["generate"]).to(start_with("/actions-generate stories-story-map session="))

    with scenario("Selecting a fidelity of a stage not chosen chooses its stage"):
        with given("checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has only the stage Discovery chosen"):
            self.page = open_panel()
        with when("the Person selects the [fidelity](../../../../space/session/practices/.context/practices-model.md#fidelitysessionoutput) ++scenarios++ in the guidance panel"):
            select(self.page, SCENARIOS)
        with then("the guidance panel shows the stages Discovery and Specification chosen"):
            expect(chosen_stages(shown(self.page))).to(equal(["Discovery", "Specification"]))
        with and_("++scenarios++ selected"):
            expect(selected(shown(self.page))).to(equal([SCENARIOS]))
