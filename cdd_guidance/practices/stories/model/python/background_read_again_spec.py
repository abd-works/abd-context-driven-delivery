"""The Background of a story whose scenarios file and Python story test both write it, once that story test is read
again: the story test's took the place of the scenarios file's on the graph, named at the first line of the story map,
so every later edit of the Background was refused as on no story map (card d8a4494eed73)."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.agent_tools.tool_call import ToolCall  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, SCENARIOS_FILE, STORY, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

TEST = "story_tests/show-boards/open-boards/open_boards_story.test.py"
_BACKGROUND = f"{STORY}/background"
_WITH_BACKGROUND = FILES[SCENARIOS_FILE].replace("#### Scenario:", "### Background\n\n*Given* a Person is signed in\n\n### Behaviors\n\n#### Scenario:", 1)
_STORY_TEST = '''from story_test import background, given, scenario, story, then, when

with story("Open Any Board"):
    with background.background:
        with given("a Person is signed in"):
            sign_in()
'''
_SCENARIO_TEST = '''    with scenario("Open a board"):
        with given("a board"):
            make_board()
'''
_ONLY_IN_PYTHON = '''    with scenario("Open a shared board"):
        with given("a shared board"):
            share_board()
'''


class _ReadAgain:
    """The boards project with story_test its Python story test and scenarios its scenarios file, the story test read
    again as a check after an edit reads it."""

    def __init__(self, scenarios: str, story_test: str) -> None:
        self.project = BoardsProject({MAP_FILE: FILES[MAP_FILE], SCENARIOS_FILE: scenarios, TEST: story_test})
        self.graph = ToolCall({}, self.project.root).session.graph
        self.graph.reads.refresh([str(self.project.root / TEST)], apart=False, checks=False)

    @property
    def backgrounds(self) -> list[tuple[str, str, int]]:
        """The path, file and first line of each Background the graph holds."""
        held = self.graph.practices.named("stories").reading.in_graph.nodes("Background")
        return [(node.path, node.source.file, node.source.start_line) for node in held]


with description("a story's Background its scenarios file and its Python story test both write") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("once the story test is read again"):
        with before.all:
            self.read = _ReadAgain(_WITH_BACKGROUND, _STORY_TEST + _SCENARIO_TEST)
            self.held = self.read.backgrounds
            self.read.project.call_from_chat("step.rename", file=SCENARIOS_FILE, read_path=f"{_BACKGROUND}/step-1", name="an editor is signed in")

        with it("should be the one the scenarios file writes, at its heading there"):
            at = _WITH_BACKGROUND.splitlines().index("### Background") + 1
            expect(self.held).to(equal([(_BACKGROUND, SCENARIOS_FILE, at)]))

        with it("should take an edit of its given, in the scenarios file and in the story test"):
            expect(self.read.project.text_of(SCENARIOS_FILE)).to(contain("*Given* an editor is signed in"))
            expect(self.read.project.text_of(TEST)).to(contain('with given("an editor is signed in"):\n            sign_in()'))

    with context("once a story test that writes one scenario more is read again"):
        with before.all:
            self.held = _ReadAgain(_WITH_BACKGROUND, _STORY_TEST + _SCENARIO_TEST + _ONLY_IN_PYTHON).backgrounds

        with it("should still be the one the scenarios file writes"):
            expect([(path, file) for path, file, _ in self.held]).to(equal([(_BACKGROUND, SCENARIOS_FILE)]))

    with context("once only the story test writes it"):
        with before.all:
            self.held = _ReadAgain(FILES[SCENARIOS_FILE], _STORY_TEST + _SCENARIO_TEST).backgrounds

        with it("should be the one the story test writes, at its line there"):
            expect(self.held).to(equal([(_BACKGROUND, TEST, 4)]))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
