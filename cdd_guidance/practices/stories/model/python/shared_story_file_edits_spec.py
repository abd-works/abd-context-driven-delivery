"""A scenario's steps edited from a chat through the Stories tools, its story test a shared story file: each step added,
moved or removed is written in the file as a function under its decorator, after the tool has answered the chat, as
the cdd server writes every format but the scenarios file once a chat's call is answered (theme 6: a step put in or
moved in a shared story file was refused, and a step's function was read as no step, so a removal or a rename wrote
nothing there; a move or a removal made from a chat wrote nothing in any story test, as the node written after the
answer did not have the blocks the edit found before it)."""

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
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER  # noqa: E402
from harness.installation.data_class import data_of  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject  # noqa: E402

TOOLSETS = (
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Scenario",
    "cdd_guidance.practices.stories.model.story_map:Step",
    "space.session.sessions:Sessions",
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


class BoardsProject:
    """A throwaway project holding the board map, Open Any Board's scenarios and its shared story file, whose tools run
    on a ProjectToolsets as the cdd server answers a chat."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        for file, text in {".sessions/boards/session.json": json.dumps({"name": "boards"}), **FILES}.items():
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
    def python_failure(self) -> str:
        return ToolCall({}, self.root).session.graph.changes.failure_of("python")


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
