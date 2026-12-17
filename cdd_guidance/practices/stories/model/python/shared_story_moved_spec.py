"""A story moved under another epic from a chat, where only a shared story file names it, in the decorator of each of its
scenarios. The move passed as written in Python with the scenarios left in the old sub-epic's shared story file, so the
graph held them under a story no longer there (card a94db2d0b70a)."""

from pathlib import Path

from expects import be_false, contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, SCENARIOS_FILE, SHARED_FILE, STORY, TWO_STORIES, BoardsProject, server_tier  # noqa: E402
from cdd_guidance.practices.stories.model.python.shared_story_moved import SharedScenarioMoved, SharedStoryMoved, StoriesNotParted  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

FOLDER = "story_tests/show-boards/open-boards"
OWN_FOLDER = "story_tests/print-boards/open-any-board"
SERVER_FILE = f"{FOLDER}/open-boards.story.server.spec.py"
DOMAIN_FILE = f"{FOLDER}/open-boards.story.domain.spec.py"
DOMAIN_TEXT = 'from space.kanban.story_test import load_shared, replay\n\nglobals().update(replay(load_shared(__file__, "open-boards"), DomainTier()))\n'
MOVED_STORY = "print-boards/open-any-board"
MOVED_SCENARIOS = f"{OWN_FOLDER}/open_any_board_story.test.md"
FILES = {
    **TWO_STORIES,
    MAP_FILE: f"{TWO_STORIES[MAP_FILE]}# (E) Print Boards\n## (S) Person --> Print A Board\n",
    SERVER_FILE: server_tier("    'open-any-board/open-a-board',\n    'close-any-board/close-a-board',\n"),
    DOMAIN_FILE: DOMAIN_TEXT,
}


def move(project: BoardsProject) -> None:
    project.call_from_chat("story.move_before", file=MAP_FILE, read_path=STORY, other={"file": MAP_FILE, "read_path": "print-boards/print-a-board"})


with description("a story moved under another epic, its scenarios in its old sub-epic's shared story file") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("beside another story"):
        with before.all:
            self.project = BoardsProject(FILES)
            move(self.project)
            self.own = self.project.text_of(f"{OWN_FOLDER}/open-any-board.story.shared.py")

        with it("should leave only the other story's scenarios in the file it shared"):
            expect(self.project.scenarios).to(equal(['"Close Any Board", "Close a board"']))

        with it("should write its scenarios, their bodies kept, in a shared story file of its own"):
            expect(self.own).to(equal(TWO_STORIES[SHARED_FILE].replace('SharedStories("Open Boards")', 'SharedStories("Open Any Board")').partition('\n\n\n@shared_stories.scenario("Close')[0] + "\n"))

        with it("should replay them on each tier that replayed them"):
            expect(self.project.text_of(f"{OWN_FOLDER}/open-any-board.story.domain.spec.py")).to(equal(DOMAIN_TEXT.replace("open-boards", "open-any-board")))

        with it("should have the new tier's lists name its scenarios alone"):
            expect(self.project.text_of(f"{OWN_FOLDER}/open-any-board.story.server.spec.py")).to(equal(server_tier("    'open-any-board/open-a-board',\n", shared="open-any-board")))

        with it("should have the old tier's lists name the other story's alone"):
            expect(self.project.text_of(SERVER_FILE)).to(equal(server_tier("    'close-any-board/close-a-board',\n")))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

        with context("and a step of its scenario then renamed"):
            with before.all:
                self.project.call_from_chat("step.rename", file=MOVED_SCENARIOS, read_path=f"{MOVED_STORY}/open-a-board/step-2", name="the Person double-clicks the board")

            with it("should write the step in its own shared story file"):
                expect(self.project.text_of(f"{OWN_FOLDER}/open-any-board.story.shared.py")).to(contain('@s.when("the Person double-clicks the board")'))

    with context("with no other story in the file"):
        with before.all:
            alone = {**FILES, SHARED_FILE: TWO_STORIES[SHARED_FILE].partition('\n\n\n@shared_stories.scenario("Close')[0] + "\n", SERVER_FILE: server_tier("    'open-any-board/open-a-board',\n")}
            self.project = BoardsProject(alone)
            move(self.project)

        with it("should leave no shared story file in the old folder, nor a file that replays it"):
            expect([file for file in (SHARED_FILE, SERVER_FILE, DOMAIN_FILE) if (self.project.root / file).exists()]).to(equal([]))

        with it("should write its scenarios in a shared story file of its own"):
            expect(self.project.text_of(f"{OWN_FOLDER}/open-any-board.story.shared.py")).to(contain('"Open Any Board", "Open a board"'))

    with context("whose own shared story file is already there"):
        with before.all:
            self.there = f"{OWN_FOLDER}/open-any-board.story.shared.py"
            self.project = BoardsProject({**FILES, self.there: "# kept by hand\n"})
            move(self.project)

        with it("should leave both files as they were"):
            expect([self.project.shared, self.project.text_of(self.there)]).to(equal([TWO_STORIES[SHARED_FILE], "# kept by hand\n"]))

        with it("should say in Python's failure which file is in the way"):
            expect(self.project.python_failure).to(contain("open-any-board.story.shared.py is already there"))

        with context("and taken away before a synch"):
            with before.all:
                (self.project.root / self.there).unlink()
                self.failures = self.project.synch()

            with it("should write its scenarios in a shared story file of its own"):
                expect(self.project.text_of(self.there)).to(contain('"Open Any Board", "Open a board"'))

            with it("should leave only the other story's scenarios in the file it shared"):
                expect(self.project.scenarios).to(equal(['"Close Any Board", "Close a board"']))

            with it("should leave no format waiting"):
                expect(self.failures).to(equal([]))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()


with description("a story parted from a shared story file that registers scenarios in a loop") as self:
    with it("should take a loop that registers its scenarios alone"):
        loop = 'for name in ("a", "b"):\n    @shared_stories.scenario("Open Any Board", name)\n    def _(s):\n        pass\n'
        moved = SharedStoryMoved(f'shared_stories = SharedStories("Open Boards")\n\n\n{loop}\n\n@shared_stories.scenario("Close Any Board", "Close a board")\ndef _(s):\n    pass\n', "Open Any Board")
        expect([loop in moved.taken, loop in moved.left]).to(equal([True, False]))

    with it("should refuse one that registers two stories' scenarios"):
        loop = 'for story in ("Open Any Board", "Close Any Board"):\n    @shared_stories.scenario(story, "Open")\n    def _(s):\n        pass\n'
        refused = None
        try:
            SharedStoryMoved(f"{loop}", "Open Any Board").taken
        except StoriesNotParted as raised:
            refused = raised
        expect(refused is None).to(be_false)


def _registered(story: str, scenario: str, said: str) -> str:
    return f'@shared_stories.scenario("{story}", "{scenario}")\ndef _(s):\n    @s.then("{said}")\n    def _(world):\n        pass\n'


_SHARED_HEAD = 'shared_stories = SharedStories("Open Boards")\n\n\n'
_OPENED, _CLOSED, _SHUT = _registered("Open Any Board", "Open a board", "it opens"), _registered("Close Any Board", "Close a board", "it closes"), _registered("Close Any Board", "Shut a board", "it shuts")
# Open a board is registered on line 4, Close a board on line 11 and Shut a board on line 18.
_SHARED_TWO = f"{_SHARED_HEAD}{_OPENED}\n\n{_CLOSED}\n\n{_SHUT}"
_CLOSE_LINES = [11, 18]
_NOTED = "# Opens the board the person picked.\n"

with description("a shared story file whose scenario moved under another story (issue 281)"):
    with it("should register the scenario under that story, after the last of its scenarios"):
        moved = SharedScenarioMoved(_SHARED_TWO).under(4, "Close Any Board", _CLOSE_LINES, None)
        expect(moved).to(equal(f"{_SHARED_HEAD}{_CLOSED}\n\n{_SHUT}\n\n{_OPENED.replace('Open Any Board', 'Close Any Board')}"))

    with it("should register it just before the scenario of that story that opens on the line it goes before"):
        moved = SharedScenarioMoved(_SHARED_TWO).under(4, "Close Any Board", _CLOSE_LINES, 18)
        expect(moved).to(equal(f"{_SHARED_HEAD}{_CLOSED}\n\n{_OPENED.replace('Open Any Board', 'Close Any Board')}\n\n{_SHUT}"))

    with it("should register it under a story the file registers nothing of where it stands"):
        moved = SharedScenarioMoved(_SHARED_TWO).under(4, "Print Any Board", [], None)
        expect(moved).to(equal(_SHARED_TWO.replace('"Open Any Board"', '"Print Any Board"')))

    with it("should take the comment lines above the scenario with it"):
        noted = f"{_SHARED_HEAD}{_NOTED}{_OPENED}\n\n{_CLOSED}\n\n{_SHUT}"
        moved = SharedScenarioMoved(noted).under(5, "Close Any Board", [12, 19], None)
        expect(moved).to(equal(f"{_SHARED_HEAD}{_CLOSED}\n\n{_SHUT}\n\n{_NOTED}{_OPENED.replace('Open Any Board', 'Close Any Board')}"))
