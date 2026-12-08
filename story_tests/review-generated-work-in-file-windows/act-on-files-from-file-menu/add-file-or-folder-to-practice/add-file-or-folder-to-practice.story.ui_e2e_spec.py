"""Add File Or Folder To Practice in a real browser, on the Files app served for real (files_app_browser.FilesStack): the
twin of ``harness/files_app/app/files/file-menu.spec.ts``, which stubs the Files server. Here the file menu's Add to
practice reaches the real cdd server, which adds the folder as a root of the practice in the session's real session.json.

Scenarios: act_on_files_from_file_menu_story.test.md, in act-on-files-from-file-menu."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it
from files_app_browser import (
    REVIEW_SCENARIOS,
    SHOWN_MILLISECONDS,
    STORY_MAP_FIDELITIES,
    STORY_REVIEW,
    FilesStack,
    all_files,
    folders_opened_to,
    menu_choice,
)
from space.session import Sessions


with description("Story: Add File Or Folder To Practice") as self:
    with before.all:
        self.stack = FilesStack.with_files_to_act_on()

    with after.all:
        self.stack.close()

    with context("Scenario: Add a folder to a practice"):
        with before.all:
            # Given the Files app shows the session's files in their folders, review/checkout among them: its scenarios
            # file is of no fidelity yet, so All files lists it while no practice is selected; the file menu still offers
            # Stories, a practice of the session switched off
            self.stack.no_practice_selected()
            self.page = self.stack.open(STORY_REVIEW, STORY_MAP_FIDELITIES)
            all_files(self.page)
            self.page.get_by_role("button", name="Folders", exact=True).click()
            folders_opened_to(self.page, f"{REVIEW_SCENARIOS}/")
            folder = self.page.locator(f'button.file-folder[title="{REVIEW_SCENARIOS}"]')
            folder.wait_for(timeout=SHOWN_MILLISECONDS)
            # When the Person right-clicks review/checkout and points at Add to practice
            folder.click(button="right")
            menu_choice(self.page, "Add to practice ▸").hover()
            # When the Person chooses Stories
            self.page.get_by_role("menu", name="Add to practice").get_by_role("menuitem", name="Stories", exact=True).click()
            toast = self.page.locator(".toast", has_text=f"{REVIEW_SCENARIOS} added to")
            toast.wait_for(timeout=SHOWN_MILLISECONDS)
            self.toast = toast.inner_text()

        with after.all:
            self.page.close()

        with it("Then review/checkout is a root of each Stories fidelity, kept in session.json"):
            expect(Sessions(self.stack.project).named(STORY_REVIEW).practice("stories").added_roots).to(equal([REVIEW_SCENARIOS]))

        with it("And the page says review/checkout added to Stories"):
            expect(self.toast).to(equal(f"{REVIEW_SCENARIOS} added to Stories"))

        with it("And the file bar shows checkout as a folder at the top of the tree"):
            top = self.page.locator("ul.file-tree > li > button.file-folder").evaluate_all("folders => folders.map(folder => folder.title)")
            expect(top[0]).to(equal(REVIEW_SCENARIOS))
