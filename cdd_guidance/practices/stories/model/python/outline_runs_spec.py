"""A Scenario Outline whose Python story test writes each row of its Examples table as a scenario of its own, called by
the outline's name and the row's cells. ``example.remove`` took the row off the scenarios file and left its scenario in
the story test (card d8a4494eed73)."""

from pathlib import Path

from expects import contain, equal, expect, start_with
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.graph.change_log import NodeChange, RemovalPlaces  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

SCENARIOS = "story_tests/show-boards/open-boards/open-any-board/open_any_board_story.test.md"
TEST = "story_tests/show-boards/open-boards/open-any-board/open_any_board_story.test.py"
OUTLINE = "show-boards/open-boards/open-any-board/open-a-board-by-its-kind"
HEAD = "from story_test import given, scenario, story, then, when\n\nwith story(\"Open Any Board\"):\n"


def run(kind: str, shown: str) -> str:
    return (
        f'    with scenario("Open a board by its kind | {kind} | {shown}"):\n        with when("the Person opens a {kind}"):\n            self.shown = open_board("{kind}")\n'
        f'        with then("the board shows {shown}"):\n            expect(self.shown).to(equal("{shown}"))\n'
    )


WHITEBOARD, DRAWING, TABLE = run("whiteboard", "its cards"), run("drawing", "its cells"), run("table", "its lines")
FILES = {
    MAP_FILE: "# (E) Show Boards\n## (E) Open Boards\n### (S) Person --> Open Any Board\n",
    SCENARIOS: (
        "# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n#### Scenario Outline: Open a board by its kind\n\n"
        "*When* the Person opens a {kind}\n*Then* the board shows {shown}\n\n"
        "#### Examples\n\n| kind | shown |\n|---|---|\n| *whiteboard* | `its cards` |\n| *drawing* | its cells |\n"
    ),
    TEST: f"{HEAD}{WHITEBOARD}\n{DRAWING}",
}
REMOVED = NodeChange(
    "cdd_guidance.practices.stories.model.story_map.Example", f"{OUTLINE}/example-1", SCENARIOS, "remove", {}, position=1, node_name="example-1", practice="stories",
    written_at=RemovalPlaces(code={"python": [TEST]}), named_before={"run": "Open a board by its kind | whiteboard | its cards"},
)


def edit(project: BoardsProject, tool: str, example: str, **arguments) -> None:
    project.call_from_chat(tool, file=SCENARIOS, read_path=f"{OUTLINE}/{example}", **arguments)


with description("an outline whose Python story test writes each row as a scenario of its own") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("with a row removed"):
        with before.all:
            self.project = BoardsProject(FILES)
            edit(self.project, "example.remove", "example-1")

        with it("should take the row's scenario out of the story test, every other line as it was"):
            expect(self.project.text_of(TEST)).to(equal(f"{HEAD}\n{DRAWING}"))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

        with context("and a cell of the row left then changed"):
            with before.all:
                edit(self.project, "example.edit_field", "example-1", field="shown", text="its shapes")

            with it("should call that row's scenario by the cell's new words"):
                expect(self.project.text_of(TEST)).to(contain('with scenario("Open a board by its kind | drawing | its shapes"):'))

            with it("should fail in Python for nothing"):
                expect(self.project.python_failure).to(equal(""))

    with context("with a row added"):
        with before.all:
            self.project = BoardsProject(FILES)
            self.project.call_from_chat("scenario.new_example", file=SCENARIOS, read_path=OUTLINE, cells={"kind": "table", "shown": "its lines"})

        with it("should write the row's scenario after the last, each step saying the row's cells and failing until written"):
            added = self.project.text_of(TEST).partition(DRAWING)[2]
            expect(added).to(contain('with scenario("Open a board by its kind | table | its lines"):', 'with when("the Person opens a table"):', 'with then("the board shows its lines"):', "raise NotImplementedError"))

        with it("should leave every line already there"):
            expect(self.project.text_of(TEST)).to(start_with(f"{HEAD}{WHITEBOARD}\n{DRAWING}"))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with context("with a row's removal waiting in Python until graph.synch"):
        with before.all:
            left = FILES[SCENARIOS].replace("| *whiteboard* | `its cards` |\n", "")
            self.project = BoardsProject({**FILES, SCENARIOS: left}, (REMOVED,), python_passed=0)
            self.waiting = self.project.synch()

        with it("should take the row's scenario out of the story test"):
            expect(self.project.text_of(TEST)).to(equal(f"{HEAD}\n{DRAWING}"))

        with it("should leave nothing waiting"):
            expect(self.waiting).to(equal([]))

    with context("with a row removed whose scenario the story test calls otherwise"):
        with before.all:
            self.project = BoardsProject({**FILES, TEST: f"{HEAD}{run('white board', 'its cards')}\n{DRAWING}"})
            edit(self.project, "example.remove", "example-1")

        with it("should leave the story test as it was"):
            expect(self.project.text_of(TEST)).to(equal(f"{HEAD}{run('white board', 'its cards')}\n{DRAWING}"))

        with it("should say which scenario Python did not find"):
            expect(self.project.python_failure).to(contain("Open a board by its kind | whiteboard | its cards"))

    with context("with its story's missing scenarios written"):
        with before.all:
            self.project = BoardsProject(FILES)
            self.project.call_from_chat("story.write_missing_scenarios", file=SCENARIOS, read_path=OUTLINE.rpartition("/")[0])

        with it("should write no scenario for the outline its rows' scenarios run"):
            expect(self.project.text_of(TEST)).to(equal(FILES[TEST]))

    with context("with its story's missing scenarios written, one row's among them"):
        with before.all:
            self.project = BoardsProject({**FILES, TEST: f"{HEAD}{WHITEBOARD}"})
            self.project.call_from_chat("story.write_missing_scenarios", file=SCENARIOS, read_path=OUTLINE.rpartition("/")[0])

        with it("should write that row's scenario and no other"):
            expect([line.strip() for line in self.project.text_of(TEST).splitlines() if "with scenario(" in line]).to(equal(['with scenario("Open a board by its kind | whiteboard | its cards"):', 'with scenario("Open a board by its kind | drawing | its cells"):']))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
