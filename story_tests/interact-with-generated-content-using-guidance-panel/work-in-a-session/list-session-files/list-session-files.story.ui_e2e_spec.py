"""List Session Files in a real browser, on the Files app served for real (files_app_browser.FilesStack); opened on another
project (files_app_browser.FilesStack.on_another_project): its server started for this CDD checkout, the draw.io viewer
already running from a folder of its own, and the page on a throwaway project; and opened on a plain folder, no git
repository (files_app_browser.FilesStack.in_a_plain_folder).

Scenarios: list_session_files_story.test.md beside this file."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it

from files_app_browser import (
    CODE_FIDELITIES,
    DESIGN_REVIEW,
    DIAGRAM,
    PLAIN_MAP,
    PLAIN_SKETCH,
    PLAIN_WORK,
    SHOWN_MILLISECONDS,
    STORY_MAP_FIDELITIES,
    WHITEBOARD,
    FilesStack,
    folders_opened_to,
    listed,
    settled,
)
from space.kanban.graph_view_examples import BOARD_CODE, CHECKOUT_FLOW

# Interaction: the name board.py is given on disk after the page listed it.
RENAMED_BOARD = str(Path(BOARD_CODE).with_name("basket.py").as_posix())


with description("Story: List Session Files") as self:
    with context("with checkout-flow's files, which change on disk while the page lists them"):
        with before.all:
            self.stack = FilesStack()

        with after.all:
            self.stack.close()

        with context("Scenario: List the files again on each press"):
            with before.all:
                self.page = self.stack.open(CHECKOUT_FLOW.name, CODE_FIDELITIES)
                listed(self.page, BOARD_CODE)
                (self.stack.project / BOARD_CODE).rename(self.stack.project / RENAMED_BOARD)
                listed(self.page, RENAMED_BOARD)

            with after.all:
                self.page.close()
                (self.stack.project / RENAMED_BOARD).rename(self.stack.project / BOARD_CODE)

            with it("Then the file bar lists the file under its new name"):
                expect(self.page.locator(f'button.file-entry[title="{RENAMED_BOARD}"]').count()).to(equal(1))

            with it("And lists its old name no longer as a file to open"):
                expect(self.page.locator(f'button.file-entry[title^="{BOARD_CODE}"]:not(.is-missing)').count()).to(equal(0))

    with context("opened on another project"):
        with before.all:
            self.stack = FilesStack.on_another_project()

        with after.all:
            self.stack.close()

        with context("Scenario: List all session files, then this session's, Example: another project"):
            with before.all:
                self.page = self.stack.open(DESIGN_REVIEW, STORY_MAP_FIDELITIES)
                listed(self.page, DIAGRAM)

            with after.all:
                self.page.close()

            with it("Then the file bar lists that project's story-map.drawio and story-map.whiteboard as the story map files on disk, not a file of the CDD checkout"):
                # The page lists the files again as the session's guidance selection arrives, drawing no entry meanwhile.
                shown = settled(lambda: self.page.locator("button.file-entry:not(.is-missing)").evaluate_all("entries => entries.map(entry => entry.title)"), bool)
                expect(shown).to(equal([DIAGRAM, f"{WHITEBOARD}: opens its board in Claude"]))

            with it("And marks the story map files it does not hold, such as thin-slice.whiteboard, as not generated yet"):
                missing = self.page.locator('button.file-entry.is-missing[title="design/.context/thin-slice.whiteboard: not generated yet"]')
                expect(settled(missing.count, bool)).to(equal(1))

    with context("opened on a plain folder, no git repository"):
        with before.all:
            self.stack = FilesStack.in_a_plain_folder()

        with after.all:
            self.stack.close()

        with context("Scenario: List this session's own files in a folder with no git, Example: a plain folder"):
            with before.all:
                self.page = self.stack.open(PLAIN_WORK, STORY_MAP_FIDELITIES)
                self.page.get_by_role("button", name="This session", exact=True).click()
                folders_opened_to(self.page, PLAIN_SKETCH)
                self.page.locator(f'button.file-entry[title="{PLAIN_SKETCH}"]').wait_for(timeout=SHOWN_MILLISECONDS)

            with after.all:
                self.page.close()

            with it("Then the file bar lists .context/plain-work-sketch.md and .context/story-map.md"):
                expect(sorted(self.page.locator("button.file-entry").evaluate_all("entries => entries.map(entry => entry.title)"))).to(equal([PLAIN_SKETCH, PLAIN_MAP]))
