from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect, raise_error

from guidance_page_project import CHECKOUT_FLOW, GuidancePageProject, formats_chosen, write_checkout_flow
from harness.guidance.formats import UnknownFormatError
from space.session.session_record import SessionRecord
from story_test import and_, but_, given, scenario, story, then, when

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import CHOSEN, EPIC, FILES, JAVASCRIPT, MAP, ONE_BOOK, PYTHON, SCENARIOS, STORY, Shop
from harness.agent_tools.tool_call import ToolCall
from harness.graph.change_log import FidelityFormat
from space.session.spec_support.guidance_presses import choose, press

# Epic: Filter All UIs By Format


def open_panel() -> GuidancePageProject:
    page = GuidancePageProject()
    write_checkout_flow(page.repository)
    return page


def format_states(guidance: dict) -> dict[str, str]:
    """Each format chip of a guidance selection as the panel shows it: Off, On or Master."""
    formats = guidance["formats"]
    return {name: "Master" if name in formats["leading"] else "On" if name in formats["enabled"] else "Off" for name in formats["names"]}


SCENARIOS_PYTHON = FidelityFormat("stories", "scenarios", "python")


class EditedShop(Shop):
    """The Bookshop with its story tests chosen in Python alone and its scenarios in markdown alone, a scenario renamed
    and a story added since: what a format chosen later is or is not owed (GitHub #287)."""

    @property
    def session(self):
        return ToolCall({}, self.project).session

    def synched(self) -> tuple[list, list]:
        """What a synch leaves waiting, and the files it wrote."""
        before = {file: self.text(file) for file in self.files}
        waiting = self.call("graph.synch")["waiting"]
        return waiting, [file for file in self.files if self.text(file) != before.get(file)]


def edited_shop() -> EditedShop:
    shop = EditedShop({file: text for file, text in FILES.items() if file != JAVASCRIPT}, chosen=tuple(each for each in CHOSEN if each[1] not in ("typescript", "javascript")))
    shop.call("scenario.rename", file=SCENARIOS, read_path=ONE_BOOK, name="Add a single Book")
    shop.call("epic.new_story", file=MAP, read_path=f"{EPIC}/fill-cart", name="Wrap Book")
    return shop


# Story: Toggle Formats
# Actor: Person
with story("Toggle Formats"):
    with scenario("Keep two format presses made at the same moment"):
        with given("checkout-flow's session works on Stories in Discovery, with the markdown chip chosen and the diagram chip not"):
            self.page = open_panel()
            self.before = self.page.guidance()
            expect(formats_chosen(self.before)).to(equal(["markdown"]))
        with when("the Person presses the markdown chip on the guidance panel while another chat presses the diagram chip on the same session"):
            # the other chat's press, served by another process, is written to session.json once this press has read the
            # selection and is about to hold the file for its write: this press works out its chips from the file it
            # holds, not from what it read before
            update = SessionRecord.update

            def after_the_other_chat(record, change, said):
                SessionRecord.update = update
                record_file = self.page.repository / CHECKOUT_FLOW
                written = json.loads(record_file.read_text(encoding="utf-8"))
                written["guidance"] = {**written["guidance"], "version": written["guidance"]["version"] + 1, "chips": {"diagram": True, "markdown": True}}
                record_file.write_text(json.dumps(written), encoding="utf-8")
                update(record, change, said)

            SessionRecord.update = after_the_other_chat
            try:
                self.page.press("format", "markdown")
            finally:
                SessionRecord.update = update
        with then("checkout-flow's format chips show diagram chosen and markdown not"):
            expect(formats_chosen(self.page.guidance())).to(equal(["diagram"]))
        with and_("the guidance selection's version is raised once for each press"):
            expect(self.page.guidance()["version"]).to(equal(self.before["version"] + 2))

    with scenario("Refuse a format press no chip stands for"):
        with given("checkout-flow's session works on Stories in Discovery, whose chips are diagram and markdown"):
            self.page = open_panel()
            self.before = self.page.guidance()
        with when("Claude Code presses the format drawio on checkout-flow's guidance selection"):
            self.pressing = lambda: self.page.press("format", "drawio")
        with then("the press is refused, naming drawio and the chips diagram and markdown"):
            expect(self.pressing).to(raise_error(UnknownFormatError, contain("drawio", "diagram, markdown")))
        with but_("checkout-flow's guidance selection and its version are not changed"):
            expect(self.page.guidance()).to(equal(self.before))

    with scenario("Turn off a format chip that holds a fidelity's only format"):
        with given("checkout-flow's session works on Stories in Discovery, with markdown the only format chosen for the story map"):
            self.page = open_panel()
        with when("the Person presses the markdown chip off on the chat bar"):
            self.page.press("format", "markdown")
        with then("the markdown chip shows not chosen, the story map keeps markdown chosen, and the generate command the play button runs names no markdown"):
            guidance = self.page.guidance()
            saved = json.loads((self.page.repository / CHECKOUT_FLOW).read_text(encoding="utf-8"))
            expect((formats_chosen(guidance), saved["practices"]["stories"]["fidelities"]["story_map"]["formats"], "markdown" in guidance["commands"]["generate"])).to(equal(([], ["markdown"], False)))
        with and_("pressing the markdown chip again shows it chosen, and the generate command names markdown again"):
            pressed_again = self.page.press("format", "markdown")
            expect((formats_chosen(pressed_again), "format=markdown" in pressed_again["commands"]["generate"])).to(equal((["markdown"], True)))
    with scenario("Make one chosen format the master"):
        with given("checkout-flow's session works on Stories in Discovery, with the diagram and markdown chips chosen and the diagram the master, Discovery's own"):
            self.page = open_panel()
            expect(format_states(self.page.press("format", "diagram"))).to(equal({"diagram": "Master", "markdown": "On"}))
        with when("the Person presses the markdown chip on the guidance panel"):
            # a press on a format that is on makes it the master; the page sends it as part master
            self.page.press("master", "markdown")
        with then("the markdown chip shows Master and the diagram chip shows On"):
            expect(format_states(self.page.guidance())).to(equal({"diagram": "On", "markdown": "Master"}))
    with scenario("Set off the master that a chosen stage does not offer"):
        with given("checkout-flow's session works on Stories in Discovery and Implementation, with the markdown and code chips chosen and code made the master, which Discovery's story map does not offer"):
            # card 7dc6d5102729: the story map offers no code, so code leads Implementation alone
            self.page = open_panel()
            self.page.press("stage", "implementation")
            self.page.press("master", "code")
        with and_("the code chip shows Master"):
            expect(format_states(self.page.guidance())["code"]).to(equal("Master"))
        with when("the Person presses the code chip on the guidance panel"):
            # the page sends part format for a chip that shows Master, and part master for any other that is on
            self.page.press("format" if format_states(self.page.guidance())["code"] == "Master" else "master", "code")
        with then("the code chip shows Off"):
            expect(format_states(self.page.guidance())["code"]).to(equal("Off"))
    with scenario("Start a format chosen by its chip where the change log stands"):
        with given("checkout-flow's scenarios are chosen in markdown alone and its story tests in Python, and a scenario was renamed since"):
            self.shop = edited_shop()
            choose(self.shop.session, ["specification"], None, ["markdown"])
        with when("the Person presses the code chip on the guidance panel"):
            press(self.shop.session, "format", "code")
        with then("the scenarios' Python starts where the change log stands, owed none of the edits made before"):
            expect(self.shop.graph.changes.behind(SCENARIOS_PYTHON)).to(equal(0))
        with and_("the next synch writes no story test"):
            expect(self.shop.synched()).to(equal(([], [])))
    with scenario("Pass the edits another fidelity wrote in the same story test"):
        with given("checkout-flow's scenarios' Python stands behind a scenario removed and added again, which the story tests' Python wrote in the same story test"):
            self.shop = edited_shop()
            self.shop.call("scenario.remove", file=SCENARIOS, read_path=f"{STORY}/add-a-single-book")
            self.shop.call("story.new_scenario", file=SCENARIOS, read_path=STORY, name="Add a single Book")
            # Chosen as the guidance panel chose it before #287: no place in the change log.
            self.shop.session.record.update(lambda fields: setattr(fields.practice("stories").fidelity("scenarios"), "formats", ["markdown", "python"]), "python chosen for the scenarios by an older CDD")
        with when("graph.synch writes what each chosen format waits for"):
            self.synched = self.shop.synched()
        with then("the scenarios' Python passes the removal and the addition, telling no failure"):
            expect((self.synched, self.shop.graph.changes.waiting_for(SCENARIOS_PYTHON), self.shop.graph.changes.failure_of("python"))).to(equal((([], []), [], "")))
        with and_("the story test keeps the scenario"):
            expect("Add a single Book" in self.shop.text(PYTHON)).to(equal(True))
