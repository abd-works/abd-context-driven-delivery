"""Keep Folders Open In Files App in a real browser, on the Files app served for real (files_app_browser.FilesStack).

Scenarios: list_files_in_file_explorer_story.test.md, in list-files-in-file-explorer. Found live on pml-web's main
session (2026-12-02): every folder of All files opened as the page opened, 515 of them, and opening one showed its whole
subtree open."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it

from files_app_browser import DESIGN_REVIEW, SHOWN_MILLISECONDS, FilesStack

# Seed: space/kanban/ticket.py is written on checkout-flow's branch and never committed (files_app_browser._seed_project
# commits only README.md and board.py), so it is changed since the last commit, what orange means (6a9db69bc), and
# space/kanban, a top folder of its Session files, holds a changed file.
CHANGED_FOLDER = "space/kanban"
# design-review's All files tree, as the seeded project lays it out for its selection, every practice on: design is its
# top folder; design/.context and design/ux/design-canvas sit one level in, the design canvas listed in design-canvas
# itself, not in version-1/project.
DESIGN = "design"
DESIGN_CONTEXT = "design/.context"
DESIGN_CANVAS = "design/ux/design-canvas"


def folder(page, path: str):
    return page.locator(f'ul.file-tree li[role=treeitem]:has(> button.file-folder[title="{path}"])')


def is_open(page, path: str) -> bool:
    return folder(page, path).get_attribute("aria-expanded") == "true"


def is_shown(page, path: str) -> bool:
    return folder(page, path).count() > 0


def press_folder(page, path: str) -> None:
    folder(page, path).locator("> button.file-folder").click()


def list_scope(page, scope: str) -> None:
    """The file bar listing scope, once the scope button shows pressed. The choice is the session's, so a page opened
    after another chose it shows it already, and a press on the choice shown would go back to Session files."""
    choice = page.get_by_role("button", name=scope, exact=True)
    if choice.get_attribute("aria-pressed") != "true":
        choice.click()
    page.get_by_role("button", name=scope, exact=True, pressed=True).wait_for(timeout=SHOWN_MILLISECONDS)


ORANGE = "rgb(229, 83, 26)"


def shown_colour(page, selector: str) -> str:
    return page.locator(selector).first.evaluate("element => getComputedStyle(element).color")


with description("Story: Keep Folders Open In Files App") as self:
    with before.all:
        self.stack = FilesStack()

    with after.all:
        self.stack.close()

    with context("Scenario: Open on Session files, changed work in orange"):
        with before.all:
            self.page = self.stack.open("checkout-flow")
            folder(self.page, CHANGED_FOLDER).wait_for(timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then Session files are shown, those of the chosen practices, stages, fidelities and formats"):
            expect(self.page.get_by_role("button", name="Session files", exact=True).get_attribute("aria-pressed")).to(equal("true"))

        with it("And a top folder holding a changed file shows in orange"):
            expect(shown_colour(self.page, f'ul.file-tree button.file-folder.is-changed[title="{CHANGED_FOLDER}"]')).to(equal(ORANGE))

    with context("Scenario: Show only the top folders, each closed, as the tree shows"):
        with before.all:
            self.page = self.stack.open(DESIGN_REVIEW)
            list_scope(self.page, "All files")
            folder(self.page, DESIGN).wait_for(timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then the top folder is closed"):
            expect(is_open(self.page, DESIGN)).to(equal(False))

        with it("And no folder inside it shows"):
            expect([is_shown(self.page, path) for path in (DESIGN_CONTEXT, DESIGN_CANVAS)]).to(equal([False, False]))

    with context("Scenario: Open a folder one level"):
        with before.all:
            self.page = self.stack.open(DESIGN_REVIEW)
            list_scope(self.page, "All files")
            folder(self.page, DESIGN).wait_for(timeout=SHOWN_MILLISECONDS)
            press_folder(self.page, DESIGN)
            folder(self.page, DESIGN_CANVAS).wait_for(timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then the folder opened is open"):
            expect(is_open(self.page, DESIGN)).to(equal(True))

        with it("And the folder inside it shows, closed"):
            expect([is_shown(self.page, DESIGN_CANVAS), is_open(self.page, DESIGN_CANVAS)]).to(equal([True, False]))

    with context("Scenario: Keep each folder open or closed when the filter changes"):
        with before.all:
            self.page = self.stack.open(DESIGN_REVIEW)
            list_scope(self.page, "All files")
            folder(self.page, DESIGN).wait_for(timeout=SHOWN_MILLISECONDS)
            press_folder(self.page, DESIGN)
            folder(self.page, DESIGN_CONTEXT).wait_for(timeout=SHOWN_MILLISECONDS)
            press_folder(self.page, DESIGN_CONTEXT)
            press_folder(self.page, DESIGN_CONTEXT)
            list_scope(self.page, "Session files")
            list_scope(self.page, "All files")
            folder(self.page, DESIGN_CONTEXT).wait_for(timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then the folder the person opened and closed again is still closed"):
            expect(is_open(self.page, DESIGN_CONTEXT)).to(equal(False))

        with it("And the folder the person opened is still open"):
            expect(is_open(self.page, DESIGN)).to(equal(True))

        with it("And the folder the person never opened is still closed"):
            expect(is_open(self.page, DESIGN_CANVAS)).to(equal(False))
