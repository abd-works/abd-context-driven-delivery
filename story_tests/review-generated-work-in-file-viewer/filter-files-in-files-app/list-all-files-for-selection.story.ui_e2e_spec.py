"""List Every File In Session Folders, for the selection, in a real browser, on the Files app served for real
(files_app_browser.FilesStack).

Scenarios: list_files_in_file_explorer_story.test.md, Story: List Every File In Session Folders, Scenario: List the
files of a practice turned off. The person's definition (2026-12-05): All files is every file under the session's roots,
with no other filter; practice, fidelity and format filters apply from Session files onwards, never to All files."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it

from files_app_browser import CANVAS, SHOWN_MILLISECONDS, FilesStack, folders_opened_to
from space.kanban.graph_view_examples import STEP_STORY

# Seed: checkout-flow works with Stories and Clean Engineering on, and UX, DDD and BDD off (graph_view_examples).
FIDELITIES = "stories-story-map,stories-scenarios,stories-acceptance-tests,ux-mockup,clean-engineering-code"
# Seed: README.md, a file at the project's top that no fidelity declares.
UNDECLARED = "README.md"


def is_listed(page, path: str) -> bool:
    return page.locator(f'.file-entry[title^="{path}"]').count() > 0


with description("Story: List Every File In Session Folders") as self:
    with before.all:
        self.stack = FilesStack()

    with after.all:
        self.stack.close()

    with context("Scenario: List the files of a practice turned off"):
        with before.all:
            self.page = self.stack.open("checkout-flow", FIDELITIES)
            expect(self.page.get_by_role("button", name="All files", exact=True).get_attribute("aria-pressed")).to(equal("true"))
            folders_opened_to(self.page, STEP_STORY)
            self.page.locator(f'.file-entry[title^="{STEP_STORY}"]').wait_for(timeout=SHOWN_MILLISECONDS)
            folders_opened_to(self.page, CANVAS)

        with after.all:
            self.page.close()

        with it("Then All files lists the story test, a file of Stories, a practice selected"):
            expect(is_listed(self.page, STEP_STORY)).to(equal(True))

        with it("And it lists the design canvas, a file of UX, a practice turned off"):
            expect(is_listed(self.page, CANVAS)).to(equal(True))

        with it("And it lists README.md, a file no fidelity declares, while a practice is selected"):
            expect(is_listed(self.page, UNDECLARED)).to(equal(True))
