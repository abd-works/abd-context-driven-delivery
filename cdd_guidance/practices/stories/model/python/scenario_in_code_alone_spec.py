"""A scenario that a Python story test writes and no scenarios file does, renamed through the story test that holds it:
the rename was refused, as a story test is read and not edited (card d8a4494eed73)."""

from pathlib import Path

from expects import be_empty, contain, equal, expect
from mamba import before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, SCENARIO, SCENARIOS_FILE, STORY, BoardsProject  # noqa: E402
from cdd_guidance.practices.stories.model.opened_story_map import StoryMapEditRefused  # noqa: E402
from harness.agent_tools.tool_call import ToolCall  # noqa: E402

TEST = "story_tests/show-boards/open-boards/open_boards_story.test.py"
OWN_TEST = "story_tests/show-boards/open-boards/open-any-board/open_any_board_story.test.py"
TEXT = '''from story_test import given, scenario, story, when

with story("Open Any Board"):
    with scenario("Open a board"):
        with given("the session holds a board"):
            boards = Boards()
    with scenario("Share a board"):
        with when("the Person shares the board"):
            boards.share()
'''
RENAMED = TEXT.replace('"Share a board"', '"Share one board"')


def project_of(**files: str) -> BoardsProject:
    """The board project, its scenarios file holding Open a board alone, with files, by their path from the project."""
    return BoardsProject({MAP_FILE: FILES[MAP_FILE], SCENARIOS_FILE: FILES[SCENARIOS_FILE], **files})


def renamed(project: BoardsProject, name: str = "Share one board", path: str = f"{STORY}/share-a-board") -> BoardsProject:
    project.call_from_chat("scenario.rename", file=TEST, read_path=path, name=name)
    return project


def names_on_graph(project: BoardsProject) -> list[str]:
    return sorted({node.name for node in ToolCall({}, project.root).session.graph.practices.named("stories").reading.in_graph.nodes("Scenario")})


with description("a scenario that only a Python story test writes") as self:
    with context("that is renamed"):
        with before.all:
            self.project = renamed(project_of(**{TEST: TEXT}))
            self.waiting = self.project.synch()

        with it("should be called by its new name there, every other line as it was"):
            expect(self.project.text_of(TEST)).to(equal(RENAMED))

        with it("should be called by it on the knowledge graph"):
            expect(names_on_graph(self.project)).to(equal(["Open a board", "Share one board"]))

        with it("should leave the scenarios file as it was"):
            expect(self.project.text_of(SCENARIOS_FILE)).to(equal(FILES[SCENARIOS_FILE]))

        with it("should leave nothing waiting"):
            expect(self.waiting).to(be_empty)

    with context("that a second Python story test writes too, when it is renamed"):
        with before.all:
            self.project = renamed(project_of(**{TEST: TEXT, OWN_TEST: TEXT}))

        with it("should be called by its new name in both"):
            expect([self.project.text_of(TEST), self.project.text_of(OWN_TEST)]).to(equal([RENAMED, RENAMED]))

    # A scenario the story test holds could not be added to the scenarios file at all: the graph held its path already.
    with context("that is added to its story"):
        with before.all:
            self.project = project_of(**{TEST: TEXT})
            self.project.call_from_chat("story.new_scenario", file=SCENARIOS_FILE, read_path=STORY, name="Share a board")
            self.texts = [self.project.text_of(TEST), self.project.text_of(SCENARIOS_FILE)]
            self.waiting = self.project.synch()

        with it("should be written in the scenarios file after the story's others, with the steps its story test gives it"):
            expect(self.texts[1]).to(equal(f"{FILES[SCENARIOS_FILE].rstrip()}\n\n#### Scenario: Share a board\n\n*When* the Person shares the board\n"))

        with it("should leave the story test as it was"):
            expect(self.texts[0]).to(equal(TEXT))

        with it("should leave nothing waiting"):
            expect([self.waiting, self.project.python_failure]).to(equal([[], ""]))

        with context("and then has a step reworded"):
            with before.all:
                self.project.call_from_chat("step.rename", file=SCENARIOS_FILE, read_path=f"{STORY}/share-a-board/step-1", name="the Person lends the board")

            with it("should say it in both"):
                expect([self.project.text_of(TEST), self.project.text_of(SCENARIOS_FILE)]).to(equal([text.replace("shares the board", "lends the board") for text in self.texts]))

    # From the fourth judge of card 5257b958bc64: a scenario added before another was put in the scenarios file at its
    # place, and in the story test after the story's last block.
    with context("that is added to its story before the scenario a story test writes first"):
        with before.all:
            self.project = project_of(**{TEST: TEXT})
            self.project.call_from_chat("story.new_scenario", file=SCENARIOS_FILE, read_path=STORY, name="Wrap a board", before=SCENARIO)
            self.test = self.project.text_of(TEST)

        with it("should be put in the story test just before that scenario's block"):
            expect(self.test.index('scenario("Wrap a board")') < self.test.index('scenario("Open a board")')).to(equal(True))

        with it("should leave nothing waiting"):
            expect([self.project.synch(), self.project.python_failure]).to(equal([[], ""]))

    with context("that is added to a story with no scenarios file"):
        with before.all:
            self.project = BoardsProject({MAP_FILE: FILES[MAP_FILE], TEST: TEXT}, shown_first=MAP_FILE)
            self.project.call_from_chat("story.new_scenario", file=MAP_FILE, read_path=STORY, name="Share a board")

        with it("should start the story's scenarios file, with the steps its story test gives it"):
            expect(self.project.text_of(OWN_TEST.replace(".py", ".md"))).to(contain("#### Scenario: Share a board\n\n*When* the Person shares the board\n"))

        with it("should leave the story test as it was"):
            expect([self.project.text_of(TEST), self.project.python_failure]).to(equal([TEXT, ""]))

with description("a scenario that its scenarios file writes, renamed through its Python story test") as self:
    with before.all:
        self.project = project_of(**{TEST: TEXT})
        self.failure = None
        try:
            renamed(self.project, "Open one board", SCENARIO)
        except StoryMapEditRefused as refused:
            self.failure = refused

    with it("should be refused, naming the scenarios file to rename it in"):
        expect(str(self.failure)).to(contain(f"Open a board is written in {SCENARIOS_FILE}; rename it there"))

    with it("should keep its name in both"):
        expect([self.project.text_of(TEST), self.project.text_of(SCENARIOS_FILE)]).to(equal([TEXT, FILES[SCENARIOS_FILE]]))
