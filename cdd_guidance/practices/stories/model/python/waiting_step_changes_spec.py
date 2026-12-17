"""Several changes of one scenario's steps waiting for Python as a server starts: each is written on the step it was made
on, found by its place as the changes before it leave it, so the story test ends as it would had each been written at
once. A step's path is its place, so a move, or a rename before a removal, was written on another step or passed as
written with nothing changed (card d8a4494eed73)."""

from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, SCENARIO, SCENARIOS_FILE, STORY, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

TEST = "story_tests/show-boards/open-boards/open_boards_story.test.py"
STORY_TEST = '''from story_test import given, scenario, story, then, when

with story("Open Any Board"):
    with scenario("Open a board"):
        with given("the session holds a board"):
            self.boards = Boards()
        with when("the Person presses the board"):
            self.boards.press()
        with then("the board opens"):
            expect(self.boards.is_open).to(equal(True))
'''
OUTLINE = (
    "# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n#### Scenario Outline: Open a board\n\n"
    "*Given* the session holds a {board}\n*When* the Person presses the {board}\n*Then* the {board} opens\n\n"
    "#### Examples\n\n| board |\n| --- |\n| Plan |\n| Map |\n"
)
OUTLINE_TEST = '''from story_test import given, scenario, story, then, when

with story("Open Any Board"):
    with scenario("Open a board | Plan"):
        with given("the session holds a Plan"):
            self.boards = Boards("Plan")
        with when("the Person presses the Plan"):
            self.boards.press()
        with then("the Plan opens"):
            expect(self.boards.opened).to(equal("Plan"))
    with scenario("Open a board | Map"):
        with given("the session holds a Map"):
            self.boards = Boards("Map")
        with when("the Person presses the Map"):
            self.boards.press()
        with then("the Map opens"):
            expect(self.boards.opened).to(equal("Map"))
'''


def step(place: str, scenario: str = SCENARIO) -> dict:
    return {"file": SCENARIOS_FILE, "read_path": f"{scenario}/{place}"}


def renamed(place: str, name: str, scenario: str = SCENARIO) -> tuple:
    return "step.rename", {**step(place, scenario), "name": name}


def removed(place: str) -> tuple:
    return "step.remove", step(place)


def moved(place: str, before: str) -> tuple:
    return "step.move_before", {**step(place), "other": step(before)}


def added(text: str, step_type: str = "when") -> tuple:
    """A step of step_type added after the scenario's steps: a step of its own after the last, a Then; one chained onto
    that Then as an And when it is a Then too."""
    return "scenario.new_step", {"file": SCENARIOS_FILE, "read_path": SCENARIO, "step_type": step_type, "text": text}


SCENARIO_RENAMED = ("scenario.rename", {"file": SCENARIOS_FILE, "read_path": SCENARIO, "name": "Open one board"})
SEQUENCES = {
    "a step moved": [moved("step-3", "step-2")],
    "a step renamed, then the one before it removed": [renamed("step-3", "it opens wide"), removed("step-2")],
    "a step renamed, then moved": [renamed("step-3", "it opens wide"), moved("step-3", "step-2")],
    "a step moved, then renamed": [moved("step-3", "step-2"), renamed("step-2", "it opens wide")],
    "a step moved, then moved again": [moved("step-3", "step-1"), moved("step-3", "step-2")],
    "a step moved, then removed": [moved("step-3", "step-2"), removed("step-2")],
    "a step added, then another removed": [added("the list shows it"), removed("step-2")],
    "a step added, then removed": [added("the list shows it"), removed("step-4")],
    "a Then added after the last Then, then removed": [added("the list shows it", "then"), removed("step-3/step-1")],
    "a line chained onto a step, then the step before it removed": [("step.new_continuation", {**step("step-3"), "keyword": "And", "text": "the list shows it"}), removed("step-2")],
    "a step's keyword changed, then the one before it removed": [("step.edit_keyword", {**step("step-3"), "keyword": "When"}), removed("step-2")],
    "a step renamed, then its scenario": [renamed("step-2", "the Person clicks the board"), SCENARIO_RENAMED],
    "a step renamed, then its story": [renamed("step-2", "the Person clicks the board"), ("story.rename", {"file": MAP_FILE, "read_path": STORY, "name": "Open Every Board"})],
}
OF_AN_OUTLINE = ("a step moved", "a step renamed, then the one before it removed", "a step added, then another removed")


def held_then_waiting(*later: tuple) -> tuple[str, BoardsProject]:
    """A Then added after the scenario's Then, then each of later, all waiting for Python as a server starts, the
    scenarios file holding the Then as one of its own, as the tool before card 27a56b0a00bc wrote it; its change-log
    entry is the same new_step. The scenarios file, and the project the changes waited in."""
    at_once = BoardsProject({MAP_FILE: FILES[MAP_FILE], SCENARIOS_FILE: FILES[SCENARIOS_FILE], TEST: STORY_TEST})
    for tool, arguments in (added("the list shows it", "then"), *later):
        at_once.call_from_chat(tool, **arguments)
    held = at_once.text_of(SCENARIOS_FILE).replace("*And* the list shows it", "*Then* the list shows it")
    return held, BoardsProject({MAP_FILE: at_once.text_of(MAP_FILE), SCENARIOS_FILE: held, TEST: STORY_TEST}, at_once.changes, python_passed=0, shown_first=MAP_FILE)


class WaitedAndAtOnce:
    """The same edits made twice from files: each written in Python at once, and all waiting as a server starts whose
    first call shows the story map alone; the story test each leaves, and what the second told the person."""

    def __init__(self, files: dict[str, str], edits: list[tuple]) -> None:
        at_once = BoardsProject(files)
        for tool, arguments in edits:
            at_once.call_from_chat(tool, **arguments)
        self.at_once = at_once.text_of(TEST)
        self.told_at_once = at_once.python_failure
        held = {file: at_once.text_of(file) for file in (MAP_FILE, SCENARIOS_FILE)}
        waited = BoardsProject({**held, TEST: files[TEST]}, at_once.changes, python_passed=0, shown_first=MAP_FILE)
        self.told = waited.python_failure
        self.waited = waited.text_of(TEST)


def left(both: WaitedAndAtOnce) -> list[str]:
    """What the person was told of either, and the story test the changes that waited leave."""
    return [both.told_at_once, both.told, both.waited]


def as_at_once(both: WaitedAndAtOnce) -> list[str]:
    """No failure told, and the story test as each change written at once leaves it."""
    return ["", "", both.at_once]


with description("changes of a scenario's steps waiting for its Python story test as the server starts") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("where the story test writes the scenario once"):
        with before.all:
            files = {MAP_FILE: FILES[MAP_FILE], SCENARIOS_FILE: FILES[SCENARIOS_FILE], TEST: STORY_TEST}
            self.of = {named: WaitedAndAtOnce(files, edits) for named, edits in SEQUENCES.items()}

        with it("should be written as at once with a step moved"):
            both = self.of["a step moved"]
            expect(left(both)).to(equal(as_at_once(both)))

        with it("should be written as at once with a step renamed, then the one before it removed"):
            both = self.of["a step renamed, then the one before it removed"]
            expect(left(both)).to(equal(as_at_once(both)))

        with it("should be written as at once with a step renamed, then moved"):
            both = self.of["a step renamed, then moved"]
            expect(left(both)).to(equal(as_at_once(both)))

        with it("should be written as at once with a step moved, then renamed"):
            both = self.of["a step moved, then renamed"]
            expect(left(both)).to(equal(as_at_once(both)))

        with it("should be written as at once with a step moved, then moved again"):
            both = self.of["a step moved, then moved again"]
            expect(left(both)).to(equal(as_at_once(both)))

        with it("should be written as at once with a step moved, then removed"):
            both = self.of["a step moved, then removed"]
            expect(left(both)).to(equal(as_at_once(both)))

        with it("should be written as at once with a step added, then another removed"):
            both = self.of["a step added, then another removed"]
            expect(left(both)).to(equal(as_at_once(both)))

        with it("should be written as at once with a step added, then removed"):
            both = self.of["a step added, then removed"]
            expect(left(both)).to(equal(as_at_once(both)))

        with it("should be written as at once with a Then added after the last Then, then removed"):
            both = self.of["a Then added after the last Then, then removed"]
            expect(left(both)).to(equal(as_at_once(both)))

        with it("should be written as at once with a line chained onto a step, then the step before it removed"):
            both = self.of["a line chained onto a step, then the step before it removed"]
            expect(left(both)).to(equal(as_at_once(both)))

        with it("should be written as at once with a step's keyword changed, then the one before it removed"):
            both = self.of["a step's keyword changed, then the one before it removed"]
            expect(left(both)).to(equal(as_at_once(both)))

        with it("should be written as at once with a step renamed, then its scenario"):
            both = self.of["a step renamed, then its scenario"]
            expect(left(both)).to(equal(as_at_once(both)))

        with it("should be written as at once with a step renamed, then its story"):
            both = self.of["a step renamed, then its story"]
            expect(left(both)).to(equal(as_at_once(both)))

    with context("where the story test writes each example of an outline as a scenario"):
        with before.all:
            files = {MAP_FILE: FILES[MAP_FILE], SCENARIOS_FILE: OUTLINE, TEST: OUTLINE_TEST}
            self.of = {named: WaitedAndAtOnce(files, SEQUENCES[named]) for named in OF_AN_OUTLINE}

        with it("should be written as at once in each with a step moved"):
            both = self.of["a step moved"]
            expect(left(both)).to(equal(as_at_once(both)))

        with it("should be written as at once in each with a step renamed, then the one before it removed"):
            both = self.of["a step renamed, then the one before it removed"]
            expect(left(both)).to(equal(as_at_once(both)))

        with it("should be written as at once in each with a step added, then another removed"):
            both = self.of["a step added, then another removed"]
            expect(left(both)).to(equal(as_at_once(both)))

    with context("where a Then added after the last Then waits from before new_step chained it, the scenarios file holding it as a Then of its own"):
        with before.all:
            self.held_then, self.waited = held_then_waiting()

        with it("should write the step in the story test as a Then of its own, as the scenarios file holds it"):
            expect([self.held_then.count("*Then*"), self.waited.python_failure, self.waited.text_of(TEST).count('with then("the list shows it"):')]).to(equal([2, "", 1]))

    with context("where that Then waits with the When before it removed after it"):
        with before.all:
            self.held_then, self.waited = held_then_waiting(removed("step-2"))

        with it("should write the Then of its own and take the When out, telling nothing"):
            test = self.waited.text_of(TEST)
            expect([self.waited.python_failure, test.count('with then("the list shows it"):'), test.count('with when(')]).to(equal(["", 1, 0]))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
