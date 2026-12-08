"""Open Any UI in a real browser, on the Files app served for real (files_app_browser.FilesStack).

Scenarios: open_any_ui_story.test.md beside this file.

Moved on 2026-12-07 from review-generated-work-in-file-viewer/open-files-in-files-app/open-files-in-files-app.story.ui_e2e_spec.py, whose notes follow.

Open Files In Files App in a real browser, on the Files app served for real (files_app_browser.FilesStack).

Scenarios: open_files_in_files_app_story.test.md; and, for files that changed on disk since the page listed them and a
project folder that is not there, review_files_in_files_app_story.test.md (List Files The Link Names, List This Session
Or All Session Files, View File In Source View)."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it
from files_app_browser import (
    BOARD_LINK,
    DESIGN_REVIEW,
    NBSP,
    SHOWN_MILLISECONDS,
    WHITEBOARD,
    FilesStack,
    folders_opened_to,
    tab_opened_by,
)


FIDELITIES = "ux-mockup,stories-story-map"


with description("Story: Open Whiteboard In Files App") as self:
    with before.all:
        self.stack = FilesStack()

    with after.all:
        self.stack.close()

    with context("Scenario: Open a whiteboard's board in Claude"):
        with before.all:
            self.page = self.stack.open(DESIGN_REVIEW, FIDELITIES)
            # The board's address is in Claude; the tab a press opens is answered here, so the example needs no network.
            self.page.context.route(f"{BOARD_LINK}**", lambda route: route.fulfill(status=200, content_type="text/html", body="<html></html>"))
            diagram = self.page.locator('.format-toggle[title^="diagram:"]')
            diagram.wait_for(timeout=SHOWN_MILLISECONDS)
            if diagram.get_attribute("aria-pressed") != "true":
                diagram.click()
            self.page.locator('.format-toggle[title^="diagram:"][aria-pressed="true"]').wait_for(timeout=SHOWN_MILLISECONDS)
            folders_opened_to(self.page, WHITEBOARD)
            self.entry = self.page.locator(f'button.file-entry.is-whiteboard[title^="{WHITEBOARD}"]')
            self.entry.wait_for(timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then the whiteboard is listed as story-map, marked as a whiteboard"):
            expect(self.entry.inner_text().replace(NBSP, " ").strip()).to(equal("story-map whiteboard"))

        with it("And pressing it opens its board at its board's address, in a browser tab when no chat opened the page"):
            expect(tab_opened_by(self.page, self.entry)).to(equal(BOARD_LINK))

        with it("And the board in Claude is a press away, at its board's address"):
            link = self.page.locator(f'a.board-link[title^="{WHITEBOARD}"]').first
            expect(link.get_attribute("href")).to(equal(BOARD_LINK))


with description("Story: Open Whiteboard In Files App, opened on another project") as self:
    with before.all:
        self.stack = FilesStack.on_another_project()

    with after.all:
        self.stack.close()

    with context("Scenario: Open a whiteboard's board in Claude, Example: another project"):
        with before.all:
            self.page = self.stack.open(DESIGN_REVIEW, FIDELITIES)
            diagram = self.page.locator('.format-toggle[title^="diagram:"]')
            diagram.wait_for(timeout=SHOWN_MILLISECONDS)
            if diagram.get_attribute("aria-pressed") != "true":
                diagram.click()
            self.page.locator('.format-toggle[title^="diagram:"][aria-pressed="true"]').wait_for(timeout=SHOWN_MILLISECONDS)
            folders_opened_to(self.page, WHITEBOARD)
            self.entry = self.page.locator(f'button.file-entry.is-whiteboard[title^="{WHITEBOARD}"]')
            self.entry.wait_for(timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then the whiteboard is listed as story-map, marked as a whiteboard"):
            expect(self.entry.inner_text().replace(NBSP, " ").strip()).to(equal("story-map whiteboard"))

        with it("And its board is at the address that project keeps, not one the CDD checkout keeps"):
            expect(self.page.locator(f'a.board-link[title^="{WHITEBOARD}"]').first.get_attribute("href")).to(equal(BOARD_LINK))
