"""List Every File In Session Folders in a real browser, on the Files app served for real (files_app_browser.FilesStack).

Scenarios: list_files_in_file_explorer_story.test.md, in list-files-in-file-explorer. The person's definition
(2026-12-05): All files is every file under the session's roots, with no other filter; practice, fidelity and format
filters apply from Session files onwards, never to All files."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from files_app_browser import (
    CANVAS,
    REVIEW_MAP,
    REVIEW_NOTE,
    SHOWN_MILLISECONDS,
    STORY_MAP_FIDELITIES,
    STORY_REVIEW,
    UNDECLARED_NOTE,
    FilesStack,
    all_files,
    folders_opened_to,
    listed_titles,
)
from space.kanban.graph_view_examples import STEP_STORY

# Seed: checkout-flow works with Stories and Clean Engineering on, and UX, DDD and BDD off (graph_view_examples).
FIDELITIES = "stories-story-map,stories-scenarios,stories-acceptance-tests,ux-mockup,clean-engineering-code"
# Seed: README.md, a file at the project's top that no fidelity declares.
UNDECLARED = "README.md"


def is_listed(page, path: str) -> bool:
    return page.locator(f'.file-entry[title^="{path}"]').count() > 0


with description("Story: List Every File In Session Folders") as self:
    with context("with story-review's files to act on, and no practice selected"):
        with before.all:
            self.stack = FilesStack.with_files_to_act_on()

        with after.all:
            self.stack.close()

        with context("Scenario: List every file in the session's folders"):
            with before.all:
                # Given review/notes.txt is a file no fidelity declares, and no practice is selected
                self.stack.no_practice_selected()
                self.page = self.stack.open(STORY_REVIEW, STORY_MAP_FIDELITIES)
                # When the Person lists all files, pressing All files, the first of the scope buttons
                self.first_scope = self.page.get_by_role("group", name="Files listed").get_by_role("button").first.get_attribute("aria-label")
                all_files(self.page)
                for path in (UNDECLARED_NOTE, REVIEW_NOTE, REVIEW_MAP):
                    folders_opened_to(self.page, path)
                    self.page.locator(f'button.file-entry[title="{path}"]').wait_for(timeout=SHOWN_MILLISECONDS)
                self.everything = listed_titles(self.page)

            with after.all:
                self.page.close()

            with it("Then All files is the first of the scope buttons"):
                expect(self.first_scope).to(equal("All files"))

            with it("Then the file bar lists every file under review, notes.txt among them"):
                expect(self.everything).to(contain(UNDECLARED_NOTE, REVIEW_MAP, REVIEW_NOTE))

            with it("And each file is listed once"):
                expect(len(self.everything)).to(equal(len(set(self.everything))))

    with context("with checkout-flow's files, Stories and Clean Engineering on, UX off"):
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
