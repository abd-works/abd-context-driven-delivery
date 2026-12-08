"""Toggle Rules And Violations in a real browser: a practice turned off leaving out the rendered page's callouts into its
files, on the Files app served for real (files_app_browser.FilesStack). Each read of a file sends the file view's filters
and the session answers the callouts they show (session.file paths and node_filter); here the page, its server and the
cdd server do it for real.

Scenarios: toggle_rules_and_violations_story.test.md beside this file."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it

from files_app_browser import SHOWN_MILLISECONDS, FilesStack, listed_in_every_format, rendered_marks, settled
from space.kanban.graph_view_examples import CHECKOUT_FLOW, SCENARIOS

# Interaction: the fidelities the page lists: the story map, the scenarios and the code.
STORIES_AND_CODE_FIDELITIES = "stories-story-map,stories-scenarios,stories-acceptance-tests,clean-engineering-code"
# Interaction: the words of Delete Ticket's link to ticket.py, which name its callout on the rendered page.
TICKET_LINK = "ticket"


def practice_toggle(page, short_name: str):
    return page.locator(".practice-toggle", has_text=short_name).first


with description("Story: Toggle Rules And Violations") as self:
    with before.all:
        self.stack = FilesStack()
        self.stack.with_story_files_written()

    with after.all:
        self.stack.close()

    with context("Scenario: A practice turned off leaves out the callouts into its files"):
        with before.all:
            self.page = self.stack.open(CHECKOUT_FLOW.name, STORIES_AND_CODE_FIDELITIES)
            listed_in_every_format(self.page, SCENARIOS).click()
            self.turned_on = settled(lambda: rendered_marks(self.page), lambda marks: TICKET_LINK in marks, SHOWN_MILLISECONDS / 1000)
            practice_toggle(self.page, "CE").click()
            self.turned_off = settled(lambda: rendered_marks(self.page), lambda marks: TICKET_LINK not in marks)
            practice_toggle(self.page, "CE").click()
            self.turned_on_again = settled(lambda: rendered_marks(self.page), lambda marks: TICKET_LINK in marks)

        with after.all:
            self.page.close()

        with it("Given the scenarios file carries its callout into ticket.py, a file of Clean Engineering"):
            expect(TICKET_LINK in self.turned_on).to(equal(True))

        with it("Then with Clean Engineering turned off the Given's line carries no callout into ticket.py"):
            expect(TICKET_LINK in self.turned_off).to(equal(False))

        with it("Then with Clean Engineering on again the Given's line carries its callout into ticket.py"):
            expect(TICKET_LINK in self.turned_on_again).to(equal(True))
