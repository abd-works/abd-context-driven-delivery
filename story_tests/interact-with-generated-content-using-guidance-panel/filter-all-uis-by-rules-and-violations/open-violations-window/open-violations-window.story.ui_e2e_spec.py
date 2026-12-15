"""Open Violations Window in a real browser, on the Files app served for real (files_app_browser.FilesStack).

Scenarios: open_violations_window_story.test.md beside this file.

Moved on 2026-12-07 from review-generated-work-in-file-viewer/act-on-files-from-file-menu/act-on-files-from-file-menu.story.ui_e2e_spec.py, whose notes follow.

Act On Files From File Menu, and the All files scope of Filter Files In Files App, in a real browser, on the Files
app served for real (files_app_browser.FilesStack): the twin of ``space/guidance_panel/app/shared/files/file-menu.spec.ts``, which
stubs the Files server. Here each choice of the file menu reaches the real cdd server, which deletes, validates and adds
roots on the session's real folder and session.json.

Scenarios: act_on_files_from_file_menu_story.test.md, and List Every File In Session Folders in
filter_files_in_files_app_story.test.md."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it
from files_app_browser import (
    GRAPH_READ_MILLISECONDS,
    REVIEW_MAP,
    SHOWN_MILLISECONDS,
    STORY_REVIEW,
    FilesStack,
    folders_opened_to,
)
from space.session import Sessions


STORY_MAP_FIDELITIES = "stories-story-map"


def markdown_chosen(stack: FilesStack) -> None:
    """The markdown format chosen beside story-review's code, as its chip on the chat bar chooses it, so the selection
    shows the story map, written in markdown."""
    Sessions(stack.project).named(STORY_REVIEW).toggle_guidance("format", "markdown")


def all_files(page) -> None:
    """Every file in the session's folders, whatever stages, practices and formats are selected."""
    page.get_by_role("button", name="All files", exact=True).click()
    page.locator(".file-list, .file-tree").first.wait_for(timeout=SHOWN_MILLISECONDS)


def menu_choice(page, choice: str):
    """The file menu's choice named choice, on the menu a right-click opened."""
    return page.get_by_role("menu").first.get_by_role("menuitem", name=choice, exact=True)


with description("Story: Validate File Or Folder From File Menu") as self:
    with before.all:
        self.stack = FilesStack.with_files_to_act_on()

    with after.all:
        self.stack.close()

    with context("Scenario: Validate a file a fidelity declares"):
        with before.all:
            # Given the session shows Stories' story map, which declares review/.context/story-map.md, in markdown
            markdown_chosen(self.stack)
            self.page = self.stack.open(STORY_REVIEW, STORY_MAP_FIDELITIES)
            all_files(self.page)
            folders_opened_to(self.page, REVIEW_MAP)
            entry = self.page.locator(f'button.file-entry[title="{REVIEW_MAP}"]')
            entry.wait_for(timeout=SHOWN_MILLISECONDS)
            # When the Person right-clicks story-map.md and chooses Validate
            entry.click(button="right")
            menu_choice(self.page, "Validate").click()
            toast = self.page.locator(".toast", has_text=f"Validated {REVIEW_MAP}")
            toast.wait_for(timeout=GRAPH_READ_MILLISECONDS)
            self.toast = toast.inner_text()

        with after.all:
            self.page.close()

        with it("Then the page says which fidelities checked it"):
            expect(self.toast).to(equal(f"Validated {REVIEW_MAP} with stories-story-map"))
