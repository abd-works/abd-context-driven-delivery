"""A Python story test whose scenarios carry a '#' note on the lines above them, the scenarios moved one by one before the
story's last: each note stays above its own scenario. Card 10009186a00f, changes 1539-1544: six scenarios of Send A
Dev-Lane Chat's Calls To The Dev Lane moved before the seventh left two notes under the story's opening line, though the
order of the scenarios did not change (commit bd8c0a6b6)."""

from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, SCENARIOS_FILE, STORY, BoardsProject  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

TEST = "story_tests/show-boards/open-boards/open_boards_story.test.py"
SCENARIOS = (
    "# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n"
    "#### Scenario: Open a board\n\n*When* the Person presses the board\n*Then* the board opens\n\n"
    "#### Scenario: Open a list\n\n*When* the Person presses the list\n*Then* the list opens\n\n"
    "#### Scenario: Open a map\n\n*When* the Person presses the map\n*Then* the map opens\n"
)
STORY_TEST = '''from story_test import scenario, story, then, when

with story("Open Any Board"):
    with scenario("Open a board"):
        with when("the Person presses the board"):
            self.boards = Boards("board")
        with then("the board opens"):
            expect(self.boards.opened).to(equal("board"))
    # Seen 2026-11-17: a list opened as a board.
    with scenario("Open a list"):
        with when("the Person presses the list"):
            self.boards = Boards("list")
        with then("the list opens"):
            expect(self.boards.opened).to(equal("list"))
    with scenario("Open a map"):
        with when("the Person presses the map"):
            self.boards = Boards("map")
        with then("the map opens"):
            expect(self.boards.opened).to(equal("map"))
'''


def _moved_before_the_last(*names: str) -> str:
    """The story test once each scenario of names is moved, in turn, before the story's last."""
    project = BoardsProject({MAP_FILE: FILES[MAP_FILE], SCENARIOS_FILE: SCENARIOS, TEST: STORY_TEST})
    for name in names:
        project.call_from_chat("scenario.move_before", file=SCENARIOS_FILE, read_path=f"{STORY}/{name}", other={"file": SCENARIOS_FILE, "read_path": f"{STORY}/open-a-map"})
    return project.text_of(TEST)


with description("a Python story test whose scenario carries a note on the lines above it") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        OPEN_PROJECTS.close_all()
        self.made.remove()

    with context("that has the scenarios above the story's last moved before it one by one, their order left as it was"):
        with before.all:
            self.text = _moved_before_the_last("open-a-board", "open-a-list")

        with it("should keep the note on the line above its own scenario"):
            expect(self.text).to(equal(STORY_TEST))
