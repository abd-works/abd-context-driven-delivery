"""Changes the Change Log keeps for Python, replayed as a server starts whose first call shows the story map alone: its
graph, opened by names, has read no scenarios file and no story test. A step's removal was told to the person as a
failure graph.synch did not meet seconds later, and a story's rename was passed as written with no story test renamed
(card d8a4494eed73, change 3273)."""

from dataclasses import replace
from pathlib import Path

from expects import contain, equal, expect, have_length
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.graph.change_log import NodeChange, RemovalPlaces  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, RENAMED_FILES, SCENARIO, SCENARIOS_FILE, SHARED_FILE, STORIES_MODULE, STORY, STORY_RENAMED, TWO_STORIES, BoardsProject  # noqa: E402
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
EPIC = STORY.rpartition("/")[0]
RENAMED_TEST = STORY_TEST.replace("Open Any Board", "Open Every Board")
THEN_REMOVED = NodeChange(f"{STORIES_MODULE}.Step", f"{SCENARIO}/step-3", SCENARIOS_FILE, "remove", position=1, node_name="the board opens", practice="stories", written_at=RemovalPlaces(code={"python": [TEST]}))


SCENARIO_RENAMED_FILES = {MAP_FILE: FILES[MAP_FILE], SCENARIOS_FILE: FILES[SCENARIOS_FILE].replace("Scenario: Open a board", "Scenario: Open one board")}


def scenario_renamed(position: int) -> NodeChange:
    return NodeChange(f"{STORIES_MODULE}.Scenario", SCENARIO, SCENARIOS_FILE, "rename", {"name": "Open one board"}, position=position, node_name="Open a board", practice="stories")


def started(files: dict[str, str], *waiting: NodeChange) -> BoardsProject:
    """The board project with waiting kept for Python, its server's first call showing the story map alone."""
    return BoardsProject({MAP_FILE: files[MAP_FILE], SCENARIOS_FILE: files[SCENARIOS_FILE], TEST: STORY_TEST}, waiting, python_passed=0, shown_first=MAP_FILE)


with description("a change waiting for a Python story test as the server starts and shows the story map alone") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("which removed a step"):
        with before.all:
            self.project = started({**FILES, SCENARIOS_FILE: FILES[SCENARIOS_FILE].replace("*Then* the board opens\n", "")}, THEN_REMOVED)

        with it("should tell the person of no failure"):
            expect(self.project.python_failure).to(equal(""))

        with it("should be written in the story test"):
            expect(self.project.text_of(TEST)).to(equal(STORY_TEST.partition('        with then("the board opens"):')[0]))

    with context("which renamed a story"):
        with before.all:
            self.project = started(RENAMED_FILES, STORY_RENAMED)

        with it("should be written in the story test, and not passed as if none held the story"):
            expect(self.project.text_of(TEST)).to(equal(RENAMED_TEST))

    with context("which renamed a scenario"):
        with before.all:
            self.project = started(SCENARIO_RENAMED_FILES, scenario_renamed(1))

        with it("should be written in the story test, and not passed as if none held the scenario"):
            expect(self.project.text_of(TEST)).to(equal(STORY_TEST.replace("Open a board", "Open one board")))

    with context("which renamed a scenario, its story renamed after it"):
        with before.all:
            files = {file: text.replace("Open Any Board", "Open Every Board") for file, text in SCENARIO_RENAMED_FILES.items()}
            self.project = started(files, scenario_renamed(1), replace(STORY_RENAMED, position=2))

        with it("should write both names in the story test, with no failure told"):
            expect([self.project.python_failure, self.project.text_of(TEST)]).to(equal(["", RENAMED_TEST.replace("Open a board", "Open one board")]))

    with context("which renamed a story its shared story file names"):
        with before.all:
            self.project = BoardsProject({**RENAMED_FILES, SHARED_FILE: TWO_STORIES[SHARED_FILE]}, (STORY_RENAMED,), python_passed=0, shown_first=MAP_FILE)

        with it("should be written in the shared story file, with no failure told"):
            expect([self.project.python_failure, self.project.shared]).to(equal(["", RENAMED_FILES[SHARED_FILE]]))

    with context("which renamed a step, its story's scenarios moved to a file of its own after it"):
        with before.all:
            edits = [
                ("step.rename", {"file": SCENARIOS_FILE, "read_path": f"{SCENARIO}/step-2", "name": "the Person clicks the board"}),
                ("story.move_scenarios_to", {"file": MAP_FILE, "read_path": STORY, "into": "story_tests/show-boards/open-boards/open-any-board/open_any_board_story.test.md"}),
            ]
            at_once, stopped = BoardsProject(TWO_STORIES), BoardsProject(TWO_STORIES)
            for tool, arguments in edits:
                at_once.call_from_chat(tool, **arguments)
            self.at_once, self.project = at_once, stopped.started_again_after(edits)

        with it("should be written in the story test, its step found in the file the move put it in"):
            expect([self.project.python_failure, self.project.sources]).to(equal(["", self.at_once.sources]))

    # A story's test files stay in the folder of the epic's old name until they are moved, and were looked for under the
    # new name alone.
    with context("which renamed a story, its epic renamed after it"):
        with before.all:
            edits = [("story.rename", {"file": MAP_FILE, "read_path": STORY, "name": "Open Every Board"}), ("epic.rename", {"file": MAP_FILE, "read_path": EPIC, "name": "See Boards"})]
            self.project = BoardsProject(TWO_STORIES).started_again_after(edits)

        with it("should be written in the shared story file in the folder of the epic's old name"):
            expect([self.project.python_failure, self.project.shared]).to(equal(["", RENAMED_FILES[SHARED_FILE]]))

    with context("which renamed a scenario, its epic renamed and its story tests moved after it"):
        with before.all:
            edits = [
                ("scenario.rename", {"file": SCENARIOS_FILE, "read_path": SCENARIO, "name": "Open one board"}),
                ("epic.rename", {"file": MAP_FILE, "read_path": EPIC, "name": "See Boards"}),
                ("epic.move_story_tests", {"file": MAP_FILE, "read_path": "show-boards/see-boards", "old_path": EPIC}),
            ]
            at_once = BoardsProject(TWO_STORIES)
            for tool, arguments in edits:
                at_once.call_from_chat(tool, **arguments)
            self.at_once, self.project = at_once, BoardsProject(TWO_STORIES).started_again_after(edits)

        with it("should be written in the shared story file that moved"):
            expect([self.project.python_failure, self.project.sources]).to(equal(["", self.at_once.sources]))

    with context("which renamed a scenario, its epic renamed after it and its story tests left where they were"):
        with before.all:
            edits = [("scenario.rename", {"file": SCENARIOS_FILE, "read_path": SCENARIO, "name": "Open one board"}), ("epic.rename", {"file": MAP_FILE, "read_path": EPIC, "name": "See Boards"})]
            self.project = BoardsProject(TWO_STORIES).started_again_after(edits)
            self.failures = self.project.synch()
            self.project.call_from_chat("epic.move_story_tests", file=MAP_FILE, read_path="show-boards/see-boards", old_path=EPIC)
            self.failures_once_moved = self.project.synch()

        with it("should tell which folder to move them to, rather than that somebody changed the file"):
            expect(self.failures).to(have_length(1))
            expect(self.failures[0]).to(contain("epic.move_story_tests"))
            expect(self.failures[0]).not_to(contain("changed by hand"))

        with it("should be written once they are moved there"):
            expect([self.failures_once_moved, [file for file, text in self.project.sources.items() if "Open a board" in text]]).to(equal([[], []]))

    with context("which a server before it passed as written, a story's rename its story test never took"):
        with before.all:
            files = {MAP_FILE: RENAMED_FILES[MAP_FILE], SCENARIOS_FILE: RENAMED_FILES[SCENARIOS_FILE], TEST: STORY_TEST}
            self.project = BoardsProject(files, (STORY_RENAMED,), python_passed=1, shown_first=MAP_FILE)
            self.failures = self.project.synch()

        with it("should be written by the next graph.synch"):
            expect([self.failures, self.project.text_of(TEST)]).to(equal([[], RENAMED_TEST]))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
