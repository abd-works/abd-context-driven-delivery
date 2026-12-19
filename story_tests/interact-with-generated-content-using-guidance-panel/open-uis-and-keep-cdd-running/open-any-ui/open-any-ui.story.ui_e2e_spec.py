"""Open Any UI in a real browser, on the master app served for real (files_app_browser.FilesStack), set against the
look of 2026-12-19 (.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/open-any-ui/).

No scenario of this story could be walked on the live page, so each is pending here with the walk's reason first, but one:
the look found Open a whiteboard's board in Claude not walkable only because no whiteboard of the live checkout keeps a
board's address and keeping one means publishing a board. The spec's own project keeps one without publishing anything,
so that outline's two examples run here, with the checks its Thens name.

Scenarios: open_any_ui_story.test.md beside this file."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect
from mamba import _context, after, before, context, description, it
from files_app_browser import (
    BOARD_LINK,
    DESIGN_REVIEW,
    NBSP,
    SHOWN_MILLISECONDS,
    WHITEBOARD,
    FilesStack,
    folders_opened_to,
    open_files,
    tab_opened_by,
)

# How long a pressed file takes to open in the Content Viewer at most, on the spec's own servers.
OPENS_WITHIN_MILLISECONDS = 3000


def whiteboard_listed(page):
    """The File Explorer's entry for the seed's whiteboard, once the diagram chip is pressed and the folders above it are
    open, as a person reaches it."""
    diagram = page.locator('.format-toggle[title^="diagram:"]')
    diagram.wait_for(timeout=SHOWN_MILLISECONDS)
    if diagram.get_attribute("aria-pressed") != "true":
        diagram.click()
    page.locator('.format-toggle[title^="diagram:"][aria-pressed="true"]').wait_for(timeout=SHOWN_MILLISECONDS)
    folders_opened_to(page, WHITEBOARD)
    entry = page.locator(f'button.file-entry.is-whiteboard[title^="{WHITEBOARD}"]')
    entry.wait_for(timeout=SHOWN_MILLISECONDS)
    return entry


with description("Story: Open Any UI") as self:
    with context("Scenario Outline: Open a whiteboard's board in Claude, Example: this checkout"):
        with before.all:
            # Given the design-review session of the project holds the whiteboard, and the file keeps its board's address
            self.stack = FilesStack()
            self.page = self.stack.open(DESIGN_REVIEW)
            # The board's address is in Claude; the tab a press opens is answered here, so the example needs no network.
            self.page.context.route(f"{BOARD_LINK}**", lambda route: route.fulfill(status=200, content_type="text/html", body="<html></html>"))
            # And the diagram chip is selected; When the file bar lists the Stories story map's files
            self.entry = whiteboard_listed(self.page)

        with after.all:
            self.page.close()
            self.stack.close()

        with it("Then the File Explorer lists the file story-map.whiteboard, as it lists any other file"):
            expect(self.entry.inner_text().replace(NBSP, " ").strip()).to(equal("story-map whiteboard"))

        with it("When the Person presses story-map.whiteboard, then its board opens at the board's address"):
            # A page no chat opened opens the board in a browser tab of its own, where a chat's artifact panel would show it.
            expect(tab_opened_by(self.page, self.entry)).to(equal(BOARD_LINK))

        with it("But the text of the whiteboard does not open"):
            # The Content Viewer would open the file a moment after the press, so the page is given that moment first.
            self.page.wait_for_timeout(OPENS_WITHIN_MILLISECONDS)
            expect(open_files(self.page)).not_to(contain(WHITEBOARD))

    with context("Scenario Outline: Open a whiteboard's board in Claude, Example: another project"):
        with before.all:
            # Given the master app was started for the CDD checkout and the page opened on another project, whose
            # design-review session holds the whiteboard and keeps its board's address
            self.stack = FilesStack.on_another_project()
            self.page = self.stack.open(DESIGN_REVIEW)
            self.entry = whiteboard_listed(self.page)

        with after.all:
            self.page.close()
            self.stack.close()

        with it("Then the File Explorer lists the file story-map.whiteboard, as it lists any other file"):
            expect(self.entry.inner_text().replace(NBSP, " ").strip()).to(equal("story-map whiteboard"))

        with it("And its board is at the address that project keeps, not one the CDD checkout keeps"):
            expect(self.page.locator(f'a.board-link[title^="{WHITEBOARD}"]').first.get_attribute("href")).to(equal(BOARD_LINK))

    # Pending, not walked (look of 2026-12-19): the diagram format is offered only with Discovery on, and the live panel
    # showed "diagram changes not written" beside it, so turning diagram on would write drawings into the shared checkout.
    # Proof today: panel/apps/guidance_panel/shared/files/file-bar.spec.ts.
    with _context("Scenario: A whiteboard not on a board yet"):
        with it("Then the File Explorer lists story-map.md and story-map.drawio, but not story-map.whiteboard"):
            pass

    # Pending, not walked (look of 2026-12-19): no whiteboard of the live checkout keeps a board's address. Proof today:
    # panel/apps/guidance_panel/shared/files/files-page.spec.ts.
    with _context("Scenario: Open the board from every session file"):
        with it("Then the File Explorer lists story-map.whiteboard among every file under the session's root, and pressing it opens the board"):
            pass

    # Pending, not walked (look of 2026-12-19): the CDD Kanban is not a pane of the guidance page yet (its switch is drawn
    # disabled), and the graph-fixes ticket names no stories.
    with _context("Scenario: The story-map row's editor widget opens the Story UI editor on the ticket's stories"):
        with it("Then the Story UI editor opens on .context/story-map.md, showing only the ticket's two stories"):
            pass

    # Pending, not walked (look of 2026-12-19): the Story UI draws Ticket scope only when the session's ticket names
    # stories (toolbar.tsx), and graph-fixes names none.
    with _context("Scenario: The person turns the ticket's scope off to see the whole map"):
        with it("Then the Story UI editor shows every story of the map"):
            pass

    # Pending, not walked (look of 2026-12-19): the CDD Kanban is not a pane of this page. Proof today:
    # open_any_ui_story.test.py, which runs.
    with _context("Scenario Outline: Only the Stories story-map row carries the editor widget"):
        with it("Then only the Stories story map row shows the editor widget for the Story UI editor"):
            pass

    # Pending, not walked (look of 2026-12-19): the CDD Kanban is not a pane of this page. Proof today:
    # open_any_ui_story.test.py, which runs.
    with _context("Scenario: A backlog item without a session has no editor widget"):
        with it("Then search-orders shows no practice rows and no editor widget"):
            pass

    # Pending, not walked (look of 2026-12-19): the graph widget is on the board's ticket, and the board is not a pane of
    # this page; opening another session's graph from the panel was walked in Show KG App As Pane. Proof today:
    # open_any_ui_story.test.py, which runs.
    with _context("Scenario: The ticket's graph widget shows the ticket's areas of the graph"):
        with it("Then the Graph app's Stories tree shows Move Work Forward From Chat Bar and no node of Report Billing"):
            pass

    with _context("Scenario: Another ticket's graph widget shows that ticket's areas of the graph"):
        with it("Then the Graph app's Stories tree shows Report Billing and no node of Move Work Forward From Chat Bar"):
            pass

    # Pending, not walked (look of 2026-12-19): the story explorer is drawn by Python on the UX design canvas, not a pane
    # of this page (its switch is drawn disabled).
    with _context("Scenario: The explorer plays the active ticket's stories on their design canvas screens"):
        with it("Then the story explorer opens below the story map on Activate Ticket, its frame on the CDD Kanban screen"):
            pass

    with _context("Scenario: Another ticket's explorer plays that ticket's stories"):
        with it("Then the story explorer closes and billing-report's story map shows in its place"):
            pass
