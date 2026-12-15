"""A Scenario Outline whose Examples heading stands at the outline's own level (``#### Examples`` under ``#### Scenario
Outline``), as 63 outlines of this repository write it. The knowledge graph held the outline as ending before its table, so
a row added wrote a second table above it, and the outline removed or moved left its table behind (card d8a4494eed73)."""

from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

FILE = "story_tests/show-boards/open-boards/open-any-board/open_any_board_story.test.md"
STORY = "show-boards/open-boards/open-any-board"
HEAD = "# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n"
OUTLINE = (
    "#### Scenario Outline: Open a board by its kind\n\n*When* the Person opens a {kind}  \n*Then* the board shows {shown}\n\n"
    "#### Examples\n\n| kind | shown |\n|---|---|\n| whiteboard | its cards |\n| drawing | its cells |\n"
)
CLOSE = "#### Scenario: Close a board\n\n*When* the Person closes the board  \n*Then* the list of boards shows\n"
ADDED = {"kind": "table", "shown": "its lines"}


def opened(scenarios: str = f"{OUTLINE}\n{CLOSE}") -> BoardsProject:
    return BoardsProject({MAP_FILE: "# (E) Show Boards\n## (E) Open Boards\n### (S) Person --> Open Any Board\n", FILE: f"{HEAD}{scenarios}"})


with description("a Scenario Outline whose Examples heading stands at its own level") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("with an example added"):
        with before.all:
            self.project = opened()
            self.project.call_from_chat("scenario.new_example", file=FILE, read_path=f"{STORY}/open-a-board-by-its-kind", cells=ADDED)

        with it("should write it last in the table the outline has"):
            expect(self.project.text_of(FILE)).to(equal(f"{HEAD}{OUTLINE}| table | its lines |\n\n{CLOSE}"))

    with context("that is removed"):
        with before.all:
            self.project = opened()
            self.project.call_from_chat("scenario.remove", file=FILE, read_path=f"{STORY}/open-a-board-by-its-kind")

        with it("should take its table out with it"):
            expect(self.project.text_of(FILE)).to(equal(f"{HEAD}{CLOSE}"))

    with context("that is moved before another scenario"):
        with before.all:
            self.project = opened(f"{CLOSE}\n{OUTLINE}")
            self.project.call_from_chat("scenario.move_before", file=FILE, read_path=f"{STORY}/open-a-board-by-its-kind", other={"file": FILE, "read_path": f"{STORY}/close-a-board"})

        with it("should take its table with it"):
            expect(self.project.text_of(FILE)).to(equal(f"{HEAD}{OUTLINE}\n{CLOSE}"))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
