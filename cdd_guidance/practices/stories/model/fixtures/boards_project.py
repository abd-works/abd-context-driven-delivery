"""A throwaway project whose story tests are a shared story file, its tools called as a chat calls them: each edit is
answered, then written in the other formats before the call returns, as the cdd server writes them after its answer."""

from __future__ import annotations

import json
import shutil
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.change_log import CHANGE_LOG_FILE_NAME, NodeChange
from harness.graph.removal_places import RemovalPlaces
from harness.graph.persistent_node import PersistentNode
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER, WritesAfterAnswer
from harness.installation.data_class import data_of
from harness.mcp.mcp_server import McpHost, ProjectToolsets
from space.session.spec_support.throwaway_project import ThrowawayProject

TOOLSETS = (
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Epic",
    "cdd_guidance.practices.stories.model.story_map:Story",
    "cdd_guidance.practices.stories.model.story_map:Scenario",
    "cdd_guidance.practices.stories.model.story_map:Step",
    "cdd_guidance.practices.stories.model.story_map:Example",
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
STORIES_MODULE = "cdd_guidance.practices.stories.model.story_map"
STORY_RENAMED = NodeChange(f"{STORIES_MODULE}.Story", STORY, MAP_FILE, "rename", {"name": "Open Every Board"}, position=1, node_name="Open Any Board", practice="stories")


def scenario_removed(shared_file: str = SHARED_FILE) -> NodeChange:
    """The removal of Open Every Board's scenario from its scenarios file, which kept it declared in shared_file."""
    return NodeChange(f"{STORIES_MODULE}.Scenario", f"{RENAMED_STORY}/open-a-board", SCENARIOS_FILE, "remove", position=2, node_name="Open a board", practice="stories", written_at=RemovalPlaces(code={"python": [shared_file]}))


def server_tier(wiring: str, left_out: str = "", shared: str = "open-boards") -> str:
    """A server tier's spec file replaying shared, its WIRING list and LEFT_OUT reasons written as given."""
    return (
        '"""Open Boards at the server tier."""\n\nfrom space.kanban.session_board_tiers import ServerTier\n'
        f"from space.kanban.story_test import load_shared, replay\n\nLEFT_OUT = {{\n{left_out}}}\n\nWIRING = [\n{wiring}]\n\n"
        f'globals().update(replay(load_shared(__file__, "{shared}"), ServerTier(), LEFT_OUT, only=WIRING))\n'
    )


class BoardsProject:
    """A throwaway project holding files, the board map, Open Any Board's scenarios and its shared story file unless
    given, and the changes its session's Change Log keeps, which markdown has written and Python has written up to
    python_passed, whose tools run on a ProjectToolsets as the cdd server answers a chat. shown_first is the file the
    first call after the start names, whose nodes alone are read before the Change Log is replayed; toolsets those the
    server starts with besides the story map's."""

    def __init__(self, files: dict[str, str] = FILES, changes: tuple[NodeChange, ...] = (), python_passed: int = 0, shown_first: str = SCENARIOS_FILE, toolsets: tuple[str, ...] = ()) -> None:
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
        self._toolsets = (*TOOLSETS, *toolsets)
        self._started(shown_first, create=True)

    def _started(self, shown_first: str, create: bool = False) -> None:
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(text) for text in self._toolsets])
        self.server.invoke("sessions.switch", {"name": "boards", "create": create})
        self.server.invoke("story-map.show", {"file": shown_first})

    def started_again_after(self, edits: list[tuple[str, dict]], by_hand: Callable[[Path], None] = lambda root: None) -> BoardsProject:
        """The project as a server that starts finds it, its first call showing the story map alone: the files and the
        Change Log as another server left them, each of edits, a tool and its arguments, written in its own format and
        waiting for every other, as a format that could not be written leaves it, and as by_hand, given the project's
        folder, then changed them."""
        unwritten = patch.object(PersistentNode, "_written_before_the_answer", lambda self, change, call: None)
        undrawn = patch.object(WritesAfterAnswer, "add", lambda self, drawn: None)
        with unwritten, undrawn:
            for tool, arguments in edits:
                self.call_from_chat(tool, **arguments)
        again = object.__new__(BoardsProject)
        again.root, again._toolsets = ThrowawayProject().root, self._toolsets
        shutil.copytree(self.root, again.root, dirs_exist_ok=True)
        by_hand(again.root)
        again._started(MAP_FILE)
        return again

    @property
    def sources(self) -> dict[str, str]:
        """Each file of the project but its session's, by its path from the project."""
        files = [file for file in self.root.rglob("*") if file.is_file() and not {".sessions", ".git"} & set(file.relative_to(self.root).parts)]
        return {file.relative_to(self.root).as_posix(): file.read_text(encoding="utf-8") for file in files}

    def call_from_chat(self, tool: str, **arguments):
        """tool called as an agent in a chat calls it: answered while the call is being answered, and its writes in the
        other formats made after its answer, before this returns."""
        # A batch answers each of its edits through the host answering it.
        call = ToolCall(arguments, self.root, ToolRequest(tool=tool, mcp_host=SimpleNamespace(checkout_toolsets=self.server), answers_a_chat=True))
        with CALLS_BEING_ANSWERED.answering(call):
            answered = self.server.answer(tool, call)
            answer = json.loads(json.dumps(answered, default=data_of))
            # What the cdd server sends the chat in the answer's place (``McpHost.answer_for_chat``).
            self.sent = json.loads(json.dumps(answered.for_chat(call), default=data_of)) if hasattr(answered, "for_chat") else answer
        WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()
        return answer

    def sent_to_chat(self, tool: str, **arguments: object) -> dict:
        """What the cdd server sends a chat's agent that calls tool (``McpHost.answer_for_chat``), its answer read into
        JSON as the server reads it, and its writes in the other formats made after its answer, before this returns."""
        host = McpHost(self.server)
        call = ToolCall(dict(arguments), self.root, ToolRequest(tool=tool, mcp_host=host, answers_a_chat=True))
        try:
            return json.loads(json.dumps(host.answer_for_chat(call, None), default=data_of))
        finally:
            WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()

    def text_of(self, file: str) -> str:
        return (self.root / file).read_text(encoding="utf-8")

    @property
    def shared(self) -> str:
        return self.text_of(SHARED_FILE)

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
        return self.failure_of("python")

    def failure_of(self, format: str) -> str:
        return ToolCall({}, self.root).session.graph.changes.failure_of(format)

    @property
    def changes(self) -> tuple[NodeChange, ...]:
        """Every change its session's Change Log keeps, in the order made."""
        return tuple(ToolCall({}, self.root).session.graph.changes.after(0))

    def synch(self) -> list[str]:
        """Synch the formats from a chat; the failure of each format still waiting after it."""
        return [each["failure"] for each in self.call_from_chat("graph.synch")["waiting"]]
