"""A scenario's steps, and a story's name and scenarios, edited from a chat through the Stories tools, the story test a
shared story file: each step added, moved or removed is written in the file as a function under its decorator, after the tool has answered the chat, as
the cdd server writes every format but the scenarios file once a chat's call is answered (theme 6: a step put in or
moved in a shared story file was refused, and a step's function was read as no step, so a removal or a rename wrote
nothing there; a move or a removal made from a chat wrote nothing in any story test, as the node written after the
answer did not have the blocks the edit found before it). A shared story file writes no block of a story: each scenario's
decorator names it, so a story's rename wrote nothing there and passed as written, every later change of its scenarios
found no declaration under the new name, and a new scenario had no place to go (issue #231)."""

import json
import time

from expects import be_below, contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.agent_tools.agent_tools import ToolsetReference
from harness.installation.repository_toolsets import RepositoryToolsets
from pathlib import Path

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest  # noqa: E402
from harness.graph.change_log import CHANGE_LOG_FILE_NAME, NodeChange  # noqa: E402
from harness.graph.removal_places import RemovalPlaces  # noqa: E402
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER  # noqa: E402
from harness.installation.data_class import data_of  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject  # noqa: E402

TOOLSETS = (
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
    "cdd_guidance.practices.stories.model.story_map:Scenario",
    "cdd_guidance.practices.stories.model.story_map:Step",
    "space.session.sessions:Sessions",
    "harness.graph.graph:Graph",
)
MAP_FILE = ".context/story-map.md"
SCENARIOS_FILE = "story_tests/show-boards/open-boards/open_boards_story.test.md"
SHARED_FILE = "story_tests/show-boards/open-boards/open-boards.story.shared.py"
SCENARIO = "show-boards/open-boards/open-any-board/open-a-board"
FILES = {
    MAP_FILE: "# (E) Show Boards\n## (E) Open Boards\n### (S) Person --> Open Any Board\n",
    SCENARIOS_FILE: (
        "# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n#### Scenario: Open a board\n\n"
        "*Given* the session holds a board\n*When* the Person presses the board\n*Then* the board opens\n"
    ),
    SHARED_FILE: (
        'shared_stories = SharedStories("Open Boards")\n\n\n'
        '@shared_stories.scenario("Open Any Board", "Open a board")\ndef _(s):\n'
        '    @s.given("the session holds a board")\n    def _(world):\n        world.seed()\n\n'
        '    @s.when("the Person presses the board")\n    def _(world):\n        world.press()\n\n'
        '    @s.then("the board opens")\n    def _(world):\n        pass\n'
    ),
}


# The story Close Any Board beside Open Any Board: on the map, in the sub-epic's scenarios file and in its shared story
# file, so an edit of one story is seen to leave the other's lines as they were.
OTHER_SCENARIO = (
    '\n\n@shared_stories.scenario("Close Any Board", "Close a board")\ndef _(s):\n'
    '    @s.when("the Person closes the board")\n    def _(world):\n        world.close()\n'
)
TWO_STORIES = {
    MAP_FILE: f"{FILES[MAP_FILE]}### (S) Person --> Close Any Board\n",
    SCENARIOS_FILE: f"{FILES[SCENARIOS_FILE]}\n## Story: Close Any Board\n\n#### Scenario: Close a board\n\n*When* the Person closes the board\n",
    SHARED_FILE: f"{FILES[SHARED_FILE]}{OTHER_SCENARIO}",
}
STORY = "show-boards/open-boards/open-any-board"
RENAMED_STORY = "show-boards/open-boards/open-every-board"
RENAMED_FILES = {file: text.replace("Open Any Board", "Open Every Board") for file, text in TWO_STORIES.items()}
_STORIES_MODULE = "cdd_guidance.practices.stories.model.story_map"
STORY_RENAMED = NodeChange(f"{_STORIES_MODULE}.Story", STORY, MAP_FILE, "rename", {"name": "Open Every Board"}, position=1, node_name="Open Any Board", practice="stories")


def scenario_removed(shared_file: str = SHARED_FILE) -> NodeChange:
    """The removal of Open Every Board's scenario from its scenarios file, which kept it declared in shared_file."""
    return NodeChange(f"{_STORIES_MODULE}.Scenario", f"{RENAMED_STORY}/open-a-board", SCENARIOS_FILE, "remove", position=2, node_name="Open a board", practice="stories", written_at=RemovalPlaces(code={"python": [shared_file]}))


class BoardsProject:
    """A throwaway project holding files, the board map, Open Any Board's scenarios and its shared story file unless
    given, and the changes its session's Change Log keeps, which markdown has written and Python has written up to
    python_passed, whose tools run on a ProjectToolsets as the cdd server answers a chat."""

    def __init__(self, files: dict[str, str] = FILES, changes: tuple[NodeChange, ...] = (), python_passed: int = 0) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        # A format no fidelity writes, left at the log's start, keeps every change when the graph is saved, as draw.io
        # kept for an earlier version does in a long session.
        passed = {"markdown": changes[-1].position, "python": python_passed, "drawio": 0} if changes else {}
        log = [*(change.line for change in changes), *(json.dumps({"format": format, "passed": at}) for format, at in passed.items())]
        kept = {f".sessions/boards/{CHANGE_LOG_FILE_NAME}": "".join(f"{line}\n" for line in log)} if changes else {}
        for file, text in {".sessions/boards/session.json": json.dumps({"name": "boards"}), **files, **kept}.items():
            (self.root / file).parent.mkdir(parents=True, exist_ok=True)
            (self.root / file).write_text(text, encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(text) for text in TOOLSETS])
        self.server.invoke("sessions.switch", {"name": "boards", "create": True})
        self.server.invoke("story-map.show", {"file": SCENARIOS_FILE})

    def call_from_chat(self, tool: str, **arguments):
        """tool called as an agent in a chat calls it: answered while the call is being answered, and its writes in the
        other formats made after its answer, before this returns."""
        call = ToolCall(arguments, self.root, ToolRequest(tool=tool, answers_a_chat=True))
        with CALLS_BEING_ANSWERED.answering(call):
            answer = json.loads(json.dumps(self.server.answer(tool, call), default=data_of))
        WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()
        return answer

    @property
    def shared(self) -> str:
        return (self.root / SHARED_FILE).read_text(encoding="utf-8")

    @property
    def steps(self) -> list[str]:
        """The words of each step the shared story file writes, in its order."""
        return [line.strip()[len('@s.'):] for line in self.shared.splitlines() if line.strip().startswith("@s.")]

    @property
    def scenarios(self) -> list[str]:
        """The story and the scenario each decorator of the shared story file names, in its order."""
        return [line.partition(".scenario(")[2].rstrip(")") for line in self.shared.splitlines() if line.startswith("@shared_stories.scenario(")]

    @property
    def python_failure(self) -> str:
        return ToolCall({}, self.root).session.graph.changes.failure_of("python")

    def synch(self) -> list[str]:
        """Synch the formats from a chat; the failure of each format still waiting after it."""
        return [each["failure"] for each in self.call_from_chat("graph.synch")["waiting"]]


with description("a scenario's steps edited from a chat, its story test a shared story file") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("with a Then added"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.project = BoardsProject()
            started = time.monotonic()
            self.project.call_from_chat("scenario.new_step", file=SCENARIOS_FILE, read_path=SCENARIO, step_type="then", text="the board shows its cards")
            self.took = time.monotonic() - started

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should write the Then as a function under its decorator after the last step"):
            expect(self.project.steps).to(equal(['given("the session holds a board")', 'when("the Person presses the board")', 'then("the board opens")', 'then("the board shows its cards")']))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

        with it("should write every format within a second"):
            expect(self.took).to(be_below(1.0))

    with context("with its Then moved before its When"):
        with before.all:
            self.project = BoardsProject()
            self.project.call_from_chat("step.move_before", file=SCENARIOS_FILE, read_path=f"{SCENARIO}/step-3", other={"file": SCENARIOS_FILE, "read_path": f"{SCENARIO}/step-2"})

        with it("should write the Then's function, its body kept, above the When's"):
            expect(self.project.shared).to(contain('    @s.then("the board opens")\n    def _(world):\n        pass\n\n    @s.when("the Person presses the board")\n    def _(world):\n        world.press()\n'))

        with it("should leave no blank line at the end of the file"):
            expect(self.project.shared.endswith("world.press()\n")).to(equal(True))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with context("with its When removed"):
        with before.all:
            self.project = BoardsProject()
            self.project.call_from_chat("step.remove", file=SCENARIOS_FILE, read_path=f"{SCENARIO}/step-2")

        with it("should take the When's function out, one blank line left parting the Given's from the Then's"):
            expect(self.project.shared).to(contain('        world.seed()\n\n    @s.then("the board opens")\n'))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with context("with its last step removed"):
        with before.all:
            self.project = BoardsProject()
            self.project.call_from_chat("step.remove", file=SCENARIOS_FILE, read_path=f"{SCENARIO}/step-3")

        with it("should take the Then's function out, leaving no blank line at the end of the file"):
            expect(self.project.shared.endswith("world.press()\n")).to(equal(True))

    with context("with a step renamed"):
        with before.all:
            self.project = BoardsProject()
            self.project.call_from_chat("step.rename", file=SCENARIOS_FILE, read_path=f"{SCENARIO}/step-2", name="the Person double-clicks the board")

        with it("should write the step's decorator again with its new words, its body kept"):
            expect(self.project.shared).to(contain('    @s.when("the Person double-clicks the board")\n    def _(world):\n        world.press()\n'))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()


with description("a story edited from a chat, its story test a shared story file that names it in each scenario's decorator") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("with the story renamed"):
        with before.all:
            self.project = BoardsProject(TWO_STORIES)
            started = time.monotonic()
            self.project.call_from_chat("story.rename", file=MAP_FILE, read_path=STORY, name="Open Every Board")
            self.took = time.monotonic() - started

        with it("should name the story by its new name in each of its scenarios' decorators, and no other story"):
            expect(self.project.shared).to(equal(RENAMED_FILES[SHARED_FILE]))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

        with it("should write every format within a second"):
            expect(self.took).to(be_below(1.0))

        with context("and its scenario then removed"):
            with before.all:
                self.project.call_from_chat("scenario.remove", file=SCENARIOS_FILE, read_path=f"{RENAMED_STORY}/open-a-board")

            with it("should take the scenario's function out, the other story's left"):
                expect(self.project.scenarios).to(equal(['"Close Any Board", "Close a board"']))

            with it("should fail in Python for nothing"):
                expect(self.project.python_failure).to(equal(""))

    with context("with a scenario added"):
        with before.all:
            self.project = BoardsProject(TWO_STORIES)
            self.project.call_from_chat("story.new_scenario", file=SCENARIOS_FILE, read_path=STORY, name="Open no board")

        with it("should write the scenario as a function under its decorator after the story's last scenario"):
            expect(self.project.shared).to(contain('        pass\n\n\n@shared_stories.scenario("Open Any Board", "Open no board")\ndef _(s):\n    pass\n\n\n@shared_stories.scenario("Close Any Board", "Close a board")\n'))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

        with context("and a step then added to it"):
            with before.all:
                self.project.call_from_chat("scenario.new_step", file=SCENARIOS_FILE, read_path=f"{STORY}/open-no-board", step_type="then", text="no board opens")

            with it("should write the step in place of the scenario's pass, failing until it is written"):
                expect(self.project.shared).to(contain('"Open no board")\ndef _(s):\n    @s.then("no board opens")\n    def _(world):\n        raise NotImplementedError\n'))

            with context("and the scenario then removed"):
                with before.all:
                    self.project.call_from_chat("scenario.remove", file=SCENARIOS_FILE, read_path=f"{STORY}/open-no-board")

                with it("should leave the file as it was before the scenario was added"):
                    expect(self.project.shared).to(equal(TWO_STORIES[SHARED_FILE]))

    with context("that also has a story test of its own, with a scenario added"):
        with before.all:
            self.own_test = "story_tests/show-boards/open-boards/open-any-board/open_any_board_story.test.py"
            self.project = BoardsProject({**TWO_STORIES, self.own_test: 'with story("Open Any Board"):\n    with scenario("Open a board"):\n        pass\n'})
            self.project.call_from_chat("story.new_scenario", file=SCENARIOS_FILE, read_path=STORY, name="Open no board")

        with it("should write the scenario in its own story test"):
            expect((self.project.root / self.own_test).read_text(encoding="utf-8")).to(contain('    with scenario("Open no board"):\n        pass\n'))

        with it("should leave the shared story file as it was"):
            expect(self.project.shared).to(equal(TWO_STORIES[SHARED_FILE]))

    with context("with a scenario added to the last story of the file"):
        with before.all:
            self.project = BoardsProject()
            self.project.call_from_chat("story.new_scenario", file=SCENARIOS_FILE, read_path=STORY, name="Open no board")

        with it("should write the scenario at the end of the file, no blank line after it"):
            expect(self.project.shared).to(equal(f'{FILES[SHARED_FILE]}\n\n@shared_stories.scenario("Open Any Board", "Open no board")\ndef _(s):\n    pass\n'))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()


# Issue #231: Python had passed a story's rename its shared story file never took, so the removal of its scenario waited
# for a declaration that stood under the old name, with every later change behind it.
with description("a shared story file left naming a story by its old name, the story's rename passed") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        self.left = {**RENAMED_FILES, SHARED_FILE: TWO_STORIES[SHARED_FILE]}

    with context("that graph.synch finds"):
        with before.all:
            self.project = BoardsProject(self.left, (STORY_RENAMED,), python_passed=1)
            self.failures = self.project.synch()

        with it("should name the story by its new name in each of its scenarios' decorators"):
            expect(self.project.shared).to(equal(RENAMED_FILES[SHARED_FILE]))

        with it("should leave no format waiting"):
            expect(self.failures).to(equal([]))

    with context("beside a story's own story test whose header names another epic"):
        with before.all:
            beside = {"story_tests/show-boards/open-boards/close-any-board/close_any_board_story.test.py": '# Epic: Draw Boards\n\nwith story("Close Any Board"):\n    with scenario("Close a board"):\n        pass\n'}
            self.project = BoardsProject({**self.left, **beside}, (STORY_RENAMED,), python_passed=1)
            self.project.synch()

        with it("should name the story by its new name once synched"):
            expect(self.project.shared).to(equal(RENAMED_FILES[SHARED_FILE]))

    with context("that the graph read before the file was put back with the old name"):
        with before.all:
            self.project = BoardsProject(RENAMED_FILES, (STORY_RENAMED,), python_passed=1)
            (self.project.root / SHARED_FILE).write_text(TWO_STORIES[SHARED_FILE], encoding="utf-8")
            self.project.synch()

        with it("should name the story by its new name once synched"):
            expect(self.project.shared).to(equal(RENAMED_FILES[SHARED_FILE]))

    with context("with the removal of its scenario waiting in Python"):
        with before.all:
            removed = {**self.left, SCENARIOS_FILE: "# Sub-epic: Open Boards\n\n## Story: Open Every Board\n\n## Story: Close Any Board\n\n#### Scenario: Close a board\n\n*When* the Person closes the board\n"}
            self.project = BoardsProject(removed, (STORY_RENAMED, scenario_removed()), python_passed=1)
            self.failures = self.project.synch()

        with it("should take the scenario's function out"):
            expect(self.project.scenarios).to(equal(['"Close Any Board", "Close a board"']))

        with it("should leave no format waiting"):
            expect(self.failures).to(equal([]))

    with context("with a scenario added to the story before any synch"):
        with before.all:
            self.project = BoardsProject(self.left, (STORY_RENAMED,), python_passed=1)
            self.project.call_from_chat("story.new_scenario", file=SCENARIOS_FILE, read_path=RENAMED_STORY, name="Open no board")
            self.failed = self.project.python_failure
            self.failures = self.project.synch()

        with it("should wait, naming the file and the old name it still writes"):
            expect(self.failed).to(contain(f"{SHARED_FILE} still names {RENAMED_STORY} as Open Any Board"))

        with it("should write the new name, then the scenario, once synched"):
            expect(self.project.scenarios).to(equal(['"Open Every Board", "Open a board"', '"Open Every Board", "Open no board"', '"Close Any Board", "Close a board"']))

        with it("should leave no format waiting"):
            expect(self.failures).to(equal([]))

    with context("that another story of the map has since been given"):
        with before.all:
            taken = {**self.left, MAP_FILE: f"{self.left[MAP_FILE]}### (S) Person --> Open Any Board\n"}
            self.project = BoardsProject(taken, (STORY_RENAMED,), python_passed=1)
            self.failures = self.project.synch()

        with it("should leave the file naming that story"):
            expect(self.project.shared).to(equal(TWO_STORIES[SHARED_FILE]))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()


with description("the removal of a scenario its shared story file declares at no path of it") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        files = {**RENAMED_FILES, SCENARIOS_FILE: "# Sub-epic: Open Boards\n\n## Story: Open Every Board\n", SHARED_FILE: f'shared_stories = SharedStories("Open Boards")\n{OTHER_SCENARIO}'}
        self.project = BoardsProject(files, (scenario_removed(),), python_passed=1)
        self.failures = self.project.synch()

    with it("should wait in Python, naming the story test and the path it looked for, not the scenarios file"):
        expect(self.failures).to(equal([f"python could not write change 2 (remove on {RENAMED_STORY}/open-a-board) to {SHARED_FILE}: {SHARED_FILE} declares no Scenario at {RENAMED_STORY}/open-a-board, so there is no declaration there to take out"]))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
