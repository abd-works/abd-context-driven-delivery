"""Keep Chosen Formats Across Actions in a real browser, on the master app served for real
(filter_page_browser.FilterPageStack): the scenarios walked by hand on 2026-12-19
(.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/keep-chosen-formats-across-actions/verdicts.md),
step for step with the walk's checks.

Each example opens the guidance page on checkout-flow with Discovery and Implementation chosen and the File Explorer the
parent the other panes follow, so the diagram, markdown and code chips can be chosen together. The band's action switch
is the chat bar's, in the desktop app, not on the page: the chat bar runs, for the action it shows, the command the
guidance selection holds for it, so the action is switched by reading that command from the selection the session
answered the last press with, as the walk did.

Scenarios: the story's section of filter_all_uis_by_format_story.test.md, one folder up."""

import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it
from filter_page_browser import CHECKOUT_FLOW, FilterPageStack, choose_format, choose_stages, format_said, lead_with_files, settled

PICKED = ["diagram", "markdown", "code"]
ACTIONS = ["render", "sketch", "iterate", "document"]


# The session's guidance selection, as the page reads it.
SELECTION = """async (url) => (await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' })).json()"""


def selection_now(stack: FilterPageStack, page) -> dict:
    """checkout-flow's guidance selection as it stands after the presses, with the command the chat bar runs for each
    action: a press answers only the formats it changed (Formats.enable), so the selection is read again."""
    session_file = (stack.project / ".sessions" / CHECKOUT_FLOW / "session.json").as_posix()
    return page.evaluate(SELECTION, f"/api/session/{urllib.parse.quote(session_file, safe='')}/guidance-selection")


def picked_three(stack: FilterPageStack):
    """Given the diagram, markdown and code formats picked, as the walk picked them: Discovery and Implementation
    chosen, the File Explorer the parent, and each chip pressed until it is chosen."""
    page = stack.open()
    lead_with_files(page)
    choose_stages(page, "Discovery", "Implementation")
    for label in PICKED:
        choose_format(page, label, True)
    return page


def chosen(page) -> list[str]:
    return sorted(label for label in PICKED if format_said(page, label) not in ("", "Off"))


def written(selection: dict, action: str) -> list[str]:
    """The format groups the command the chat bar runs for action names, by the chips' labels."""
    named = selection["commands"][action].split(" format=")[1].split(",") if " format=" in selection["commands"][action] else []
    formats = selection["formats"]
    return sorted(name for name in formats["names"] if set(named) & {used for format in formats["every"] if format["name"] == name for used in format["used"]})


with description("Story: Keep Chosen Formats Across Actions") as self:
    with context("Scenario Outline: The picked formats stay picked when the action changes"):
        with before.all:
            self.stack = FilterPageStack()
            # Given checkout-flow is the active ticket
            # And the diagram, markdown and code formats are picked for its fidelity
            self.page = picked_three(self.stack)
            self.given = chosen(self.page)
            # When the Person switches the band's action from generate to each action: the command the chat bar runs
            self.selection = selection_now(self.stack, self.page)

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()

        with it("Then the diagram, markdown and code formats stay picked"):
            expect((self.given, chosen(self.page))).to(equal((sorted(PICKED), sorted(PICKED))))

        with it("And each of render, sketch, iterate and document writes those formats"):
            expect({action: written(self.selection, action) for action in ACTIONS}).to(equal({action: sorted(PICKED) for action in ACTIONS}))

    with context("Scenario: Turning a format off applies to every later action"):
        with before.all:
            self.stack = FilterPageStack()
            # Given the diagram, markdown and code formats are picked
            self.page = picked_three(self.stack)
            # When the Person turns the code format off: a chip goes Off, On, Master in turn, so it may take two presses
            choose_format(self.page, "code", False)
            self.shown = settled(lambda: format_said(self.page, "code"), lambda said: said == "Off")
            self.selection = selection_now(self.stack, self.page)

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()

        with it("Then generate, render, sketch, iterate and document all write diagram and markdown only"):
            actions = ["generate", *ACTIONS]
            expect((self.shown, {action: written(self.selection, action) for action in actions})).to(equal(("Off", {action: ["diagram", "markdown"] for action in actions})))
