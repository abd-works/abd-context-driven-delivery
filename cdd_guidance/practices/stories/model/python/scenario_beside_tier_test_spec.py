"""A scenario added to a story whose folder holds a tier test the CDD tool overlay reads, such as a browser test run by
Playwright in Python (``*.story.ui_e2e_spec.py``), and no Python story test: no Python story test writes the story, so
Python has nothing to write and passes the change. Python refused it, "python cannot write one Story's own lines yet",
since the overlay puts a node for the tier test under the story and every Python file under the story was taken for a
story test that writes none of its scenarios; the change waited in the log (card f082be60da69, issue #304)."""

from pathlib import Path

from expects import be_empty, contain, equal, expect
from mamba import before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: E402,F401 - registers the patterns, cdd_tool among them
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, STORY, BoardsProject  # noqa: E402

FOLDER = "story_tests/show-boards/open-boards/open-any-board"
SCENARIOS = f"{FOLDER}/open_any_board_story.test.md"
E2E_TEST = f"{FOLDER}/open-any-board.story.ui_e2e_spec.py"
E2E_TEXT = 'from mamba import context, description, it\n\nwith description("Story: Open Any Board"):\n    with context("Scenario: Open a board"):\n        with it("opens"):\n            pass\n'


with description("a scenario added to a story whose folder holds a tier test and no Python story test") as self:
    with context("with the CDD tool overlay reading the tier test under the story"):
        with before.all:
            self.project = BoardsProject({
                MAP_FILE: FILES[MAP_FILE],
                SCENARIOS: "# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n#### Scenario: Open a board\n\n*When* the Person presses the board\n",
                E2E_TEST: E2E_TEXT,
            }, shown_first=SCENARIOS)
            self.project.call_from_chat("graph.set_overlays", overlays=["cdd_tool"])
            self.project.call_from_chat("story.new_scenario", file=SCENARIOS, read_path=STORY, name="Close a board")

        with it("should write the scenario in the scenarios file"):
            expect(self.project.text_of(SCENARIOS)).to(contain("#### Scenario: Close a board"))

        with it("should leave no Python failure"):
            expect(self.project.python_failure).to(be_empty)

        with it("should leave the tier test as it was"):
            expect(self.project.text_of(E2E_TEST)).to(equal(E2E_TEXT))
