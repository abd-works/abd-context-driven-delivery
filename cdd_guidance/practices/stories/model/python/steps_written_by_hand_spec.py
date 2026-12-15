"""Steps of a scenario added and taken off while its Python story test waited, and the test written by hand meanwhile:
graph.synch wrote none of the changes made after the first removal, since the story test declared no step there, and the
person saw each as a failure (card d8a4494eed73, changes 3273 to 3276)."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.graph.change_log import NodeChange, RemovalPlaces  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, SCENARIOS_FILE, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

TEST = "story_tests/show-boards/open-boards/open_boards_story.test.py"
STORY = "show-boards/open-boards/open-any-board"
SCENARIO = f"{STORY}/close-a-board"
MAP = "# (E) Show Boards\n## (E) Open Boards\n### (S) Person --> Open Any Board\n"
SCENARIOS = (
    "# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n#### Scenario: Close a board\n\n*Given* the board *Plan* is open\n\n"
    "*When* the **Person** closes the board\n\n*Then* `plan.md` is closed\n  *And* the list names *Plan*\n  *And* the list is first\n"
)
BY_HAND = '''from story_test import and_, given, scenario, story, then, when

with story("Open Any Board"):
    with scenario("Close a board"):
        with given("the board Plan is open"):
            self.boards = Boards(open="Plan")
        with when("the Person closes the board"):
            self.boards.close()
        with then("plan.md is closed"):
            expect(self.boards.open).to(equal(None))
        with and_("the list names Plan"):
            expect(self.boards.names).to(contain("Plan"))
        with and_("the list is first"):
            expect(self.boards.first).to(equal("list"))
'''


def step_change(position: int, read_path: str, operation: str, name: str, **arguments) -> NodeChange:
    kept = {"written_at": RemovalPlaces(code={"python": [TEST]})} if operation == "remove" else {}
    return NodeChange("cdd_guidance.practices.stories.model.story_map.Step", f"{SCENARIO}/{read_path}", SCENARIOS_FILE, operation, arguments, position=position, node_name=name, practice="stories", **kept)


WAITING = (
    step_change(1, "step-5", "remove", "the list is first"),
    step_change(2, "step-4", "remove", "the list names *Plan*"),
    step_change(3, "step-3", "new_continuation", "`plan.md` is closed", keyword="And", text="the list names *Plan*"),
    step_change(4, "step-3", "new_continuation", "`plan.md` is closed", keyword="And", text="the list is first"),
)


with description("a Python story test a person wrote while changes of its steps waited for it") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("which holds every step as the changes leave them"):
        with before.all:
            self.project = BoardsProject({MAP_FILE: MAP, SCENARIOS_FILE: SCENARIOS, TEST: BY_HAND}, WAITING, python_passed=0)
            self.waiting = self.project.synch()

        with it("should keep every step and its code, and gain no empty step"):
            expect(self.project.text_of(TEST)).to(equal(BY_HAND))

        with it("should leave nothing waiting"):
            expect(self.waiting).to(equal([]))

    with context("which lacks the last step the changes add"):
        with before.all:
            self.lacking = BY_HAND.partition('        with and_("the list is first"):')[0]
            self.project = BoardsProject({MAP_FILE: MAP, SCENARIOS_FILE: SCENARIOS, TEST: self.lacking}, WAITING, python_passed=0)
            self.waiting = self.project.synch()

        with it("should gain that step alone, failing until its code is written"):
            expect(self.project.text_of(TEST)).to(equal(f'{self.lacking}        with and_("the list is first"):\n            raise NotImplementedError\n'))

        with it("should leave nothing waiting"):
            expect(self.waiting).to(equal([]))

    with context("which no longer writes the scenario a step was removed from"):
        with before.all:
            self.other = BY_HAND.replace("Close a board", "Shut a board")
            self.project = BoardsProject({MAP_FILE: MAP, SCENARIOS_FILE: SCENARIOS, TEST: self.other}, WAITING[:1], python_passed=0)
            self.waiting = self.project.synch()

        with it("should be left as it was"):
            expect(self.project.text_of(TEST)).to(equal(self.other))

        with it("should answer the removal under waiting, since nothing says where the step went"):
            expect(" ".join(self.waiting)).to(contain("step-5"))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
