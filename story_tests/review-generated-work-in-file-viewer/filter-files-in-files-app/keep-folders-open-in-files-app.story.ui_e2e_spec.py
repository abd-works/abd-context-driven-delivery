"""Keep Folders Open In Files App in a real browser, on the Files app served for real (files_app_browser.FilesStack).

Scenarios: filter_files_in_files_app_story.test.md, Story: Keep Folders Open In Files App. Found live on pml-web's main
session (2026-12-02): every folder of All files opened as the page opened, 515 of them, and opening one showed its whole
subtree open."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from expects import equal, expect
from mamba import after, before, context, description, it

from files_app_browser import SHOWN_MILLISECONDS, FilesStack

FIDELITIES = "stories-story-map,stories-scenarios,stories-acceptance-tests,ux-mockup,clean-engineering-code"
# checkout-flow's All files tree, as the seeded project lays it out: .sessions and design are top folders; the
# session folders under .sessions, design/.context and design/ux/design-canvas sit one level in; version-1/project
# sits two levels in.
SESSIONS = ".sessions"
DESIGN = "design"
CHECKOUT_SESSION = ".sessions/checkout-flow"
DESIGN_CONTEXT = "design/.context"
DESIGN_CANVAS = "design/ux/design-canvas"
CANVAS_VERSION = "design/ux/design-canvas/version-1/project"


def folder(page, path: str):
    return page.locator(f'ul.file-tree li[role=treeitem]:has(> button.file-folder[title="{path}"])')


def is_open(page, path: str) -> bool:
    return folder(page, path).get_attribute("aria-expanded") == "true"


def is_shown(page, path: str) -> bool:
    return folder(page, path).count() > 0


def press_folder(page, path: str) -> None:
    folder(page, path).locator("> button.file-folder").click()


def list_scope(page, scope: str) -> None:
    page.get_by_role("button", name=scope, exact=True).click()
    page.locator("ul.file-tree li[role=treeitem]").first.wait_for(timeout=SHOWN_MILLISECONDS)


with description("Story: Keep Folders Open In Files App") as self:
    with before.all:
        self.stack = FilesStack()

    with after.all:
        self.stack.close()

    with context("Scenario: Open only the top folders as the tree shows"):
        with before.all:
            self.page = self.stack.open("checkout-flow", FIDELITIES)
            list_scope(self.page, "All files")
            folder(self.page, CHECKOUT_SESSION).wait_for(timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then each top folder is open"):
            expect([is_open(self.page, path) for path in (SESSIONS, DESIGN)]).to(equal([True, True]))

        with it("And each folder inside a top folder is closed"):
            expect([is_open(self.page, path) for path in (CHECKOUT_SESSION, DESIGN_CONTEXT, DESIGN_CANVAS)]).to(equal([False, False, False]))

    with context("Scenario: Open a folder one level"):
        with before.all:
            self.page = self.stack.open("checkout-flow", FIDELITIES)
            list_scope(self.page, "All files")
            folder(self.page, DESIGN_CANVAS).wait_for(timeout=SHOWN_MILLISECONDS)
            press_folder(self.page, DESIGN_CANVAS)

        with after.all:
            self.page.close()

        with it("Then the folder opened is open"):
            expect(is_open(self.page, DESIGN_CANVAS)).to(equal(True))

        with it("And the folder inside it shows, closed"):
            expect([is_shown(self.page, CANVAS_VERSION), is_open(self.page, CANVAS_VERSION)]).to(equal([True, False]))

    with context("Scenario: Keep each folder open or closed when the filter changes"):
        with before.all:
            self.page = self.stack.open("checkout-flow", FIDELITIES)
            list_scope(self.page, "All files")
            folder(self.page, DESIGN_CANVAS).wait_for(timeout=SHOWN_MILLISECONDS)
            press_folder(self.page, DESIGN_CANVAS)
            press_folder(self.page, SESSIONS)
            list_scope(self.page, "This session")
            list_scope(self.page, "All files")
            folder(self.page, SESSIONS).wait_for(timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then the top folder the person closed is still closed"):
            expect(is_open(self.page, SESSIONS)).to(equal(False))

        with it("And the folder the person opened is still open"):
            expect(is_open(self.page, DESIGN_CANVAS)).to(equal(True))

        with it("And the folders the person never opened are still closed"):
            expect([is_open(self.page, path) for path in (DESIGN_CONTEXT, CANVAS_VERSION)]).to(equal([False, False]))
