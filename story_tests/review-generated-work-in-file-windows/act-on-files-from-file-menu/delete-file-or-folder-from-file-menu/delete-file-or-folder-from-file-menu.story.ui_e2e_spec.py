"""Delete File Or Folder From File Menu in a real browser, on the Files app served for real (files_app_browser.FilesStack):
the twin of ``space/guidance_panel/app/shared/files/file-menu.spec.ts``, which stubs the Files server. Here the file menu's Delete
reaches the real cdd server, which deletes the file from the session's real folder.

Scenarios: act_on_files_from_file_menu_story.test.md, in act-on-files-from-file-menu."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import be_false, contain, equal, expect
from mamba import after, before, context, description, it
from files_app_browser import (
    REVIEW_NOTE,
    SHOWN_MILLISECONDS,
    STORY_MAP_FIDELITIES,
    STORY_REVIEW,
    FilesStack,
    all_files,
    folders_opened_to,
    listed_titles,
    menu_choice,
)


with description("Story: Delete File Or Folder From File Menu") as self:
    with before.all:
        self.stack = FilesStack.with_files_to_act_on()

    with after.all:
        self.stack.close()

    with context("Scenario: Delete a file after confirming"):
        with before.all:
            # Given the Files app lists review/.context/notes.md, under the session's roots: a file no fidelity declares,
            # which All files lists while no practice is selected
            self.stack.no_practice_selected()
            self.page = self.stack.open(STORY_REVIEW, STORY_MAP_FIDELITIES)
            all_files(self.page)
            folders_opened_to(self.page, REVIEW_NOTE)
            self.entry = self.page.locator(f'button.file-entry[title="{REVIEW_NOTE}"]')
            self.entry.wait_for(timeout=SHOWN_MILLISECONDS)
            # When the Person right-clicks notes.md and chooses Delete
            self.entry.click(button="right")
            menu_choice(self.page, "Delete…").click()
            self.asked = self.page.get_by_role("alertdialog", name="Confirm delete").locator("p").inner_text()
            # When the Person confirms
            self.page.get_by_role("alertdialog", name="Confirm delete").get_by_role("button", name="Delete", exact=True).click()
            self.entry.wait_for(state="detached", timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then the page asks Delete review/.context/notes.md? This cannot be undone."):
            expect(self.asked).to(equal(f"Delete {REVIEW_NOTE}? This cannot be undone."))

        with it("Then the session deletes review/.context/notes.md"):
            expect((self.stack.project / REVIEW_NOTE).exists()).to(be_false)

        with it("And the file list is read again, without it"):
            expect(listed_titles(self.page)).not_to(contain(REVIEW_NOTE))
