"""Open Diagram In Files App in a real browser, on the Files app served for real and opened on another project
(files_app_browser.FilesStack.on_another_project): its server started for this CDD checkout, the draw.io viewer already
running from a folder of its own, and the page on a throwaway project.

Scenarios: open_files_in_files_app_story.test.md, in open-files-in-files-app."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it

from files_app_browser import (
    DESIGN_REVIEW,
    DIAGRAM,
    DIAGRAM_CELL,
    DIAGRAM_PAGE,
    DRAWIO_LOADS_MILLISECONDS,
    STORY_MAP_FIDELITIES,
    FilesStack,
    drawio_editor,
    listed,
)


with description("Story: Open Diagram In Files App") as self:
    with before.all:
        self.stack = FilesStack.on_another_project()

    with after.all:
        self.stack.close()

    with context("Scenario: Open a diagram beside the file list, Example: another project"):
        with before.all:
            self.page = self.stack.open(DESIGN_REVIEW, STORY_MAP_FIDELITIES)
            listed(self.page, DIAGRAM).click()
            self.editor = drawio_editor(self.page)
            self.editor.locator(".gePageTab.geActivePage").wait_for(timeout=DRAWIO_LOADS_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then the draw.io editor shows the cell Place Order, from the project the Files app is opened on"):
            expect(self.editor.get_by_text(DIAGRAM_CELL, exact=True).count()).to(equal(1))

        with it("And its page is named Checkout Story Map, not a blank Page-1"):
            expect(self.editor.locator(".gePageTab.geActivePage").inner_text().strip()).to(equal(DIAGRAM_PAGE))
