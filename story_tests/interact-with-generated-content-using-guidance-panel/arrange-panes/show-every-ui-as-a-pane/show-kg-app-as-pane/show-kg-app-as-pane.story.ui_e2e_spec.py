"""Show KG App As Pane in a real browser, on the master app served for real (guidance_page_browser.GuidancePageStack):
the scenario whose every step the app has.

Scenarios: show_every_ui_as_a_pane_story.test.md in the folder above."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect
from guidance_page_browser import GuidancePageStack, epics_shown
from guidance_page_project import EPICS, GRAPH_FIXES, MAIN
from mamba import after, before, context, description, it

with description("Story: Show KG App As Pane") as self:
    with before.all:
        self.stack = GuidancePageStack()

    with after.all:
        if getattr(self, "stack", None) is not None:
            self.stack.close()

    with context("Scenario: Load the graph of the session the panel switches to"):
        with before.all:
            # Given the Knowledge Graph app pane is on, showing the graph of graph-fixes
            self.page = self.stack.open()
            self.before_switch = epics_shown(self.page, EPICS[GRAPH_FIXES])
            # When the Person switches to the repo's main session in the guidance panel
            self.page.get_by_label("Session", exact=True).select_option(MAIN)

        with it("should show the graph of graph-fixes until the switch"):
            expect((EPICS[GRAPH_FIXES] in self.before_switch, EPICS[MAIN] in self.before_switch)).to(equal((True, False)))

        with it("should show the graph of the main session, and none of graph-fixes'"):
            shown = epics_shown(self.page, EPICS[MAIN])
            expect(shown).to(contain(EPICS[MAIN]))
            expect(shown).not_to(contain(EPICS[GRAPH_FIXES]))
