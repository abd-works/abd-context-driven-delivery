"""An outline whose Python story test writes it as one scenario, its rows on a comment under the scenario's name: making
it, giving a step another keyword and changing a cell of a row are each written there (card d8a4494eed73, step 4)."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, SCENARIO, SCENARIOS_FILE, BoardsProject  # noqa: E402

TEST = "story_tests/show-boards/open-boards/open_boards_story.test.py"
WRITTEN_ONCE = '''from story_test import given, scenario, story, then, when

with story("Open Any Board"):
    with scenario("Open a board"):
        with given("the session holds a board"):
            boards = Boards()
        with when("the Person presses the board"):
            boards.press()
        with then("the board opens"):
            expect(boards.is_open).to(equal(True))
'''


def rows_of(project: BoardsProject) -> list[str]:
    """The lines the story test keeps the scenario's rows on, in their order."""
    return [line.strip() for line in project.text_of(TEST).splitlines() if line.strip().startswith("# ")]


with description("a scenario that a Python story test writes once, made an outline") as self:
    with before.all:
        self.project = BoardsProject({MAP_FILE: FILES[MAP_FILE], SCENARIOS_FILE: FILES[SCENARIOS_FILE], TEST: WRITTEN_ONCE})
        self.project.call_from_chat("scenario.make_outline", file=SCENARIOS_FILE, read_path=SCENARIO)
        self.before_any_row = self.project.text_of(TEST)
        for kind in ("whiteboard", "drawing"):
            self.project.call_from_chat("scenario.new_example", file=SCENARIOS_FILE, read_path=SCENARIO, cells={"kind": kind})

    with it("should leave the story test as it was until it has a row"):
        expect(self.before_any_row).to(equal(WRITTEN_ONCE))

    with it("should keep each row under the scenario's name"):
        expect(rows_of(self.project)).to(equal(["# examples: example-1, example-2", '# outline-examples: {"example-1": {"kind": "whiteboard"}, "example-2": {"kind": "drawing"}}']))

    with context("with a cell of a row changed, and a step given another keyword"):
        with before.all:
            self.project.call_from_chat("example.edit_field", file=SCENARIOS_FILE, read_path=f"{SCENARIO}/example-2", field="kind", text="table")
            self.project.call_from_chat("step.edit_keyword", file=SCENARIOS_FILE, read_path=f"{SCENARIO}/step-2", keyword="Given")

        with it("should keep the row with its new cell"):
            expect(rows_of(self.project)[1]).to(equal('# outline-examples: {"example-1": {"kind": "whiteboard"}, "example-2": {"kind": "table"}}'))

        with it("should open the step with its new keyword, its code as it was"):
            expect(self.project.text_of(TEST)).to(contain('        with given("the Person presses the board"):\n            boards.press()\n'))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))
