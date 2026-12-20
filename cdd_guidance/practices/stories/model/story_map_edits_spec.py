"""Story map edits through the story map's tools: what the Story UI editor and an agent do to a story map, each edit saved
in the map's own file and rendered to the formats chosen for its fidelity in the session.

Story: Refactor Story UI App To Web Domain Access
(story_tests/move-work-forward-from-chat-bar/integrate-practice-content-editor-apps-in-chat-bar/
integrate_practice_content_editor_apps_in_chat_bar_story.test.md)."""

import difflib
import gc
import json
import os
import shutil
import threading
import time
import weakref
from functools import cached_property
from unittest.mock import patch
from pathlib import Path

from expects import be_below_or_equal, be_false, be_true, contain, equal, expect, have_key, have_keys, have_length, match, raise_error
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.files_read_spec_support import files_read
from harness.graph.graph_build import GraphBuild
from harness.graph.graph_reads import GraphReads
from harness.graph.node_rename import NodeNotRenamable
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.opened_story_map import OpenedStoryMap, StoryMapEditRefused  # noqa: E402
from cdd_guidance.practices.stories.model.story_map import StoryMap, StoryNode, StoryNodeNotFound  # noqa: E402
from cdd_guidance.practices.stories.stories import Stories  # noqa: E402
from space.session import Sessions  # noqa: E402
from space.session.practices.practice_session_output import FormatNotOfferedError  # noqa: E402
from space.session.session_graph import IDLE_GRAPH_SECONDS, SessionGraph  # noqa: E402
from harness.guidance.practice_formats import RenderRequest  # noqa: E402
from harness.installation.data_class import data_of  # noqa: E402
from harness.markdown.format import Format  # noqa: E402
from harness.mcp.mcp_server import McpHost, ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject  # noqa: E402
from cdd_guidance.practices.stories.model.node_changes import FilesWritten
from cdd_guidance.practices.stories.model.name_facts import NameFacts  # noqa: E402
from cdd_guidance.practices.stories.model.graph_story_map import GraphStoryMap  # noqa: E402
from cdd_guidance.practices.stories.model.graph_reading import StoryLinks  # noqa: E402
from cdd_guidance.practices.stories.model.term_links import TermLinks  # noqa: E402
from cdd_guidance.practices.stories.model.story_tree import StepId  # noqa: E402
from harness.graph.rule_fixture import RuleFixture  # noqa: E402
from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap  # noqa: E402
from cdd_guidance.practices.stories.model.whiteboard.nodes import WhiteboardStoryMap  # noqa: E402
from harness.whiteboard import UnreadableBoard  # noqa: E402

TOOLSETS = (
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Epic",
    "cdd_guidance.practices.stories.model.story_map:Story",
    "cdd_guidance.practices.stories.model.story_map:Scenario",
    "cdd_guidance.practices.stories.model.story_map:Step",
    "cdd_guidance.practices.stories.model.story_map:Example",
    "cdd_guidance.practices.stories.model.story_map:Increment",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "space.session.sessions:Sessions",
    "harness.graph.graph:Graph",
)
# A snapshot of this repository's story map, its thin slice, and the chat bar's scenario file, taken before its stories
# were regrouped, so the edits below run on fixed text rather than on a story map that keeps changing.
STORIES = Path(__file__).resolve().parent / "fixtures" / "repository-story-map"
MAP_FILE = ".context/story-map.md"
# A story map named after its product, in a folder no fidelity of Stories declares.
MOVED_MAP_FILE = "docs/checkout-story-map.md"
THIN_SLICE_FILE = ".context/thin-slice.md"
CHAT_BAR_FOLDER = "move-work-forward-from-chat-bar/integrate-practice-content-editor-apps-in-chat-bar"
# The snapshot of the chat bar's scenarios file, kept under a short name: its path in story_tests, under this folder,
# is longer than Windows opens a file by.
CHAT_BAR_SCENARIOS = STORIES / "chat-bar-scenarios.md"
# The description under the chat bar epic in the snapshot of this repository's story map.
CHAT_BAR_EPIC_DESCRIPTION = 'The Chat Bar is the line above the chat prompt for the one session the chat works in, so where the board says ticket it says session (CDR `harness/chat-ui/.context/cdr/0001-stage-strip-band.md`). Acceptance tests are under `harness/chat-ui/pane/test/move-work-forward-from-chat-bar/`.'
SCENARIO_FILE = f"story_tests/{CHAT_BAR_FOLDER}/integrate_practice_content_editor_apps_in_chat_bar_story.test.md"
# The chat bar's scenarios file beside the snapshot of this repository's story map, in the folders of the epics that
# hold its stories there, so its stories are the map's by their path.
SNAPSHOT_SCENARIO_FILE = "story_tests/move-work-forward-from-chat-bar/work-fidelity-outputs-in-chat-bar/integrate-practice-content-editor-apps-in-chat-bar/integrate_practice_content_editor_apps_in_chat_bar_story.test.md"
# The chat bar's scenarios file shared by two stories, each linking a domain term and an example table above them, one
# term and one table linked by both, under a Background both start from (card c2d6d17c39bf).
_SHARED_TERMS = "- ++[Side Panel](../../../harness/chat-ui/.context/domain-model.md#side-panel)++ — the pane beside the chat.\n"
_STORY_UI_TERM = "- ++[Story UI](../../../harness/chat-ui/.context/domain-model.md#story-ui)++ — the story editor app.\n"
_KANBAN_TERM = "- ++[Kanban](../../../harness/chat-ui/.context/domain-model.md#kanban)++ — the board app.\n"
_EDITOR_TABLE = "### editor panels\n\n| panel | app |\n| --- | --- |\n| story ui panel | Story UI |\n\n"
_PANEL_TABLE = "### panels\n\n| panel | width |\n| --- | --- |\n| wide panel | 400 |\n\n"
_BACKGROUND = "### Background\n\n*Given* the Person works in a chat with the chat bar\n\n"
_STORY_UI_SECTION = f"## Story: Open Story UI Side Panel From Chat Bar\n\n#### Scenario: Press opens the editor\n\n*When* the Person presses the [story ui panel](#{CHAT_BAR_FOLDER}/story-ui-panel) in the [wide panel](#{CHAT_BAR_FOLDER}/wide-panel)\n*Then* the ++[Story UI](../../../harness/chat-ui/.context/domain-model.md#story-ui)++ opens beside the ++[Side Panel](../../../harness/chat-ui/.context/domain-model.md#side-panel)++\n\n"
_KANBAN_SECTION = f"## Story: Open Kanban Side Panel From Chat Bar\n\n#### Scenario: Press opens the board\n\n*When* the Person presses the [wide panel](#{CHAT_BAR_FOLDER}/wide-panel)\n*Then* the ++[Kanban](../../../harness/chat-ui/.context/domain-model.md#kanban)++ opens beside the ++[Side Panel](../../../harness/chat-ui/.context/domain-model.md#side-panel)++\n"
_SHARED_HEAD = "# Sub-epic: Integrate Practice Content Editor Apps In Chat Bar\n\n### Domain terms\n\n"
SHARED_SCENARIOS = _SHARED_HEAD + _SHARED_TERMS + _STORY_UI_TERM + _KANBAN_TERM + "\n## Examples\n\n" + _EDITOR_TABLE + _PANEL_TABLE + _BACKGROUND + _STORY_UI_SECTION + _KANBAN_SECTION
SHARED_SCENARIOS_LEFT = _SHARED_HEAD + _SHARED_TERMS + _KANBAN_TERM + "\n## Examples\n\n" + _PANEL_TABLE + _BACKGROUND + _KANBAN_SECTION
SHARED_STORY_OWN_FILE = (
    "## Story: Open Story UI Side Panel From Chat Bar\n\n### Domain terms\n\n" + _SHARED_TERMS + _STORY_UI_TERM + "\n"
    + "### Examples\n\n" + _EDITOR_TABLE.replace("### ", "#### ") + _PANEL_TABLE.replace("### ", "#### ") + _BACKGROUND
    + "#### Scenario: Press opens the editor\n\n*When* the Person presses the [story ui panel](#deploy-story-ui-app/open-story-ui-side-panel-from-chat-bar/story-ui-panel) in the [wide panel](#deploy-story-ui-app/open-story-ui-side-panel-from-chat-bar/wide-panel)\n*Then* the ++[Story UI](../../../harness/chat-ui/.context/domain-model.md#story-ui)++ opens beside the ++[Side Panel](../../../harness/chat-ui/.context/domain-model.md#side-panel)++\n"
)
# Another scenarios file in the same sub-epic's folder, holding its heading alone, that a story's scenarios move into
# (card df1025fcc70a).
JOINED_SCENARIOS_FILE = f"story_tests/{CHAT_BAR_FOLDER}/open_side_panels_story.test.md"
_JOINED_HEAD = "# Sub-epic: Integrate Practice Content Editor Apps In Chat Bar\n"
# What a person wrote in that shared file that no story of it links: a note on the sub-epic, a term and an examples
# table; and a Background below its stories, which none of them starts from (card b49f00b5b0f2).
_NOTE_LEFT = "> Evidence for this sub-epic: the Chat Bar's own notes.\n"
_TERM_LEFT = "- ++dock++ — where a side panel sits.\n"
_TABLE_LEFT = "### docks\n\n| dock | side |\n| --- | --- |\n| left dock | left |\n\n"
_BACKGROUND_LEFT = "## Background: Docked\n\n*Given* the chat is docked\n"
_SCENARIOS_WITH_TEXT_LEFT = SHARED_SCENARIOS.replace("### Domain terms", _NOTE_LEFT + "\n### Domain terms").replace(_KANBAN_TERM, _KANBAN_TERM + _TERM_LEFT, 1).replace(_BACKGROUND, _TABLE_LEFT + _BACKGROUND)


def _loading_shared(stem: str) -> str:
    """A story test that loads the shared stories of stem, and quotes the chat bar's sub-epic in a step."""
    return f'from space.kanban.story_test import load_shared\n\nSHARED = load_shared(__file__, "{stem}")\nSTEP = "integrate-practice-content-editor-apps-in-chat-bar"\n'


# The chat bar's story test in Python shared by the same two stories, each written as its own block (card c2d6d17c39bf).
SHARED_STORY_TEST_FILE = f"story_tests/{CHAT_BAR_FOLDER}/integrate_practice_content_editor_apps_in_chat_bar_story.test.py"
_SHARED_STORY_TEST_HEAD = "# Sub-epic: Integrate Practice Content Editor Apps In Chat Bar\nfrom story_test import scenario, story, when\n\n"
_STORY_UI_BLOCK = '# Story: Open Story UI Side Panel From Chat Bar\nwith story("Open Story UI Side Panel From Chat Bar"):\n    with scenario("Press opens the editor"):\n        with when("the Person presses the story ui panel"):\n            pass\n'
_KANBAN_BLOCK = '# Story: Open Kanban Side Panel From Chat Bar\nwith story("Open Kanban Side Panel From Chat Bar"):\n    with scenario("Press opens the board"):\n        with when("the Person presses the wide panel"):\n            pass\n'
SHARED_STORY_TEST = _SHARED_STORY_TEST_HEAD + _STORY_UI_BLOCK + "\n" + _KANBAN_BLOCK
# The line a story test writes naming the scenarios file it is named for, and that story test once the file's last story
# moved into the other scenarios file of the sub-epic, named for it (card df1025fcc70a).
_SCENARIOS_NAMED = f'"""Scenarios: {Path(SCENARIO_FILE).name}."""\n'
JOINED_STORY_TEST_FILE = f"story_tests/{CHAT_BAR_FOLDER}/open_side_panels_story.test.py"
# The same two stories' story test in a brace language, its step library imported by a path relative to it.
def _brace_story_test(library: str) -> tuple[str, str, str]:
    """The head, the Story UI story's block and the Kanban story's block of the shared story test importing library."""
    head = f'import {{ scenario, story }} from "{library}";\n\n'
    blocks = tuple(f'/**\n * Story: {story}\n */\nstory("{story}", () => {{\n  scenario("{scenario}", ({{ when }}) => {{\n    when("{step}", () => {{\n    }});\n  }});\n}});\n' for story, scenario, step in (("Open Story UI Side Panel From Chat Bar", "Press opens the editor", "the Person presses the story ui panel"), ("Open Kanban Side Panel From Chat Bar", "Press opens the board", "the Person presses the wide panel")))
    return head, *blocks


# Where the sub-epic's scenarios file is once the sub-epic is renamed Open Editor Apps In Chat Bar: a rename is a move.
STORY_TEST_FILE = f"story_tests/{CHAT_BAR_FOLDER}/open-story-ui-side-panel-from-chat-bar/open_story_ui_side_panel_from_chat_bar_story.test.py"
STORY_TEST = """from story_test import given, scenario, story

# Story: Open Story UI Side Panel From Chat Bar
with story("Open Story UI Side Panel From Chat Bar"):
    with scenario("the editor opens beside the chat"):
        with given("a story map"):
            pass
"""
# The same story's story test calling the scenario its scenarios file names, which heads the story at its call.
# The board's story test in TypeScript, a Playwright spec of the sub-epic's story, importing the shared story test steps.
BOARD_STORY_TEST_FILE = f"story_tests/{CHAT_BAR_FOLDER}/open-story-ui-side-panel-from-chat-bar/open-story-ui-side-panel-from-chat-bar.story.ui.spec.ts"
BOARD_STORY_TEST = 'import { story } from "../../../story-test";\n\nstory("Open Story UI Side Panel From Chat Bar", () => {});\n'
# A screenshot a walk of the story keeps beside its story tests, a file no format or language of Stories reads.
WALK_SCREENSHOT_FILE = f"story_tests/{CHAT_BAR_FOLDER}/open-story-ui-side-panel-from-chat-bar/walks/press/1-given-chat-bar.png"
WALK_SCREENSHOT = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR walk screenshot"
HEADED_STORY_TEST = 'from story_test import scenario, story, when\n\n# Story: Open Story UI Side Panel From Chat Bar\nwith story("Open Story UI Side Panel From Chat Bar"):\n    with scenario("Press opens the editor"):\n        with when("the Person presses the side panel button"):\n            pass\n'
# Where a story's first scenario starts its scenarios file: in the story's own folder, named for the story.
FIRST_SCENARIOS_FILE = f"story_tests/{CHAT_BAR_FOLDER}/open-story-ui-side-panel-from-chat-bar/open_story_ui_side_panel_from_chat_bar_story.test.md"
# The same story's scenarios file left in the folder of a sub-epic the map does not hold, as a move on the map leaves it.
ASTRAY_SCENARIOS_FILE = "story_tests/move-work-forward-from-chat-bar/open-apps-in-chat-bar/open_story_ui_side_panel_from_chat_bar_story.test.md"
# A story name long enough that its story test path passes 260 characters with the checkout's folder before it.
LONG_STORY_NAME = "Refactor Every Action Of Every Practice To Change Its Model Only Through The Node Tools Of Its Fidelity"
NAMED_EXAMPLES_FILE = f"story_tests/{CHAT_BAR_FOLDER}/press_story_ui_story.test.md"
# A scenario whose example rows are named by their example column.
NAMED_EXAMPLES = """# Sub-epic: Integrate Practice Content Editor Apps In Chat Bar

## Story: Open Story UI Side Panel From Chat Bar

#### Scenario Outline: A press on the Story UI editor readies it by its status

*Given* the app status row reads Story UI ${status row reads}
*When* the Person opens the Story UI editor from the app status row
*Then* the side panel shows the Story UI editor

##### Examples

| example | status row reads |
| --- | --- |
| not installed | not installed |
| not running | not running |
| running | running :8778 |
"""
# The same outline with its Examples heading as high as its own, as 37 of this repository's scenarios files write it,
# each example named by its place in the table.
LEVEL_EXAMPLES = NAMED_EXAMPLES.replace("##### Examples", "#### Examples").replace(
    "| example | status row reads |\n| --- | --- |\n| not installed | not installed |\n| not running | not running |\n| running | running :8778 |\n",
    "| status row reads | shown |\n| --- | --- |\n| not installed | install button |\n| not running | start button |\n| running :8778 | the editor |\n",
)
# A scenario that holds only a Given and the But that continues it, as chat fix's red icon scenario did.
GIVEN_BUT_FILE = f"story_tests/{CHAT_BAR_FOLDER}/given_but_story.test.md"
GIVEN_BUT = """# Sub-epic: Integrate Practice Content Editor Apps In Chat Bar

## Story: Open Story UI Side Panel From Chat Bar

#### Scenario: Show a failure nobody sent to be fixed as a red icon

*Given* a call failed in this chat
*But* nobody sent it to be fixed
"""
DRAWIO_FILE = ".context/story-map.drawio"
SESSION_FILE = ".sessions/checkout-flow/session.json"
# The checkout-flow story map, as the chat bar scenarios name its stories.
HAND_WRITTEN_MAP = """# (E) Move Work Forward From Chat Bar
## (E) Integrate Practice Content Editor Apps In Chat Bar
### (S) Person --> Open Story UI Side Panel From Chat Bar
### (S) Person --> Open Kanban Side Panel From Chat Bar
### (S) Person --> Trace Story Through Artifacts
"""
# The idea file of the checkout-flow session, whose Story: headings link the stories its ticket covers.
IDEA_FILE = ".sessions/checkout-flow/checkout-flow.md"
# The checkout-flow story map with a blank line between its headings, which no format writes.
SPACED_MAP = """# (E) Move Work Forward From Chat Bar

## (E) Integrate Practice Content Editor Apps In Chat Bar

### (S) Person --> Open Story UI Side Panel From Chat Bar

### (S) Person --> Open Kanban Side Panel From Chat Bar

### (S) Person --> Trace Story Through Artifacts
"""
# The spaced checkout-flow story map with two sub-epics of one name after its first, as the Story UI adds them.
TWIN_SUB_EPICS_MAP = SPACED_MAP + """
## (E) ew

## (E) ew
"""
# The spaced checkout-flow story map with its last story written twice.
TWIN_STORIES_MAP = SPACED_MAP + """
### (S) Person --> Trace Story Through Artifacts
"""
# A thin slice of the checkout-flow story map, laid out as this repository's thin slice is.
THIN_SLICE = """# Thin slicing

## Increments

### Increment 0: Built Today

**Outcome:** the chat bar opens the board beside the chat.

**Stories in this increment:**

- *Open Kanban Side Panel From Chat Bar*

### Increment 1: Integrate Practice Content Editor Apps

**Outcome:** the board and the chat bar open the Story UI editor.

**Slicing notes:** the editor apps come before tracing.

**Stories in this increment:**

- *Open Story UI Side Panel From Chat Bar*

### Increment 2: Maybe Later

**Stories in this increment:**

- *Trace Story Through Artifacts*
"""


def _laid_out(text: str) -> str:
    """text as the markdown format writes a story map, so saving it changes nothing but an edit."""
    stories = Stories()
    model = stories.formats.parse(Format("markdown"), text)
    return stories.formats.render(RenderRequest(Format("markdown"), model)).content


def _changed(before: str, after: str) -> tuple[list[str], list[str]]:
    """The lines before had that after has not, and the lines after has that before had not."""
    diff = list(difflib.unified_diff(before.splitlines(), after.splitlines(), lineterm="", n=0))
    removed = [line[1:] for line in diff if line.startswith("-") and not line.startswith("---")]
    added = [line[1:] for line in diff if line.startswith("+") and not line.startswith("+++")]
    return removed, added


LISTED_EPICS_MAP = (
    "# (E) Sell Books\n"
    "## (E) Pay\n"
    "### (S) Shopper --> Pay By Card\n"
    "## (E) Fill Cart\n"
    "### (S) Shopper --> Add Book\n"
    "## (E) Gift Wrap\n"
    "### (S) Shopper --> Wrap Book\n"
)


class StoryMapProject:
    """A throwaway project holding the checkout-flow session and its story map, whose story map tools run on an
    ProjectToolsets, as the Story UI's server reaches them."""

    # The one project the contexts that write share: made once per file and put back to its first files for each.
    _shared: "StoryMapProject | None" = None

    @classmethod
    def fresh(cls, map_text: str = "") -> "StoryMapProject":
        """The file's shared project, holding only the files it was made with and the story map map_text: starting a
        server and reading a new project's graph whole for every context took most of this spec's time."""
        if cls._shared is None:
            cls._shared = cls(map_text)
        else:
            cls._shared.put_back(map_text)
        return cls._shared

    def __init__(self, map_text: str = "") -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / "checkout-flow"
        session.mkdir(parents=True)
        (session / "session.json").write_text(json.dumps({"name": "checkout-flow"}), encoding="utf-8")
        (self.root / ".context").mkdir()
        self.map.write_text(map_text or _laid_out(HAND_WRITTEN_MAP), encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(text) for text in TOOLSETS])
        # The Story UI works in the session open in the project, as the board's server reaches the cdd server.
        self.call("sessions.switch", name="checkout-flow", create=True)
        self._first_files = self._files()

    def _files(self) -> dict[Path, bytes]:
        """Every file of the project a context may write, and what it holds: all but git's and the session's own
        graph and log, which the server keeps true to the files itself."""
        kept = {}
        for path in self.root.rglob("*"):
            relative = path.relative_to(self.root).parts
            if path.is_file() and relative[0] != ".git" and path.name not in ("graph.json", "session.log"):
                kept[path] = path.read_bytes()
        return kept

    def put_back(self, map_text: str = "") -> None:
        """Put the project back as it was made, with the story map map_text: each file a context added goes, with the
        folders left empty, and each file it changed is written as it was."""
        written = sorted(set(self._files()) - set(self._first_files))
        for path in written:
            path.unlink()
        # The graph keeps the text of each file a context wrote: told it is gone, a later context may write it anew.
        texts = ToolCall({}, self.root).session.graph.file_texts
        for path in written:
            texts.of(path)
        for folder in sorted((path for path in self.root.rglob("*") if path.is_dir()), key=lambda path: len(path.parts), reverse=True):
            if folder.parts[len(self.root.parts)] != ".git" and not any(folder.iterdir()):
                folder.rmdir()
        for path, held in self._first_files.items():
            if not path.exists() or path.read_bytes() != held:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(held)
                written.append(path)
        self.map.write_text(map_text or _laid_out(HAND_WRITTEN_MAP), encoding="utf-8")
        # The change log went with the files: the graph looks at it before the refresh, which else works by the old one.
        ToolCall({}, self.root).session.graph.changes.after(0)
        self.refreshed([*written, self.map])

    def refreshed(self, paths: list[Path]) -> None:
        """Have the session's graph read again the files at paths, written here by hand, as an agent's refresh asks: a
        loaded graph reads a file only when it loads or when a refresh asks it to."""
        ToolCall({}, self.root).session.session_graph.read_again(paths)

    @property
    def map(self) -> Path:
        return self.root / MAP_FILE

    @property
    def drawio(self) -> Path:
        return self.root / DRAWIO_FILE

    def copy(self, source: Path, file: str) -> str:
        """source copied into the project at file; answers its text."""
        target = self.root / file
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        self.refreshed([target])
        return target.read_text(encoding="utf-8")

    def write(self, file: str, text: str) -> None:
        target = self.root / file
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        self.refreshed([target])

    def text(self, file: str) -> str:
        return (self.root / file).read_text(encoding="utf-8")

    def call(self, tool: str, **arguments):
        return json.loads(json.dumps(self.server.invoke(tool, arguments), default=data_of))

    def call_from_story_ui(self, tool: str, **arguments):
        """tool called as the Story UI calls it through the board's server: a call that answers no chat."""
        return self._answered(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool)))

    def call_from_chat(self, tool: str, **arguments):
        """tool called as an agent in a chat calls it, as the cdd server answers a chat's call."""
        return self._answered(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool, answers_a_chat=True)))

    def batch_from_chat(self, edits: list[dict]):
        """edits made in one graph.batch, as an agent in a chat calls it: the cdd server answers each edit of it."""
        return self._answered("graph.batch", ToolCall({"edits": edits}, self.root, ToolRequest(tool="graph.batch", mcp_host=McpHost(self.server), answers_a_chat=True)))

    def _answered(self, tool: str, call: ToolCall):
        """call answered as the cdd server answers it, the call being answered while it runs, and the writes put off
        until after its answer made before it returns, so the next context finds every file written."""
        with CALLS_BEING_ANSWERED.answering(call):
            answer = json.loads(json.dumps(self.server.answer(tool, call), default=data_of))
        WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()
        return answer

    def choose(self, format: str, is_chosen: bool) -> dict:
        return self.call("fidelity-session-output.choose_format", session=SESSION_FILE, practice="stories", fidelity="story_map", format=format, is_chosen=is_chosen)

    def story_at(self, story_map: dict, name: str) -> dict:
        """The story called name, wherever it sits on story_map."""
        epics = list(story_map["epics"])
        while epics:
            epic = epics.pop()
            found = next((story for story in epic["stories"] if story["name"] == name), None)
            if found is not None:
                return found
            epics.extend(epic["epics"])
        raise LookupError(name)

    def named(self, name: str, file: str = MAP_FILE) -> dict:
        """What a tool names the part called name by, on the map the tools show of file: its file and its path."""
        return _subject(_part_named(self.call("story-map.show", file=file), name))

    def story_names(self, story_map: dict) -> list[str]:
        return [story["name"] for epic in story_map["epics"] for sub in epic["epics"] for story in sub["stories"]]




class ReadOnlyProject:
    """The checkout-flow project for the examples whose tool calls change no file, because they only read or are
    refused: made once, and its map shown once, for every context that reads it."""

    @cached_property
    def project(self) -> StoryMapProject:
        return StoryMapProject()

    @cached_property
    def shown(self) -> dict:
        """story-map.md as the tools show it."""
        return self.project.call("story-map.show", file=MAP_FILE)


def _sliced_project() -> StoryMapProject:
    """A project holding the checkout-flow story map and its thin slice beside it."""
    project = StoryMapProject.fresh()
    project.write(THIN_SLICE_FILE, THIN_SLICE)
    return project


def _project_with_board(board: str) -> StoryMapProject:
    """A project holding the checkout-flow story map, its whiteboard chosen and holding the text board."""
    project = StoryMapProject.fresh()
    project.choose("claude_artifact", True)
    project.write(".context/story-map.whiteboard", board)
    graph = ToolCall({}, project.root).session.graph
    graph.render_stamps.stamp(project.root / ".context/story-map.whiteboard", board)
    for chosen in (each for each in graph.active_fidelity_formats if each.format == "claude_artifact"):
        graph.changes.passed(chosen, graph.changes.last_position)
    return project


def _snapshot_project() -> StoryMapProject:
    """A project holding the snapshot of this repository's story map and its thin slice; written and sliced keep the
    two files as they were copied."""
    project = StoryMapProject.fresh()
    project.copy(STORIES / "story-map.md", MAP_FILE)
    project.copy(STORIES / "thin-slice.md", THIN_SLICE_FILE)
    project.written, project.sliced = project.text(MAP_FILE), project.text(THIN_SLICE_FILE)
    return project


def _scenarios_snapshot_project() -> StoryMapProject:
    """The snapshot project with the chat bar's scenarios file beside it; scenarios_given keeps that file as it was
    copied."""
    project = _snapshot_project()
    project.copy(CHAT_BAR_SCENARIOS, SNAPSHOT_SCENARIO_FILE)
    project.scenarios_given = project.text(SNAPSHOT_SCENARIO_FILE)
    return project


def _scenario_project() -> tuple[StoryMapProject, str, dict, dict]:
    """A project holding the chat bar's scenario file: the project, the file as written, the map shown from it, and its
    Refactor Story UI App To Web Domain Access story."""
    project = StoryMapProject.fresh()
    project.copy(CHAT_BAR_SCENARIOS, SCENARIO_FILE)
    shown = project.call("story-map.show", file=SCENARIO_FILE)
    return project, project.text(SCENARIO_FILE), shown, project.story_at(shown, "Refactor Story UI App To Web Domain Access")


def _named_examples_project(text: str = NAMED_EXAMPLES) -> tuple[StoryMapProject, dict]:
    """A project holding a scenario file whose examples are named, written as text: the project and its scenario as
    shown."""
    project = StoryMapProject.fresh()
    project.write(NAMED_EXAMPLES_FILE, text)
    shown = project.call("story-map.show", file=NAMED_EXAMPLES_FILE)
    return project, project.story_at(shown, "Open Story UI Side Panel From Chat Bar")["scenarios"][0]


class ReadBesideAnEdit:
    """Another call reading file of project again in this process, as the thread that reads what a restart found changed
    does, its nodes dropped and not read again until it is let go. ``dropped_or_waiting`` starts it and answers once it
    has dropped the nodes, or waits for the graph's reads an edit holds; ``let_go_once_waited_for`` lets it read on once
    another call waits for those reads, or after a moment, since a call that does not wait has read by then."""

    def __init__(self, project: StoryMapProject, file: str) -> None:
        self._graph = ToolCall({}, project.root).session.graph
        self._file = str(project.root / file)
        self._reading: threading.Thread | None = None
        self._came, self._asked, self._let_go = threading.Event(), threading.Event(), threading.Event()
        build, changing = self._graph.build, self._graph.reads.changing
        read_again, waited_for = build._read_again, changing._waited_for_holder

        def held_once_dropped(files, changed, *rest):
            self._came.set()
            self._let_go.wait(10)
            return read_again(files, changed, *rest)

        def waiting():
            (self._came if threading.current_thread() is self._reading else self._asked).set()
            return waited_for()

        self._patches = [patch.object(build, "_read_again", held_once_dropped), patch.object(changing, "_waited_for_holder", waiting)]

    def __enter__(self) -> "ReadBesideAnEdit":
        for each in self._patches:
            each.start()
        return self

    def __exit__(self, *_failure) -> None:
        self._let_go.set()
        if self._reading is not None:
            self._reading.join(30)
        for each in self._patches:
            each.stop()

    def dropped_or_waiting(self) -> None:
        # A file the last refresh read is read again only once the graph changed since.
        self._graph.build.changed()
        self._reading = threading.Thread(target=lambda: self._graph.reads.refresh([self._file], checks=False))
        self._reading.start()
        self._came.wait(10)

    def let_go_once_waited_for(self) -> None:
        def let_go() -> None:
            self._asked.wait(1)
            self._let_go.set()

        threading.Thread(target=let_go).start()


# The paths of the spaced map's top epic and the sub-epic under it that holds its stories.
_WORK_FORWARD = "move-work-forward-from-chat-bar"
_EDITOR_APPS = f"{_WORK_FORWARD}/integrate-practice-content-editor-apps-in-chat-bar"


# The ticket's headings that link the checkout-flow map's stories by path.
_LINKED_KANBAN = f"## Story: [Open Kanban Side Panel From Chat Bar](#{_EDITOR_APPS}/open-kanban-side-panel-from-chat-bar)"
_LINKED_STORY_UI = f"## Story: [Open Story UI Side Panel From Chat Bar](#{_EDITOR_APPS}/open-story-ui-side-panel-from-chat-bar)"


def _in_map(path: str) -> dict:
    """The part of the story map at path, as a scope sends it: its file and its path."""
    return {"file": MAP_FILE, "read_path": path}


def _subject(part: dict) -> dict:
    """What a tool names part by, as the tools sent it: its file and its path."""
    return {"file": part["file"], "read_path": part["read_path"]}


def _built_again(project: StoryMapProject) -> None:
    """Have the session's knowledge graph read again from nothing, as a full reload does: its saved graph let go, it is
    opened by names, every file of the project opened, and every rule run on them; the change log is kept."""
    graph = ToolCall({}, project.root).session.graph
    graph.reads.saving.wait_until_saved()
    graph.saved_file.path.unlink(missing_ok=True)
    folder = Path(graph.scope.folder)
    graph.reads.open_names(folder)
    graph.reads.open_files(sorted(path for path in folder.rglob("*") if path.is_file() and ".git" not in path.parts and ".sessions" not in path.parts))
    while graph.reads.run_rules_batch_not_yet_run():
        pass


def _name_facts(project: StoryMapProject) -> dict[tuple[str, str], dict]:
    """The facts the story map's rules read of each epic and story of the project's session graph, by its type and name."""
    stories = ToolCall({}, project.root).session.graph.practices.named("stories").reading.in_graph
    return {(node.type, node.name): {fact: node.data.get(fact) for fact in NameFacts("", "").facts} for kind in ("Epic", "SubEpic", "Story") for node in stories.nodes(kind)}


def _headings_and_counts(project: StoryMapProject) -> dict[tuple[str, str], tuple]:
    """The files each epic, story and scenario of the project's session graph is headed in, and how many children it
    counts, by its type and name."""
    stories = ToolCall({}, project.root).session.graph.practices.named("stories").reading.in_graph
    return {(node.type, node.name): (node.data.get("headed_in"), node.data.get("child_count")) for kind in ("Epic", "SubEpic", "Story", "Scenario") for node in stories.nodes(kind)}


def _part_named(story_map: dict, name: str) -> dict:
    """The epic, story, scenario, step, example or increment called name on story_map, as the tools sent it."""
    pending = [*story_map["epics"], *story_map["increments"]]
    while pending:
        part = pending.pop(0)
        if part["name"] == name:
            return part
        if part["type"] != "Increment":
            pending.extend(held for key in ("epics", "stories", "scenarios", "steps", "ands", "examples") for held in part.get(key, []))
    raise LookupError(name)


# The checkout-flow story map with a second epic, Pay For Orders, after it.
PAYING_MAP = HAND_WRITTEN_MAP + """# (E) Pay For Orders
## (E) Take Payment
### (S) Person --> Pay By Card
"""
# Scout-8 (ab8e96e3bb77): the small orders map kept from the tester's snapshot, with its thin slice and the scenarios
# file of its Take Orders sub-epic beside it.
# Two stories of one sub-epic, whose scenarios file gives the second a scenario the first's is renamed to the name of.
SHELF_MAP = "# (E) Sell Books\n## (E) Take Orders\n### (S) Customer --> Place Order\n### (S) Customer --> Cancel Order\n"
SHELF_SCENARIOS_FILE = "story_tests/sell-books/take-orders/take_orders_story.test.md"
SHELF_SCENARIOS = (
    "# Sub-epic: Take Orders\n\n## Story: Place Order\n\n#### Scenario: Kept\n\n*Given* a book on its shelf\n"
    "*When* the Customer places an order for the book\n*Then* the order holds one line\n\n"
    "## Story: Cancel Order\n\n#### Scenario: On its shelf\n\n*Given* a book on its shelf\n"
    "*When* the Customer cancels the order for the book\n*Then* the book is back on sale\n"
)
# The same two stories, each specified by an outline with its own Examples table, each naming a row one book.
SHELF_OUTLINES = (
    "# Sub-epic: Take Orders\n\n## Story: Place Order\n\n#### Scenario Outline: Kept\n\n*Given* <count> books on their shelf\n"
    "*When* the Customer places an order for them\n*Then* the order holds <count> lines\n\n#### Examples\n\n"
    "| scenario | count |\n| --- | --- |\n| one book | 1 |\n\n"
    "## Story: Cancel Order\n\n#### Scenario Outline: On its shelf\n\n*Given* <count> books on their shelf\n"
    "*When* the Customer cancels the order for them\n*Then* the books are back on sale\n\n#### Examples\n\n"
    "| scenario | count |\n| --- | --- |\n| one book | 3 |\n"
)
# The same two stories, the first given a scenario called as the second story's is once its story names it too.
SHELF_THREE_SCENARIOS = SHELF_SCENARIOS.replace("## Story: Cancel Order", "#### Scenario: Cancel Order/On its shelf\n\n*When* a book is put back\n*Then* it is on its shelf\n\n## Story: Cancel Order")
# The same two outlines, the rows of the first naming files in backticks, under a header that is a link.
SHELF_NAMING_FILES = SHELF_OUTLINES.replace("| scenario | count |\n| --- | --- |\n| one book | 1 |\n", (
    "| scenario | [cart](#cart) | named | said |\n| --- | --- | --- | --- |\n"
    "| one book | [its cart](#cart) | `.context/a.md` | the `@x` |\n| *two books* | empty | shelf.md | `gone` |\n"
), 1)
# The same two stories, the first keeping an Examples table its scenarios share, each with a story test in Python of
# its own, the first carrying the table's rows on its examples line (card d929f8c5fa3a).
SHELF_EXAMPLES_TABLE = "### Examples\n\n| book | price |\n| --- | --- |\n| Tiny Tales | 5 |\n\n"
SHELF_EXAMPLES = SHELF_SCENARIOS.replace("## Story: Place Order\n\n", "## Story: Place Order\n\n" + SHELF_EXAMPLES_TABLE, 1)
PLACE_ORDER_TEST_FILE = "story_tests/sell-books/take-orders/place-order/place_order_story.test.py"
PLACE_ORDER_TEST = (
    'from story_test import given, scenario, story\n\n# Story: Place Order\n'
    '# background-examples: {"Tiny Tales": {"book": "Tiny Tales", "price": "5"}}\n'
    'with story("Place Order"):\n    with scenario("Kept"):\n        with given("a book on its shelf"):\n            pass\n'
)
CANCEL_ORDER_TEST_FILE = "story_tests/sell-books/take-orders/cancel-order/cancel_order_story.test.py"
CANCEL_ORDER_TEST = (
    'from story_test import given, scenario, story\n\n# Story: Cancel Order\n'
    'with story("Cancel Order"):\n    with scenario("On its shelf"):\n        with given("a book on its shelf"):\n            pass\n'
)


def _shelf_examples_project() -> "StoryMapProject":
    """The shelf's two stories, the first keeping an Examples table, each with its story test in Python."""
    project = StoryMapProject.fresh(_laid_out(SHELF_MAP))
    project.write(SHELF_SCENARIOS_FILE, SHELF_EXAMPLES)
    project.write(PLACE_ORDER_TEST_FILE, PLACE_ORDER_TEST)
    project.write(CANCEL_ORDER_TEST_FILE, CANCEL_ORDER_TEST)
    return project


# The first story keeping two Examples tables, each under a heading of its group (card bcc401f28ddf).
SHELF_TWO_TABLES = SHELF_SCENARIOS.replace("## Story: Place Order\n\n", (
    "## Story: Place Order\n\n### Examples\n\n#### priced books\n\n| book | price |\n| --- | --- |\n| Tiny Tales | 5 |\n\n"
    "#### gift books\n\n| book | wrap |\n| --- | --- |\n| Grand Atlas | gold |\n\n"
), 1)


def _shelf_project_without_story_tests(scenarios: str) -> "StoryMapProject":
    """The shelf's two stories, their scenarios file saying scenarios, and no story test."""
    project = StoryMapProject.fresh(_laid_out(SHELF_MAP))
    project.write(SHELF_SCENARIOS_FILE, scenarios)
    return project


def _fresh_examples(project: "StoryMapProject", file: str) -> dict[str, dict]:
    """The cells of each example a fresh read of the project's story map and file gives, by its name."""
    fixture = RuleFixture(Stories, {"story-map.md": project.text(MAP_FILE), file: project.text(file)})
    return {node.name: node.cells() for node in fixture.practice.reading.in_graph.nodes() if node.node_id.startswith(f"stories:Example:{file}:")}


def _story_test_examples(project: "StoryMapProject", file: str) -> dict[str, dict]:
    """The cells of each example the story test at file carries for its stories, as a fresh read of it gives them."""
    model = Stories().formats.parse(Format("python"), {file: project.text(file)})
    epics, examples = list(model.epics), {}
    while epics:
        epic = epics.pop()
        epics.extend(epic.epics)
        for story in epic.stories:
            examples.update({name: example.cells() for background in story.backgrounds for name, example in background.examples.items()})
    return examples


ORDERS_MAP ='# Story Map\n\nProduct intro line that no format writes.\n\n# (E) Manage Orders\n\nOrders epic description.\n\n## (E) Take Orders\n\n### (S) Customer --> Submit Order 1\n\nPlace order description.\n\n### (S) Customer --> Withdraw Order\n\n## (E) Pay For Orders\n\n### (S) Customer --> [Pay By Card Now](../docs/pay.md)\n\n### (S) Customer --> Refund Card Payment\n'
ORDERS_THIN_SLICE = '# Thin slicing\n\n## Increments\n\n### Increment 1: Walking Skeleton\n\n**Outcome:** a customer places and pays.\n\n**Stories in this increment:**\n\n- *Pay By Card Now*\n\n### Increment 2: Later\n\n**Stories in this increment:**\n\n- *Withdraw Order*\n\n### Increment 3: Polish\n\n**Stories in this increment:**\n\n- *Submit Order 1*\n- *Follow Order*\n'
ORDERS_SCENARIOS_FILE = "story_tests/manage-orders/take-orders/take_orders_story.test.md"
ORDERS_SCENARIOS = '# Sub-epic: Take Orders\n\nNotes paragraph a person wrote.\n\n## Story: Submit Order 1\n\n#### Scenario: A customer submits an order\n\n*Given* a cart with two items  \n*When* the customer submits it  \n*Then* an order is placed\n\n#### Scenario: An empty cart is refused\n\n*Given* an empty cart  \n*When* the customer submits it  \n*Then* the order is refused\n\n## Story: Withdraw Order\n\n#### Scenario: A placed order is withdrawn\n\n*Given* a placed order  \n*When* the customer withdraws it  \n*Then* the order is cancelled\n'
_GRAPH_STORY_MAP = GraphStoryMap.story_map


def _pay_for_orders_unread(graph_map: GraphStoryMap) -> StoryMap:
    """The map the knowledge graph holds, missing the Pay For Orders epic its file writes: a graph that did not read a
    heading of the file, as one that placed a sub-epic in another file did."""
    shown = _GRAPH_STORY_MAP(graph_map)
    shown.epics = [epic for epic in shown.epics if epic.name != "Pay For Orders"]
    return shown


def _changed_lines(before: str, after: str) -> int:
    """How many lines of before are not in after, line for line."""
    return sum(1 for line in difflib.ndiff(before.splitlines(), after.splitlines()) if line.startswith("- "))


def _lines_starting(text: str, start: str) -> int:
    """How many lines of text start with start."""
    return sum(1 for line in text.splitlines() if line.startswith(start))


def _scenario_and_step_ids(in_graph, file: str) -> list[tuple[str, str]]:
    """The path and graph id of each scenario, background, step and example in_graph holds whose id names file, in path
    order."""
    named = []
    for node in in_graph.nodes():
        step = StepId.parse(node.node_id)
        if node.node_id.startswith(tuple(f"stories:{kind}:{file}:" for kind in ("Scenario", "Background", "Example"))) or (step is not None and step.file == file):
            named.append((node.path, node.node_id))
    return sorted(named)


def _held_ids(project: "StoryMapProject", file: str) -> list[tuple[str, str]]:
    """The scenarios and steps of file as the project's session graph holds them after its edits."""
    return _scenario_and_step_ids(ToolCall({}, project.root).session.graph.practices.named("stories").reading.in_graph, file)


def _fresh_ids(project: "StoryMapProject", file: str) -> list[tuple[str, str]]:
    """The scenarios and steps of file as a fresh read of the project's story map and file gives them."""
    fixture = RuleFixture(Stories, {"story-map.md": project.text(MAP_FILE), file: project.text(file)})
    return _scenario_and_step_ids(fixture.practice.reading.in_graph, file)


def _ids_once_renamed(scenarios: str, path: str, *edits: str) -> tuple[list, list]:
    """The ids of the shelf's scenarios file, saying scenarios, as the session's graph holds them and as a fresh read
    gives them, once each of edits is made of the node at path and it is renamed."""
    project = _shelf_project_without_story_tests(scenarios)
    for tool in edits:
        project.call(tool, file=SHELF_SCENARIOS_FILE, read_path=path)
    is_story = path.endswith("place-order")
    project.call("story.rename" if is_story else "scenario.rename", file=MAP_FILE if is_story else SHELF_SCENARIOS_FILE, read_path=path, name="Set aside")
    return _held_ids(project, SHELF_SCENARIOS_FILE), _fresh_ids(project, SHELF_SCENARIOS_FILE)


def _example_rows(project: "StoryMapProject", file: str) -> list[tuple[str, str, str]]:
    """The path, the last cell and the line of file of each example the project's session graph holds in it."""
    lines = project.text(file).splitlines()
    in_graph = ToolCall({}, project.root).session.graph.practices.named("stories").reading.in_graph
    return sorted((node.path, list(node.get_fact("row").values())[-1], lines[node.source.start_line - 1]) for node in in_graph.nodes("Example") if node.source.file == file)


def _lines_after(text: str, line: str) -> list[str]:
    """The lines of text after line."""
    return text.split(f"{line}\n", 1)[1].splitlines()


def _orders_project() -> StoryMapProject:
    """A project holding the small orders map, its thin slice and its Take Orders scenarios file."""
    project = StoryMapProject.fresh(ORDERS_MAP)
    project.write(THIN_SLICE_FILE, ORDERS_THIN_SLICE)
    project.write(ORDERS_SCENARIOS_FILE, ORDERS_SCENARIOS)
    project.write("docs/pay.md", "# Pay\n")
    return project


def _no_file_read_again():
    """Refuse, while it holds, any read of a file again into the session's graph, as a move of story files takes them
    in place (card e64ce20c93d4)."""
    return patch.object(GraphReads, "refresh", side_effect=AssertionError("a file was read again into the graph"))


class _files_read_again:
    """Each refresh of the session's graph made while it holds, as the files it read again named from the project,
    each in process (card d61f64bfe8b3)."""

    def __enter__(self) -> list[list[str]]:
        self._read: list[list[str]] = []
        # The files each practice reads with each refresh's files, as the refresh works them out (card e208ac102b89).
        self.read_with: list[list[str]] = []
        refresh = GraphReads.refresh
        read, read_with = self._read, self.read_with

        def recorded(reads, files, *arguments, **keywords):
            root = Path(reads._graph.scope.folder).resolve()
            read.append([Path(file).resolve().relative_to(root).as_posix() for file in files])
            named = reads._graph.scope.refreshing(files).named or []
            read_with.append(sorted(Path(file).resolve().relative_to(root).as_posix() for file in reads._read_with(named)))
            return refresh(reads, files, *arguments, **keywords)

        self._patch = patch.object(GraphReads, "refresh", recorded)
        self._patch.start()
        return self._read

    def __exit__(self, *_) -> None:
        self._patch.stop()


def _scenario_files(project: "StoryMapProject", path: str) -> list[str]:
    """The file each scenario the session's knowledge graph holds at path is read from."""
    stories = ToolCall({}, project.root).session.graph.practices.named("stories").reading.in_graph
    return [node.source.file for node in stories.nodes_at_path(path)]


def _map_nodes_naming(project: "StoryMapProject", text: str) -> list[str]:
    """The path of each node of the session's knowledge graph read from the story map whose name, facts or what it
    keeps of its read write text."""
    graph = ToolCall({}, project.root).session.graph
    named = []
    for practice in graph.practices.opened.values():
        for node in practice.reading.in_graph.nodes():
            if node.source is not None and node.source.file == MAP_FILE and text in repr((node.name, node.data, {key: value for key, value in vars(node).items() if isinstance(value, (str, list, tuple, dict))})):
                named.append(node.path)
    return named


def _files_held_under(project: "StoryMapProject", folder: str) -> list[str]:
    """Each file under folder, from the project, that a node of any practice in the session's knowledge graph is read
    from."""
    graph = ToolCall({}, project.root).session.graph
    return sorted({node.source.file for practice in graph.practices.opened.values() for node in practice.reading.in_graph.nodes() if node.source is not None and (node.source.file or "").startswith(folder)})


class _steps_linked:
    """Each step the links from Stories to the code and to the model documents link while it holds, by its id."""

    def __enter__(self) -> list[str]:
        linked: list[str] = []
        code_link, term_link = StoryLinks._link_step, TermLinks._link_step

        def counting_code(links, step):
            linked.append(step.node_id)
            return code_link(links, step)

        def counting_terms(links, step):
            linked.append(step.node_id)
            return term_link(links, step)

        self._patches = [patch.object(StoryLinks, "_link_step", counting_code), patch.object(TermLinks, "_link_step", counting_terms)]
        for held in self._patches:
            held.start()
        return linked

    def __exit__(self, *_) -> None:
        for held in self._patches:
            held.stop()


def _held_story(stories, name: str):
    """The one story node named name that stories, a practice's nodes, holds."""
    return next(node for node in stories.nodes("Story") if node.name == name)


def _held_below(stories, node) -> list[tuple[str, str]]:
    """Each node a direct edge hangs below node, however deep, as its kind and name, in the order the edges hold them."""
    return [(below.type, below.name) for below in _nodes_below(stories.graph.edges, node)]


def _nodes_below(edges, node) -> list:
    """Every node a direct edge hangs below node, however deep, depth first."""
    return [below for child in edges.direct_children(node) for below in (child, *_nodes_below(edges, child))]


def _failure(call) -> Exception | None:
    """What call raised; none when it raised nothing."""
    try:
        call()
    except Exception as failure:  # noqa: BLE001 - the examples check what was raised
        return failure
    return None


def _again(failure: Exception | None) -> None:
    """Raise failure again, so an example checks what a call raised; nothing when it raised nothing."""
    if failure is not None:
        raise failure


# Each context makes its project and runs its tool calls once, in before.all; its examples read what came of them.
with description("a story map edited through its tools") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        self.read_only = ReadOnlyProject()

    with after.all:
        OPEN_PROJECTS.close_all()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

    # (S) Deploy Story UI App With Board State: the editor follows the session open in the project.
    with context("opened on the session open in the project"):
        with before.all:
            self.opened = self.read_only.project.call("story-map.open_in_session")

        with it("should show that session's story map"):
            expect(self.opened["file"]).to(equal(MAP_FILE))

        # Issue #155: the Story UI opens its map every few seconds, and each open of a map nothing changed read files
        # and wrote the graph again, holding the server for minutes while every other chat waited.
        with context("opened again with nothing changed since"):
            with before.all:
                with patch.object(GraphBuild, "run", side_effect=AssertionError("the graph was built again for an unchanged map")):
                    self.again = self.read_only.project.call("story-map.open_in_session")

            with it("should show the same story map without building the graph again"):
                expect(self.again["file"]).to(equal(MAP_FILE))

        # Seen 2026-12-08: each of those opens still checked every file the graph read for a change, some 10,000 on this
        # repository, a second of the server's time every two seconds, so a move made in the Story UI waited behind them.
        with context("opened again at once with nothing changed since"):
            with before.all:
                with patch.object(SessionGraph, "current_of", side_effect=AssertionError("every file the graph read was checked again")):
                    self.at_once = self.read_only.project.call("story-map.open_in_session")

            with it("should show the same story map without checking the files the graph read"):
                expect(self.at_once["epics"]).to(equal(self.opened["epics"]))

    with context("opened on the session open in the project, then opened again"):
        with before.all:
            self.project = StoryMapProject.fresh()
            self.first = self.project.call("story-map.open_in_session")
            self.epic = self.first["epics"][0]["name"]

        with context("after its file was changed by hand"):
            with before.all:
                self.project.write(MAP_FILE, self.project.text(MAP_FILE).replace(self.epic, "Pay By Hand", 1))
                self.again = self.project.call("story-map.open_in_session")

            with it("should show the map as the file holds it now"):
                expect(self.again["epics"][0]["name"]).to(equal("Pay By Hand"))

        with context("after an edit through its tools"):
            with before.all:
                self.project.call("story-map.new_epic", file=MAP_FILE, name="Pay Later")
                self.again = self.project.call("story-map.open_in_session")

            with it("should show the edit"):
                expect([epic["name"] for epic in self.again["epics"]]).to(contain("Pay Later"))

        # Seen in the Story UI specs, 2026-12-09: a spec that wrote the map back as it was seeded after another spec's
        # edit saw the edited map, as the graph held it, for minutes.
        with context("after an edit through its tools, then its file written back by hand as it was before the edit"):
            with before.all:
                before_edit = self.project.text(MAP_FILE)
                self.project.call_from_chat("story.remove", **self.project.named("Trace Story Through Artifacts"))
                self.project.call_from_chat("story-map.open_in_session")
                self.project.map.write_text(before_edit, encoding="utf-8")
                # A view asked for while another thread changes the graph answers the map as last shown, and the Story
                # UI's next ask, two seconds later, shows the edit: ask again as it does.
                deadline = time.monotonic() + 5
                self.again = self.project.call_from_chat("story-map.open_in_session")
                while "Trace Story Through Artifacts" not in self.project.story_names(self.again) and time.monotonic() < deadline:
                    time.sleep(0.02)
                    self.again = self.project.call_from_chat("story-map.open_in_session")

            with it("should show the map as the file holds it now"):
                expect(self.project.story_names(self.again)).to(contain("Trace Story Through Artifacts"))

        # #163, 2026-12-08: the Story UI's read every two seconds waited more than 20 seconds on another call that held
        # the story files while it read the map again, and the page said the server was not answering.
        with context("while another call edits the story files"):
            with before.all:
                shown = self.project.call("story-map.open_in_session")
                later = time.time() + 5
                os.utime(self.project.map, (later, later))
                holding, released = threading.Event(), threading.Event()

                turns = ToolCall({}, self.project.root).session.graph.changes.taking_turns

                def edit_held() -> None:
                    with turns:
                        holding.set()
                        released.wait(30)

                editing = threading.Thread(target=edit_held)
                editing.start()
                holding.wait(10)
                started = time.monotonic()
                self.again = self.project.call("story-map.open_in_session")
                self.took = time.monotonic() - started
                released.set()
                editing.join()
                self.shown = shown

            with it("should answer at once, without waiting for the edit"):
                expect(self.took < 1).to(equal(True))

            with it("should answer the map it last showed"):
                expect(self.again["epics"]).to(equal(self.shown["epics"]))

    # Card 2f5349326f11: a story described by hand on this repository's story map read every story file again, 158 story
    # tests and every scenarios file, and linked all 8,016 steps again, 23 s for one line of the map.
    with context("holding a story's scenarios file and story test, then the story described by hand on its map"):
        with before.all:
            self.project = StoryMapProject.fresh()
            # Short names, since scripts/test.ps1 runs a spec in a deep temporary folder.
            self.project.write(f"story_tests/{CHAT_BAR_FOLDER}/open_story_ui_story.test.md", "# Sub-epic: Integrate Practice Content Editor Apps In Chat Bar\n\n## Story: Open Story UI Side Panel From Chat Bar\n\nNotes a person wrote about the story.\n\n#### Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
            self.project.write(f"story_tests/{CHAT_BAR_FOLDER}/open_story_ui_story.test.py", HEADED_STORY_TEST)
            heading = "Open Story UI Side Panel From Chat Bar\n"
            # The map links the story's scenarios file, as this repository's map links its story tests.
            self.project.write(MAP_FILE, self.project.text(MAP_FILE).replace(heading, heading + f"\nSee [its scenarios](../story_tests/{CHAT_BAR_FOLDER}/open_story_ui_story.test.md).\n", 1))
            self.stories = ToolCall({}, self.project.root).session.graph.practices.named("stories").reading.in_graph
            self.story_before = _held_story(self.stories, "Open Story UI Side Panel From Chat Bar")
            self.facts_before = {key: self.story_before.get_fact(key) for key in ("scenario_count", "notes", "headed_in")}
            self.below_before = _held_below(self.stories, self.story_before)
            with files_read() as self.opened, _steps_linked() as self.linked:
                self.project.write(MAP_FILE, self.project.text(MAP_FILE).replace(heading, heading + "\nOpened from the chat bar's panel button.\n", 1))
            self.story = _held_story(self.stories, "Open Story UI Side Panel From Chat Bar")

        with it("should hold the description written on the map"):
            expect(self.story.get_fact("description_text")).to(contain("Opened from the chat bar's panel button."))

        with it("should read no story file but the map again"):
            expect([file.name for file in self.opened if "story_tests" in file.as_posix()]).to(equal([]))

        with it("should keep the story's scenarios and their steps under it"):
            expect(_held_below(self.stories, self.story)).to(equal(self.below_before))

        with it("should keep the facts the story's files give it, its scenario count among them"):
            expect({key: self.story.get_fact(key) for key in self.facts_before}).to(equal(self.facts_before))

        # Card 2f5349326f11: the map's links to 108 story files went with the map's nodes, so every step of those files
        # was linked to the code and the model documents again, about 3 s of a story described by hand on this
        # repository's map, though only the map's own links changed.
        with it("should link none of the story's steps again, though the map links its scenarios file"):
            expect(self.linked).to(equal([]))

    with context("opened on the session open in a project whose only story map lies where its fidelity writes none"):
        with before.all:
            project = StoryMapProject.fresh()
            project.write(MOVED_MAP_FILE, project.text(MAP_FILE))
            project.map.unlink()
            self.project = project

        # Seen 2026-12-08: the Story UI showed the catalog's example map, which lies under the session's root, because
        # a whole read of the graph found it first. Only the file the session's story map fidelity writes is opened.
        with it("should refuse to open a map the session does not write"):
            expect(lambda: self.project.call("story-map.open_in_session")).to(raise_error(StoryNodeNotFound, contain("no story map where the session writes")))

    # Card 602c21c704a5: queue-fixes called scenario.new_step with the story map's file, which holds no scenario, and
    # was told only that the map holds no such node.
    with context("whose scenario a tool names by the story map's file, though its scenarios file holds it"):
        with before.all:
            project, _, _, story = _scenario_project()
            self.project = project
            self.scenario = story["scenarios"][0]["read_path"]

        with it("should refuse, naming the scenarios file to name the scenario by"):
            expect(lambda: self.project.call("scenario.new_step", file=MAP_FILE, read_path=self.scenario, step_type="then", text="the board shows it")).to(
                raise_error(StoryNodeNotFound, contain(f"name it by {SCENARIO_FILE}")))

    # Card 2b999ee7b9a4: step.rename at the map's path of Comment On Any Window's scenarios answered only that the map
    # holds no such node, while its scenarios file sat in the folder of the sub-epic the map had moved it from.
    with context("whose story's scenarios file sits in a folder the map's path does not lead to"):
        with before.all:
            self.project = StoryMapProject.fresh()
            self.project.write(ASTRAY_SCENARIOS_FILE, "# Story: Open Story UI Side Panel From Chat Bar\n\n## Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
            self.scenario = f"{self.project.named('Open Story UI Side Panel From Chat Bar')['read_path']}/press-opens-the-editor"

        with it("should refuse, naming the scenarios file and the folder the map's path leads to"):
            expect(lambda: self.project.call("scenario.new_step", file=ASTRAY_SCENARIOS_FILE, read_path=self.scenario, step_type="then", text="the board shows it")).to(
                raise_error(StoryNodeNotFound, contain(f"{ASTRAY_SCENARIOS_FILE} holds the story's scenarios in a folder its path on the story map does not lead to: move it to story_tests/{CHAT_BAR_FOLDER}/")))

        with it("should refuse the same way when the tool names the story map"):
            expect(lambda: self.project.call("scenario.new_step", file=MAP_FILE, read_path=self.scenario, step_type="then", text="the board shows it")).to(
                raise_error(StoryNodeNotFound, contain(f"{ASTRAY_SCENARIOS_FILE} holds the story's scenarios in a folder")))

    # Card a8f3f31312ab, seen on the live server 2026-12-12: the first story call after a restart put the story test
    # changed since off to a thread of its own, which dropped the story's scenarios to read them again while the call
    # added one. The call was told the story is on no story map, and the same call again that its line cannot be written.
    with context("with a scenario added to a story by the story map's file, the story's scenarios file read again beside it"):
        with before.all:
            self.project = StoryMapProject.fresh()
            self.project.write(FIRST_SCENARIOS_FILE, "# Story: Open Story UI Side Panel From Chat Bar\n\n## Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
            self.story = self.project.named("Open Story UI Side Panel From Chat Bar")

        with context("once the edit has found its story on the map"):
            with before.all:
                with ReadBesideAnEdit(self.project, FIRST_SCENARIOS_FILE) as reading:
                    added_on = OpenedStoryMap._scenario_added_on

                    def read_then_added(opened, *arguments):
                        reading.dropped_or_waiting()
                        return added_on(opened, *arguments)

                    reading.let_go_once_waited_for()
                    with patch.object(OpenedStoryMap, "_scenario_added_on", read_then_added):
                        self.adding = _failure(lambda: self.project.call_from_chat("story.new_scenario", **self.story, name="The read waits for the edit"))

            with it("should add the scenario"):
                _again(self.adding)

            with it("should write it in the story's scenarios file"):
                expect(self.project.text(FIRST_SCENARIOS_FILE)).to(contain("Scenario: The read waits for the edit"))

            with it("should leave the graph holding it with the story's other scenarios once the file is read"):
                shown = self.project.call("story-map.show", file=FIRST_SCENARIOS_FILE)
                names = [each["name"] for each in self.project.story_at(shown, "Open Story UI Side Panel From Chat Bar")["scenarios"]]
                expect([len(names) > 1, "The read waits for the edit" in names]).to(equal([True, True]))

        with context("before the edit finds its story"):
            with before.all:
                with ReadBesideAnEdit(self.project, FIRST_SCENARIOS_FILE) as reading:
                    reading.dropped_or_waiting()
                    reading.let_go_once_waited_for()
                    self.adding = _failure(lambda: self.project.call_from_chat("story.new_scenario", **self.story, name="The edit waits for the read"))

            with it("should add the scenario"):
                _again(self.adding)

            with it("should write it in the story's scenarios file"):
                expect(self.project.text(FIRST_SCENARIOS_FILE)).to(contain("Scenario: The edit waits for the read"))

        with context("before a tool finds the scenario it edits by its scenarios file"):
            with before.all:
                shown = self.project.call("story-map.show", file=FIRST_SCENARIOS_FILE)
                scenario = self.project.story_at(shown, "Open Story UI Side Panel From Chat Bar")["scenarios"][0]
                with ReadBesideAnEdit(self.project, FIRST_SCENARIOS_FILE) as reading:
                    reading.dropped_or_waiting()
                    reading.let_go_once_waited_for()
                    self.adding = _failure(lambda: self.project.call_from_chat("scenario.new_step", file=FIRST_SCENARIOS_FILE, read_path=scenario["read_path"], step_type="then", text="the step waits for the read"))

            with it("should add the step"):
                _again(self.adding)

            with it("should write it in the scenarios file"):
                expect(self.project.text(FIRST_SCENARIOS_FILE)).to(contain("the step waits for the read"))

    with context("opened on story-map.md"):
        with before.all:
            self.project = self.read_only.project
            self.shown = self.read_only.shown

        with it("should show the stories story-map.md holds"):
            expect(self.project.story_names(self.shown)).to(equal(["Open Story UI Side Panel From Chat Bar", "Open Kanban Side Panel From Chat Bar", "Trace Story Through Artifacts"]))

        with it("should name the file it was opened from"):
            expect(self.shown["file"]).to(equal(MAP_FILE))

        with it("should show the formats its fidelity offers and the ones chosen"):
            expect((self.shown["formats"]["offered_formats"], self.shown["formats"]["chosen_formats"])).to(equal((["markdown", "drawio", "claude_artifact"], ["markdown"])))

        with it("should take edits"):
            expect(self.shown["refusal"]).to(equal(""))






    # Each format is a graph of its own: an edit on the markdown map writes the markdown alone.
    with context("with a draw.io file beside it, which is another format's graph"):
        with before.all:
            self.project = StoryMapProject.fresh()
            self.drawn = '<mxfile><diagram name="Story Map"></diagram></mxfile>'
            self.project.drawio.write_text(self.drawn, encoding="utf-8")
            self.renamed = self.project.call("story.rename", **self.project.named("Open Kanban Side Panel From Chat Bar"), name="Open Board Side Panel From Chat Bar")

        with it("should name the story in story-map.md"):
            expect(self.project.map.read_text(encoding="utf-8")).to(contain("Open Board Side Panel From Chat Bar"))

        with it("should leave story-map.drawio as it was"):
            expect(self.project.drawio.read_text(encoding="utf-8")).to(equal(self.drawn))

        with it("should answer the story map as its file now holds it"):
            expect(self.project.story_names(self.renamed)).to(contain("Open Board Side Panel From Chat Bar"))

    # Card 33c0429ed024: a batch of 26 story renames on a map of 640 stories took 6.6 s, 10 s on the cdd server, as each
    # edit but the last left the map it edited behind and the next edit's load made the map from the graph again
    # (GraphStoryMap.story_map, cProfile: 26 makes, 16,641 stories, 3 of the 6.6 s); each write of a change in another
    # format then took the map kept for the next edit and made it again too, 13 makes for 3 renames here.
    with context("whose stories are renamed in one batch"):
        with before.all:
            self.project = StoryMapProject.fresh()
            names = ("Open Story UI Side Panel From Chat Bar", "Open Kanban Side Panel From Chat Bar", "Trace Story Through Artifacts")
            edits = [{"tool": "story.rename", "arguments": {**self.project.named(name), "name": f"Again {name}"}} for name in names]
            # Only the count is kept: the mock's recorded calls hold the map made, and with it the graph.
            with patch.object(GraphStoryMap, "story_map", autospec=True, side_effect=GraphStoryMap.story_map) as made:
                self.batch = self.project.batch_from_chat(edits)
            self.made = made.call_count

        with it("should make the map from the graph at most once, each edit and each write in another format taking the map the edit before saved"):
            expect(self.made).to(be_below_or_equal(1))

        with it("should write each new name in story-map.md"):
            expect([line for line in self.project.text(MAP_FILE).splitlines() if line.startswith("### ")]).to(equal([
                "### (S) Person --> Again Open Story UI Side Panel From Chat Bar",
                "### (S) Person --> Again Open Kanban Side Panel From Chat Bar",
                "### (S) Person --> Again Trace Story Through Artifacts",
            ]))

    # A drawing chosen for a story map no render has drawn yet is drawn whole by the next edit, rather than left unwritten
    # while its badge says it holds every change.
    with context("whose story is renamed, with drawio chosen and no drawing beside it yet"):
        with before.all:
            self.project = StoryMapProject.fresh()
            self.project.choose("drawio", True)
            # The shared project's log holds the edits of the contexts before, which drawio, chosen just now, never had
            # to write: it starts in step with the log.
            graph = ToolCall({}, self.project.root).session.graph
            for chosen in (each for each in graph.active_fidelity_formats if each.format == "drawio"):
                graph.changes.passed(chosen, graph.changes.last_position)
            self.project.call("story.rename", **self.project.named("Trace Story Through Artifacts"), name="Follow Story Through Artifacts")

        with it("should draw the story map in story-map.drawio, the story under its new name"):
            expect(self.project.drawio.read_text(encoding="utf-8") if self.project.drawio.is_file() else "").to(contain("Follow Story Through Artifacts"))

    # Issue #160: a story's description edited on a map drawn in draw.io beside it was saved as any other edit, reading
    # every story file again, which held a chat's call for most of a minute on this repository's map.
    with context("whose story's description is edited, with drawio chosen and drawn beside it"):
        with before.all:
            self.project = StoryMapProject.fresh()
            self.project.choose("drawio", True)
            self.project.call("story.rename", **self.project.named("Trace Story Through Artifacts"), name="Trace Story Across Artifacts")
            with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                self.described = self.project.call("story.edit_description", **self.project.named("Open Kanban Side Panel From Chat Bar"), description="The board opens beside the chat.")

        with it("should take it onto the knowledge graph without reading the files again"):
            expect(self.read_again.call_count).to(equal(0))

        with it("should write the description under the story's heading in story-map.md"):
            expect(self.project.text(MAP_FILE)).to(contain("Open Kanban Side Panel From Chat Bar\n\nThe board opens beside the chat.\n"))

    # A thin slice's board draws each story of an increment as a card in the increment's lane, keyed by the lane's key
    # and the story's: a story renamed keeps its lane card where a person left it, under its new key and name.
    with context("whose story in an increment is renamed, with the whiteboard chosen and the thin slice drawn"):
        with before.all:
            self.project = _sliced_project()
            self.project.choose("claude_artifact", True)
            for drawing in (".context/story-map.whiteboard", ".context/thin-slice.whiteboard"):
                self.project.write(drawing, '{"elements": {}}')
            # The shared project's log holds the edits of the contexts before, which the whiteboard, chosen just now,
            # never had to write: it starts in step with the log.
            graph = ToolCall({}, self.project.root).session.graph
            # The boards a context before drew, emptied just now, are stamped as a render stamps what it saves, so the
            # graph draws on them rather than refuse them (CDR 0006).
            for drawing in (".context/story-map.whiteboard", ".context/thin-slice.whiteboard"):
                graph.render_stamps.stamp(self.project.root / drawing, '{"elements": {}}')
            for chosen in (each for each in graph.active_fidelity_formats if each.format == "claude_artifact"):
                graph.changes.passed(chosen, graph.changes.last_position)
            self.project.call("story.change_actor", **self.project.named("Open Kanban Side Panel From Chat Bar"), actor="Person")
            self.drawn = json.loads(self.project.text(".context/thin-slice.whiteboard"))
            self.project.call_from_chat("story.rename", **self.project.named("Open Kanban Side Panel From Chat Bar"), name="Open Board Side Panel From Chat Bar")
            self.renamed = json.loads(self.project.text(".context/thin-slice.whiteboard"))

        with it("should keep the story's lane card under its new key, with its new name"):
            texts = [element.get("text", "") for element in self.renamed["elements"].values() if "Side Panel From Chat Bar" in element.get("text", "") and "Board" in element.get("text", "")]
            expect(len(texts)).to(equal(1))

        with it("should leave no lane card of the old name on the thin slice's board"):
            expect([element for element in self.renamed["elements"].values() if "Open Kanban Side Panel" in element.get("text", "")]).to(equal([]))

        with it("should keep as many elements on the thin slice's board as it held"):
            expect(len(self.renamed["elements"])).to(equal(len(self.drawn["elements"])))

    # A story removed is taken off each board it is drawn on: its card on the map's board and its lane card on the thin
    # slice's, found by the ids a render gave them before the removal, every other element kept.
    with context("whose story in an increment is removed, with the whiteboard chosen and the thin slice drawn"):
        with before.all:
            self.project = _sliced_project()
            self.project.choose("claude_artifact", True)
            for drawing in (".context/story-map.whiteboard", ".context/thin-slice.whiteboard"):
                self.project.write(drawing, '{"elements": {}}')
            graph = ToolCall({}, self.project.root).session.graph
            # The boards a context before drew, emptied just now, are stamped as a render stamps what it saves, so the
            # graph draws on them rather than refuse them (CDR 0006).
            for drawing in (".context/story-map.whiteboard", ".context/thin-slice.whiteboard"):
                graph.render_stamps.stamp(self.project.root / drawing, '{"elements": {}}')
            for chosen in (each for each in graph.active_fidelity_formats if each.format == "claude_artifact"):
                graph.changes.passed(chosen, graph.changes.last_position)
            self.project.call("story.change_actor", **self.project.named("Open Kanban Side Panel From Chat Bar"), actor="Person")
            self.drawn = json.loads(self.project.text(".context/thin-slice.whiteboard"))
            self.project.call_from_chat("story.remove", **self.project.named("Open Kanban Side Panel From Chat Bar"))
            self.removed = json.loads(self.project.text(".context/thin-slice.whiteboard"))
            self.map_board = json.loads(self.project.text(".context/story-map.whiteboard"))

        with it("should leave no lane card of the story on the thin slice's board"):
            expect([element for element in self.removed["elements"].values() if "Open Kanban Side Panel" in element.get("text", "")]).to(equal([]))

        with it("should keep the lane card of a story in another increment"):
            expect([element for element in self.removed["elements"].values() if "Trace Story Through Artifacts" in element.get("text", "")]).not_to(equal([]))

        with it("should leave no card of the story on the story map's board"):
            expect([element for element in self.map_board["elements"].values() if "Open Kanban Side Panel" in element.get("text", "")]).to(equal([]))

    # Issue #226: the whiteboard failed an epic's rename below the top epic, "claude_artifact cannot write one Epic's own
    # lines yet": an epic below the top is drawn on the board as its own cell, which the rename writes its new name on.
    with context("whose epic below the top is renamed, with the whiteboard chosen and the map drawn"):
        with before.all:
            self.project = StoryMapProject.fresh()
            self.project.choose("claude_artifact", True)
            self.project.write(".context/story-map.whiteboard", '{"elements": {}}')
            graph = ToolCall({}, self.project.root).session.graph
            graph.render_stamps.stamp(self.project.root / ".context/story-map.whiteboard", '{"elements": {}}')
            for chosen in (each for each in graph.active_fidelity_formats if each.format == "claude_artifact"):
                graph.changes.passed(chosen, graph.changes.last_position)
            self.project.call("story.change_actor", **self.project.named("Open Kanban Side Panel From Chat Bar"), actor="Person")
            self.project.call_from_chat("epic.rename", **self.project.named("Integrate Practice Content Editor Apps In Chat Bar"), name="Integrate Editor Apps In Chat Bar")
            self.changes = ToolCall({}, self.project.root).session.graph.changes
            self.board = json.loads(self.project.text(".context/story-map.whiteboard"))

        with it("should fail on the whiteboard for nothing"):
            expect(self.changes.failure_of("claude_artifact")).to(equal(""))

        with it("should write the epic's new name on its cell"):
            expect([element for element in self.board["elements"].values() if element.get("text", "") == "Integrate Editor Apps In Chat Bar"]).not_to(equal([]))

        with it("should leave no cell of the epic's old name"):
            expect([element for element in self.board["elements"].values() if "Integrate Practice Content Editor Apps" in element.get("text", "")]).to(equal([]))

    # The Story UI shows an edit the agent made through the tools: the next read takes the file as it is.
    with context("renamed by the agent through the story map's tools"):
        with before.all:
            self.project = StoryMapProject.fresh()
            self.project.call("story.rename", **self.project.named("Trace Story Through Artifacts"), name="Trace Story Across Artifacts")
            self.read = self.project.call("story-map.show", file=MAP_FILE)

        with it("should show the renamed story on the next read"):
            expect(self.project.story_names(self.read)).to(contain("Trace Story Across Artifacts"))

    with context("with each edit"):
        with context("that adds an epic"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.story_map = self.project.call("story-map.new_epic", file=MAP_FILE, name="Deploy Story UI App")

            with it("should add an epic after the map's epics"):
                expect([epic["name"] for epic in self.story_map["epics"]]).to(equal(["Move Work Forward From Chat Bar", "Deploy Story UI App"]))

            with it("should name each node by its file and its path"):
                sub_epic = self.story_map["epics"][0]["epics"][0]
                expect((sub_epic["file"], sub_epic["read_path"])).to(equal((MAP_FILE, "move-work-forward-from-chat-bar/integrate-practice-content-editor-apps-in-chat-bar")))

        with context("that moves a story"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.was = self.project.text(MAP_FILE)
                moved, other = self.project.named("Trace Story Through Artifacts"), self.project.named("Open Story UI Side Panel From Chat Bar")
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again, patch.object(FilesWritten, "save", autospec=True, side_effect=FilesWritten.save) as self.rendered:
                    self.story_map = self.project.call("story.move_before", **moved, other=other)

            with it("should move a story before another under the same sub-epic"):
                expect(self.project.story_names(self.story_map)[0]).to(equal("Trace Story Through Artifacts"))

            # Card d18804959547: a move moves only the node's own lines.
            with it("should render no file whole"):
                expect(self.rendered.call_count).to(equal(0))

            with it("should take it onto the knowledge graph without reading the files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should keep every line of the file, only the story's lines moved"):
                expect(sorted(self.project.text(MAP_FILE).splitlines())).to(equal(sorted(self.was.splitlines())))

        with context("that removes a story"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.story_map = self.project.call("story.remove", **self.project.named("Trace Story Through Artifacts"))

            with it("should remove a story"):
                expect(self.project.story_names(self.story_map)).not_to(contain("Trace Story Through Artifacts"))

        # Card f860548bbfff: in the Story UI, deleting a second story left the page on Saving: its removal was not taken on
        # the graph in place, so the save read the map again with every story file, waiting behind another read.
        with context("that removes two stories of one sub-epic, one after the other, their scenarios file beside the map"):
            with before.all:
                self.project = _scenarios_snapshot_project()
                sub_epic = "Integrate Practice Content Editor Apps In Chat Bar"
                stories = _part_named(self.project.call("story-map.show", file=MAP_FILE), sub_epic)["stories"]
                self.removed = [stories[0]["name"], stories[1]["name"]]
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    shown = self.project.call("story.remove", **_subject(stories[0]))
                    second = next(each for each in _part_named(shown, sub_epic)["stories"] if each["name"] == self.removed[1])
                    self.story_map = self.project.call("story.remove", **_subject(second))
                self.left = [each["name"] for each in _part_named(self.story_map, sub_epic)["stories"]]

            with it("should remove both stories"):
                expect(self.left).not_to(contain(*self.removed))

            with it("should take both removals onto the knowledge graph without reading the files again"):
                expect(self.read_again.call_count).to(equal(0))

        with context("that moves a story before an epic"):
            with before.all:
                project = self.read_only.project
                self.moving = _failure(lambda: project.call("story.move_before", **project.named("Trace Story Through Artifacts"), other=project.named("Integrate Practice Content Editor Apps In Chat Bar")))

            with it("should refuse to move a story before an epic, saying in plain words where to drop it"):
                expect(lambda: _again(self.moving)).to(raise_error(StoryMapEditRefused, contain("Integrate Practice Content Editor Apps In Chat Bar is an epic, not a story: drop it on a story")))

        # Card 9374603a6c8e: an epic moved before a sub-epic of its own would go inside itself, which once took it and
        # every node under it off the file.
        with context("that moves an epic before a sub-epic of its own"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.was = self.project.text(MAP_FILE)
                epic, sub_epic = self.project.named("Move Work Forward From Chat Bar"), self.project.named("Integrate Practice Content Editor Apps In Chat Bar")
                self.moving = _failure(lambda: self.project.call("epic.move_before", **epic, other=sub_epic))

            with it("should refuse, naming the sub-epic under it"):
                expect(lambda: _again(self.moving)).to(raise_error(StoryMapEditRefused, contain("Integrate Practice Content Editor Apps In Chat Bar is under Move Work Forward From Chat Bar")))

            with it("should leave the file as it was"):
                expect(self.project.text(MAP_FILE)).to(equal(self.was))

        # Card e6a161f30471: an epic dragged into another epic in the Story UI, one holding no sub-epics included,
        # becomes its last sub-epic, every node under it going with it.
        with context("that moves an epic under an epic holding no sub-epics"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.call("story-map.new_epic", file=MAP_FILE, name="Deploy Story UI App")
                self.was = self.project.text(MAP_FILE)
                epic, parent = self.project.named("Move Work Forward From Chat Bar"), self.project.named("Deploy Story UI App")
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again, patch.object(FilesWritten, "save", autospec=True, side_effect=FilesWritten.save) as self.rendered:
                    self.story_map = self.project.call("epic.move_under", **epic, parent=parent)

            # Card d18804959547: a move under another epic moves only the node's own lines.
            with it("should render no file whole"):
                expect(self.rendered.call_count).to(equal(0))

            with it("should take it onto the knowledge graph without reading the files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should show the epic as the last sub-epic of the epic it went under"):
                deploy = self.story_map["epics"][0]
                expect(([epic["name"] for epic in self.story_map["epics"]], [epic["name"] for epic in deploy["epics"]])).to(equal((["Deploy Story UI App"], ["Move Work Forward From Chat Bar"])))

            with it("should write every heading it held one level deeper under that epic, each as it was written"):
                headings = [line for line in self.project.text(MAP_FILE).splitlines() if line.startswith("#") and ("(E)" in line or "(S)" in line)]
                expect(headings).to(equal([
                    "# (E) Deploy Story UI App",
                    f"## (E) Move Work Forward From Chat Bar",
                    f"### (E) Integrate Practice Content Editor Apps In Chat Bar",
                    f"#### (S) Person --> Open Story UI Side Panel From Chat Bar",
                    f"#### (S) Person --> Open Kanban Side Panel From Chat Bar",
                    f"#### (S) Person --> Trace Story Through Artifacts",
                ]))

            with it("should keep the lines below the map's epics after them"):
                expect(self.project.text(MAP_FILE).index("## Scope boundary") > self.project.text(MAP_FILE).index("Trace Story Through Artifacts")).to(equal(True))

            with it("should show the map as the file now reads"):
                expect(self.project.call("story-map.show", file=MAP_FILE)).to(equal(self.story_map))

        with context("that moves a sub-epic under another epic"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.call("story-map.new_epic", file=MAP_FILE, name="Deploy Story UI App")
                self.story_map = self.project.call("epic.move_under", **self.project.named("Integrate Practice Content Editor Apps In Chat Bar"), parent=self.project.named("Deploy Story UI App"))

            with it("should show it as that epic's last sub-epic, with its stories, the epic it left holding none"):
                left, deploy = self.story_map["epics"]
                moved = deploy["epics"][0]
                expect((left["epics"], moved["name"], [story["name"] for story in moved["stories"]])).to(equal(([], "Integrate Practice Content Editor Apps In Chat Bar", ["Open Story UI Side Panel From Chat Bar", "Open Kanban Side Panel From Chat Bar", "Trace Story Through Artifacts"])))

        with context("that moves an epic under a sub-epic of its own"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.was = self.project.text(MAP_FILE)
                epic, sub_epic = self.project.named("Move Work Forward From Chat Bar"), self.project.named("Integrate Practice Content Editor Apps In Chat Bar")
                self.moving = _failure(lambda: self.project.call("epic.move_under", **epic, parent=sub_epic))

            with it("should refuse, naming the sub-epic under it"):
                expect(lambda: _again(self.moving)).to(raise_error(StoryMapEditRefused, contain("Integrate Practice Content Editor Apps In Chat Bar is under Move Work Forward From Chat Bar")))

            with it("should leave the file as it was"):
                expect(self.project.text(MAP_FILE)).to(equal(self.was))

        with context("that renames a story the map does not hold"):
            with before.all:
                project = self.read_only.project
                self.renaming = _failure(lambda: project.call("story.rename", file=MAP_FILE, read_path="move-work-forward-from-chat-bar/nosuch", name="Anything"))

            with it("should refuse, naming the node it could not find in plain words"):
                expect(lambda: _again(self.renaming)).to(raise_error(StoryNodeNotFound, contain("there is no story named move-work-forward-from-chat-bar/nosuch on this story map")))

            # GitHub #225: a robot renamed a story by a path it assumed, and was told only that the map holds no such
            # story, so it had to read the graph to find the path it meant.
            with it("should name the paths the map holds under the nearest parent it holds"):
                expect(lambda: _again(self.renaming)).to(raise_error(StoryNodeNotFound, contain(f"under move-work-forward-from-chat-bar the map holds {CHAT_BAR_FOLDER}")))

        with context("that renames a story under a sub-epic the map does not hold"):
            with before.all:
                project = self.read_only.project
                self.renaming = _failure(lambda: project.call("story.rename", file=MAP_FILE, read_path="move-work-forward-from-chat-bar/nosuch/nostory", name="Anything"))

            with it("should name the paths the map holds under the nearest parent it holds"):
                expect(lambda: _again(self.renaming)).to(raise_error(StoryNodeNotFound, contain(f"under move-work-forward-from-chat-bar the map holds {CHAT_BAR_FOLDER}")))

        # Files are read and written through Windows' long path form, so a story test path of any length is kept.
        with context("that adds a story whose story test path passes 260 characters with the checkout's folder"):
            with before.all:
                self.project = StoryMapProject.fresh()
                sub_epic = self.project.named("Integrate Practice Content Editor Apps In Chat Bar")
                self.added = self.project.call("epic.new_story", **sub_epic, name=LONG_STORY_NAME)

            with it("should add the story"):
                expect(self.project.story_names(self.added)).to(contain(LONG_STORY_NAME))

        # A story map keeps its stories; their scenarios are kept in each story's scenario file, which the first
        # scenario starts, in the story's own folder.
        with context("that adds a first scenario to a story with no scenarios file"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.map_before = self.project.map.read_text(encoding="utf-8")
                self.project.call("story.new_scenario", **self.project.named("Open Story UI Side Panel From Chat Bar"), name="Press opens the editor")

            with it("should write the scenario in a new scenarios file in the story's folder"):
                expect(self.project.text(FIRST_SCENARIOS_FILE)).to(contain("Press opens the editor"))

            # Card decd803e8553: the map holds each story linked to its scenarios file (story-map-links-to-markdown).
            with it("should lead the story's heading on the story map to the new scenarios file, every other line as it was"):
                linked = self.map_before.replace("--> Open Story UI Side Panel From Chat Bar", f"--> [Open Story UI Side Panel From Chat Bar](../{FIRST_SCENARIOS_FILE})", 1)
                expect(self.project.map.read_text(encoding="utf-8")).to(equal(linked))

            with it("should show the scenario under its story in the new scenarios file"):
                story = self.project.story_at(self.project.call("story-map.show", file=FIRST_SCENARIOS_FILE), "Open Story UI Side Panel From Chat Bar")
                expect([each["name"] for each in story["scenarios"]]).to(equal(["Press opens the editor"]))

            # The story map shows only the scenarios written in its own file; it names the scenarios file of each story,
            # read from the graph by the story's node, so the Story UI opens that file to show and edit its scenarios.
            with it("should name the new scenarios file as the story's scenarios file on the story map"):
                story = self.project.story_at(self.project.call("story-map.show", file=MAP_FILE), "Open Story UI Side Panel From Chat Bar")
                expect(story["scenarios_files"]).to(equal([FIRST_SCENARIOS_FILE]))

            with it("should name no scenarios file for a story with no scenarios"):
                story = self.project.story_at(self.project.call("story-map.show", file=MAP_FILE), "Trace Story Through Artifacts")
                expect(story["scenarios_files"]).to(equal([]))

        # Card a62150a77d65, 2026-12-08: a story on a map with a whiteboard beside it named the whole whiteboard map as a
        # scenarios file, and the Story UI opened that map for every story it opened.
        with context("that adds a first scenario to a story on a map with a whiteboard beside it"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(".context/story-map.whiteboard", "{}")
                self.project.write(MAP_FILE, self.project.text(MAP_FILE))
                self.project.call("story.new_scenario", **self.project.named("Open Story UI Side Panel From Chat Bar"), name="Press opens the editor")

            with it("should name only the story's scenarios file, never the whiteboard"):
                story = self.project.story_at(self.project.call("story-map.show", file=MAP_FILE), "Open Story UI Side Panel From Chat Bar")
                expect(story["scenarios_files"]).to(equal([FIRST_SCENARIOS_FILE]))

    # (S) Refactor Story UI App To Web Domain Access: a story map laid out by hand is edited, not read only.
    with context("opened on a story map laid out by hand"):
        with before.all:
            self.project = StoryMapProject.fresh("# Checkout notes\n\nWritten by hand above the map.\n\n" + HAND_WRITTEN_MAP)
            self.project.call("story.rename", **self.project.named("Trace Story Through Artifacts"), name="Trace Story Across Artifacts")

        with it("should save the rename"):
            expect(self.project.text(MAP_FILE)).to(contain("### (S) Person --> Trace Story Across Artifacts"))

        with it("should keep the lines written by hand above the map"):
            expect(self.project.text(MAP_FILE)).to(contain("# Checkout notes\n\nWritten by hand above the map.\n\n# (E) Move Work Forward From Chat Bar"))

    # Card cbee88f647b2: a name typed into a content-editable field arrives with non-breaking spaces and spaces at its
    # ends, which markdown reads back trimmed, so a rename saves the name as plain text, never refused for its spaces.
    with context("with a story, an epic and a sub-epic renamed to names typed with non-breaking and trailing spaces"):
        with before.all:
            self.project = StoryMapProject.fresh()
            self.project.call("story.rename", **self.project.named("Trace Story Through Artifacts"), name="\xa0Trace Story Across\xa0Artifacts\xa0 \xa0")
            self.project.call("epic.rename", **self.project.named("Integrate Practice Content Editor Apps In Chat Bar"), name=" Open Editor Apps\xa0In Chat Bar\xa0")
            self.project.call("epic.rename", **self.project.named("Move Work Forward From Chat Bar"), name="Move Work\xa0Forward \xa0")

        with it("should save the story's name as plain text"):
            expect(self.project.text(MAP_FILE)).to(match(r"### \(S\) Person --> Trace Story Across Artifacts( <!--|\n)"))

        with it("should save the sub-epic's name as plain text"):
            expect(self.project.text(MAP_FILE)).to(match(r"## \(E\) Open Editor Apps In Chat Bar( <!--|\n)"))

        with it("should save the epic's name as plain text"):
            expect(self.project.text(MAP_FILE)).to(match(r"(?m)^# \(E\) Move Work Forward( <!--|\n)"))

    # Card f8d2afb1682c: an edit is saved at the lines of the nodes it changed, which the knowledge graph gives each node,
    # so a map whose lines are spaced as no format writes them is edited too, and keeps its spacing.
    with context("opened on a story map whose lines are spaced as no format writes them, its nodes carrying identities"):
        with before.all:
            self.spaced_map = SPACED_MAP
            self.spaced = StoryMapProject.fresh(self.spaced_map)
            self.spaced_shown = self.spaced.call("story-map.show", file=MAP_FILE)
            self.spaced.call("story.rename", **self.spaced.named("Trace Story Through Artifacts"), name="Trace Story Across Artifacts")

        with it("should take edits"):
            expect(self.spaced_shown["refusal"]).to(equal(""))

        with it("should change only the renamed story's line"):
            renamed = self.spaced_map.replace("Trace Story Through Artifacts", "Trace Story Across Artifacts")
            expect(self.spaced.text(MAP_FILE)).to(equal(renamed))

        # Card 23f3d91c4a2e: an edit that adds, moves or removes a node is merged into the file where the file holds
        # the lines it changes, so it saves too, where it had been refused.
        with context("that has a story added, which changes lines no node owns"):
            with before.all:
                self.before_adding = self.spaced.text(MAP_FILE)
                sub_epic = self.spaced.named("Integrate Practice Content Editor Apps In Chat Bar")
                self.spaced.call("epic.new_story", **sub_epic, name="Close Side Panel")
                self.after_adding = self.spaced.text(MAP_FILE)

            with it("should save the story"):
                expect(self.after_adding).to(contain("Close Side Panel"))

            with it("should keep every line the file held, spaced as it was"):
                added = [line for line in self.after_adding.splitlines() if "Close Side Panel" not in line]
                expect([line for line in added if line.strip()]).to(equal([line for line in self.before_adding.splitlines() if line.strip()]))

    # Card c5873405647e: this repository's story map linked an epic and a story to files nobody wrote, and three stories
    # whose scenarios files were there to no file, and no node tool could set a heading's link right. An edit of a
    # heading takes off a link to a file that is gone, and links a story to the scenarios file the graph holds for it.
    with context("with headings linking to files that are gone and a story not linked to its scenarios file, each heading edited"):
        with before.all:
            gone = "../story_tests/move-work-forward-from-chat-bar/gone/"
            linked = HAND_WRITTEN_MAP.replace("## (E) Integrate Practice Content Editor Apps In Chat Bar", f"## (E) [Integrate Practice Content Editor Apps In Chat Bar]({gone})")
            linked = linked.replace("### (S) Person --> Trace Story Through Artifacts", f"### (S) Person --> [Trace Story Through Artifacts]({gone}trace_story_through_artifacts_story.test.md#story-trace-story-through-artifacts)")
            self.project = StoryMapProject.fresh(linked)
            self.project.write(FIRST_SCENARIOS_FILE, "# Story: Open Story UI Side Panel From Chat Bar\n\n## Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
            self.project.call("epic.rename", **self.project.named("Integrate Practice Content Editor Apps In Chat Bar"), name="Integrate Practice Content Editor Apps In Chat Bar")
            for story in ("Trace Story Through Artifacts", "Open Story UI Side Panel From Chat Bar", "Open Kanban Side Panel From Chat Bar"):
                self.project.call("story.rename", **self.project.named(story), name=story)
            self.headings = [line for line in self.project.text(MAP_FILE).splitlines() if line.startswith("#")]

        with it("should take the link off the sub-epic, whose folder is gone"):
            expect(self.headings).to(contain("## (E) Integrate Practice Content Editor Apps In Chat Bar"))

        with it("should take the link off the story whose scenarios file is gone"):
            expect(self.headings).to(contain("### (S) Person --> Trace Story Through Artifacts"))

        with it("should link the story to its scenarios file"):
            expect(self.headings).to(contain(f"### (S) Person --> [Open Story UI Side Panel From Chat Bar](../{FIRST_SCENARIOS_FILE})"))

        with it("should leave a story no file writes but the map without a link"):
            expect(self.headings).to(contain("### (S) Person --> Open Kanban Side Panel From Chat Bar"))

    # This repository's own story map, laid out by hand, read and saved through the tools.
    with context("opened on a snapshot of this repository's story map"):

        with context("saved with no change"):
            with before.all:
                self.project = _snapshot_project()
                self.shown = self.project.call("story.rename", **self.project.named("Open Story UI Side Panel From Chat Bar"), name="Open Story UI Side Panel From Chat Bar")

            with it("should write story-map.md as it was written"):
                expect(self.project.text(MAP_FILE)).to(equal(self.project.written))

            with it("should leave thin-slice.md as it was written"):
                expect(self.project.text(THIN_SLICE_FILE)).to(equal(self.project.sliced))

            with it("should show each story's description, the paragraph under its heading"):
                story = self.project.story_at(self.shown, "Open Story UI Side Panel From Chat Bar")
                expect(story["description_text"]).to(contain('Requested (2026-11-06, "chat band -> story UI side panel")'))

        with context("with a story renamed"):
            with before.all:
                self.project = _snapshot_project()
                story = self.project.named("Open Story UI Side Panel From Chat Bar")
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again, patch.object(FilesWritten, "save", autospec=True, side_effect=FilesWritten.save) as self.rendered:
                    self.project.call("story.rename", **story, name="Open Story UI Beside The Chat")

            # Card d18804959547: an edit writes only the node's own lines.
            with it("should render no file whole"):
                expect(self.rendered.call_count).to(equal(0))

            with it("should take it onto the knowledge graph without reading the files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should change only that story's heading"):
                expect(_changed(self.project.written, self.project.text(MAP_FILE))).to(equal((
                    ["#### (S) Person --> Open Story UI Side Panel From Chat Bar"],
                    ["#### (S) Person --> Open Story UI Beside The Chat"],
                )))

        with context("with a story's description edited"):
            with before.all:
                self.project = _snapshot_project()
                story = self.project.named("Open Story UI Side Panel From Chat Bar")
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again, patch.object(FilesWritten, "save", autospec=True, side_effect=FilesWritten.save) as self.rendered:
                    self.project.call("story.edit_description", **story, description="Requested (2026-11-12): the chat bar opens the Story UI editor beside the chat.")

            with it("should render no file whole"):
                expect(self.rendered.call_count).to(equal(0))

            with it("should take it onto the knowledge graph without reading the files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should change only the paragraph under that story's heading"):
                removed, added = _changed(self.project.written, self.project.text(MAP_FILE))
                expect((len(removed), added)).to(equal((1, ["Requested (2026-11-12): the chat bar opens the Story UI editor beside the chat."])))

        # (S) Refactor Story UI App To Web Domain Access: an epic's and a sub-epic's descriptions are edited on screen and
        # saved the way a story's is.
        with context("with an epic's description edited"):
            with before.all:
                self.project = _snapshot_project()
                self.shown = self.project.call("epic.edit_description", **self.project.named("Move Work Forward From Chat Bar"), description="The Chat Bar is the line above the chat prompt.")

            with it("should change only the paragraph under that epic's heading"):
                removed, added = _changed(self.project.written, self.project.text(MAP_FILE))
                expect((len(removed), added)).to(equal((1, ["The Chat Bar is the line above the chat prompt."])))

            with it("should show the epic's new description"):
                epic = _part_named(self.shown, "Move Work Forward From Chat Bar")
                expect(epic["description_text"]).to(equal("The Chat Bar is the line above the chat prompt."))

        with context("with a sub-epic given a description"):
            with before.all:
                self.project = _snapshot_project()
                self.project.call("epic.edit_description", **self.project.named("Integrate Practice Content Editor Apps In Chat Bar"), description="Requested (2026-11-12): the chat bar opens the editor apps.")

            with it("should add only the paragraph under that sub-epic's heading"):
                removed, added = _changed(self.project.written, self.project.text(MAP_FILE))
                expect((removed, [line for line in added if line])).to(equal(([], ["Requested (2026-11-12): the chat bar opens the editor apps."])))

    # (S) Refactor Story UI App To Web Domain Access: increments are edited through the story map and kept in its thin
    # slice.
    with context("sliced into increments by the thin slice beside it"):
        with before.all:
            self.shown = _sliced_project().call("story-map.show", file=MAP_FILE)

        with it("should show its increments in order"):
            expect([increment["name"] for increment in self.shown["increments"]]).to(equal(["Built Today", "Integrate Practice Content Editor Apps", "Maybe Later"]))

        # Card 8b9213ee7496: an increment the map does not hold was refused naming the epics, which no increment path
        # is under.
        with context("that renames an increment the map does not hold"):
            with before.all:
                project = _sliced_project()
                self.renaming = _failure(lambda: project.call("increment.rename", file=MAP_FILE, read_path="increments/nosuch", name="Anything"))

            with it("should name the increments the map holds"):
                expect(lambda: _again(self.renaming)).to(raise_error(StoryNodeNotFound, contain("under increments the map holds increments/built-today, increments/integrate-practice-content-editor-apps, increments/maybe-later")))

        with it("should show each increment's description, its outcome and slicing notes"):
            expect(self.shown["increments"][1]["description_text"]).to(contain("**Outcome:** the board and the chat bar open the Story UI editor"))

        with it("should show the stories each increment delivers"):
            expect(self.shown["increments"][1]["stories"]).to(contain(_subject(_part_named(self.shown, "Open Story UI Side Panel From Chat Bar"))))

        with context("with an increment added and given a story"):
            with before.all:
                self.project = _sliced_project()
                self.project.call("story-map.new_increment", file=MAP_FILE, name="Edit Story Maps In Story UI")
                self.story_ui_story = self.project.named("Open Story UI Side Panel From Chat Bar")
                self.added = self.project.call("increment.add_story", **self.project.named("Edit Story Maps In Story UI"), story=self.story_ui_story)

            with it("should write the increment after the last one in thin-slice.md"):
                expect(self.project.text(THIN_SLICE_FILE)).to(contain("### Increment 3: Edit Story Maps In Story UI\n\n**Stories in this increment:**\n\n- *Open Story UI Side Panel From Chat Bar*\n"))

            with it("should take the story off the increment that delivered it"):
                expect(self.added["increments"][1]["stories"]).not_to(contain(self.story_ui_story))

            with it("should take only that story's line out of the rest of thin-slice.md"):
                removed, _ = _changed(THIN_SLICE, self.project.text(THIN_SLICE_FILE))
                expect(removed).to(equal(["- *Open Story UI Side Panel From Chat Bar*"]))

        # B7 of card 5257b958bc64, for increments: an add takes its place, as an epic's does, in one edit.
        with context("with an increment added before the second increment"):
            with before.all:
                self.project = _sliced_project()
                second = self.project.named("Integrate Practice Content Editor Apps")["read_path"]
                self.added = self.project.call("story-map.new_increment", file=MAP_FILE, name="Edit Story Maps In Story UI", before=second)

            with it("should answer the increment between the first and the one it was added before"):
                expect([increment["name"] for increment in self.added["increments"]]).to(equal(["Built Today", "Edit Story Maps In Story UI", "Integrate Practice Content Editor Apps", "Maybe Later"]))

            with it("should write the increment just before that one in thin-slice.md"):
                text = self.project.text(THIN_SLICE_FILE)
                expect(text.index("Edit Story Maps In Story UI") < text.index("Integrate Practice Content Editor Apps") and text.index("Built Today") < text.index("Edit Story Maps In Story UI")).to(be_true)

        # Card abbd0dab7a06: the Story UI adds a story on a card in an increment's lane, then gives the new story to that
        # increment, so it stays in the lane it was added in.
        with context("with a story added and given at once to an increment"):
            with before.all:
                self.project = _sliced_project()
                sub_epic = self.project.named("Integrate Practice Content Editor Apps In Chat Bar")
                added = self.project.call("epic.new_story", **sub_epic, name="Close Story UI Side Panel")
                self.story = _subject(_part_named(added, "Close Story UI Side Panel"))
                self.delivered = self.project.call("increment.add_story", **self.project.named("Integrate Practice Content Editor Apps"), story=self.story)

            with it("should answer the increment delivering the new story"):
                expect(_part_named(self.delivered, "Integrate Practice Content Editor Apps")["stories"]).to(contain(self.story))

            with it("should write the new story's line in that increment of thin-slice.md"):
                _, added = _changed(THIN_SLICE, self.project.text(THIN_SLICE_FILE))
                expect(added).to(equal(["- *Close Story UI Side Panel*"]))

        # Card 8c4f4cd7570e: the Story UI drops a story on another increment and straight back, as a person does. An
        # increment edit writes only the story's bullet lines in the thin slice, never the whole map and thin slice.
        with context("with a story moved to another increment and straight back"):
            with before.all:
                self.project = _sliced_project()
                self.written = self.project.text(MAP_FILE)
                story = self.project.named("Open Story UI Side Panel From Chat Bar")
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.project.call("increment.add_story", **self.project.named("Maybe Later"), story=story)
                    self.moved = self.project.text(THIN_SLICE_FILE)
                    self.back = self.project.call("increment.add_story", **self.project.named("Integrate Practice Content Editor Apps"), story=story)

            with it("should write the story's line under the increment it was dropped on, taking it from the one that delivered it"):
                expect(_changed(THIN_SLICE, self.moved)).to(equal((["- *Open Story UI Side Panel From Chat Bar*"], ["- *Open Story UI Side Panel From Chat Bar*"])))

            # Card d18804959547: an increment edit is taken onto the knowledge graph's nodes.
            with it("should take each drop onto the knowledge graph without reading the files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should write the thin slice as it was once the story is back"):
                expect(self.project.text(THIN_SLICE_FILE)).to(equal(THIN_SLICE))

            with it("should leave story-map.md as it was written"):
                expect(self.project.text(MAP_FILE)).to(equal(self.written))

            with it("should answer the map with the story delivered by the increment it is back in"):
                expect(self.back["increments"][1]["stories"]).to(contain(_subject(_part_named(self.back, "Open Story UI Side Panel From Chat Bar"))))

        with context("with a story taken out of its increment"):
            with before.all:
                self.project = _sliced_project()
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.shown = self.project.call("increment.remove_story", **self.project.named("Maybe Later"), story=self.project.named("Trace Story Through Artifacts"))

            with it("should take only that story's line out of thin-slice.md"):
                expect(_changed(THIN_SLICE, self.project.text(THIN_SLICE_FILE))).to(equal((["- *Trace Story Through Artifacts*"], [])))

            with it("should take it onto the knowledge graph without reading the files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should answer the map with the increment delivering no story"):
                expect(self.shown["increments"][2]["stories"]).to(equal([]))

        # Card 37b1f6022747: the Story UI drags an increment before another. The move writes only the increments' lines in
        # the thin slice, each heading numbered again in order, never the whole map and thin slice.
        with context("with an increment moved before another"):
            with before.all:
                self.project = _sliced_project()
                moved, other = self.project.named("Maybe Later"), self.project.named("Integrate Practice Content Editor Apps")
                self.written = self.project.text(MAP_FILE)
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.moved = self.project.call("increment.move_before", **moved, other=other)

            with it("should take it onto the knowledge graph without reading the files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should answer the map with the increment before the other"):
                expect([increment["name"] for increment in self.moved["increments"]]).to(equal(["Built Today", "Maybe Later", "Integrate Practice Content Editor Apps"]))

            with it("should write the increment's lines before the other's in thin-slice.md"):
                expect(self.project.text(THIN_SLICE_FILE)).to(contain("### Increment 1: Maybe Later\n\n**Stories in this increment:**\n\n- *Trace Story Through Artifacts*\n\n### Increment 2: Integrate Practice Content Editor Apps\n"))

            with it("should number each increment's heading in order"):
                expect([line for line in self.project.text(THIN_SLICE_FILE).splitlines() if line.startswith("### ")]).to(equal(["### Increment 0: Built Today", "### Increment 1: Maybe Later", "### Increment 2: Integrate Practice Content Editor Apps"]))

            with it("should leave story-map.md as it was written"):
                expect(self.project.text(MAP_FILE)).to(equal(self.written))

        # Two drops at once: the second call shows the map before the first call's increment edit is saved, so the map
        # it edits still has the story where it was. Its edit is made on the thin slice as the first call left it.
        with context("with a story given to an increment by a call shown before another call's increment edit saved"):
            with before.all:
                self.project = _sliced_project()
                story = self.project.named("Open Story UI Side Panel From Chat Bar")
                stale = StoryMap.load(MAP_FILE, call=ToolCall({}, self.project.root))
                staying = next(increment for increment in stale.increments if increment.name == "Integrate Practice Content Editor Apps")
                self.project.call("increment.add_story", **self.project.named("Maybe Later"), story=story)
                staying.add_story(stale.part_with(story["read_path"]))

            with it("should deliver the story in the increment the later call gave it to"):
                expect(self.project.text(THIN_SLICE_FILE)).to(equal(THIN_SLICE))

        with context("with an increment renamed"):
            with before.all:
                self.project = _sliced_project()
                self.project.call("increment.rename", **self.project.named("Maybe Later"), name="Later")

            with it("should change only its heading in thin-slice.md"):
                expect(_changed(THIN_SLICE, self.project.text(THIN_SLICE_FILE))).to(equal((
                    ["### Increment 2: Maybe Later"],
                    ["### Increment 2: Later"],
                )))

        # Seen on main, 2026-12-08: an increment renamed in the Story UI was refused as rewriting thin-slice.md beyond the
        # edit, since the thin slice's own drawing beside it was taken for a second story map holding the increment.
        with context("with an increment renamed in a thin slice drawn beside it"):
            with before.all:
                self.project = _sliced_project()
                drawing = self.project.root / ".context" / "thin-slice.drawio"
                stories = Stories(fidelity="story_map")
                stories.work_in(Sessions(self.project.root).named("checkout-flow").practices["stories"])
                drawing.write_text(stories.fidelities.current.render_files("drawio", [str(self.project.root / THIN_SLICE_FILE)], "markdown").content, encoding="utf-8")
                self.project.refreshed([drawing, self.project.root / THIN_SLICE_FILE])
                self.by_hand = self.project.text(THIN_SLICE_FILE)
                self.project.call("increment.rename", **self.project.named("Maybe Later"), name="Later")

            with it("should change only its heading in thin-slice.md"):
                expect(_changed(self.by_hand, self.project.text(THIN_SLICE_FILE))).to(equal((
                    ["### Increment 2: Maybe Later"],
                    ["### Increment 2: Later"],
                )))

        with context("with an increment renamed to a name typed with non-breaking and trailing spaces"):
            with before.all:
                self.project = _sliced_project()
                self.project.call("increment.rename", **self.project.named("Maybe Later"), name="\xa0Much\xa0Later \xa0")

            with it("should save its name as plain text in thin-slice.md"):
                expect(self.project.text(THIN_SLICE_FILE)).to(match(r"### Increment 2: Much Later( <!--|\n)"))

        # A name that breaks onto another line is not written on the increment's own lines, so the edit is refused and
        # the thin slice left as it was.
        with context("with an increment renamed to a name that writes another increment's heading"):
            with before.all:
                self.project = _sliced_project()
                self.identified = self.project.text(THIN_SLICE_FILE)
                self.renaming = _failure(lambda: self.project.call("increment.rename", **self.project.named("Maybe Later"), name="Later\n\n### Increment 9: Split Off"))

            with it("should refuse the edit, its own lines not writing it"):
                expect(lambda: _again(self.renaming)).to(raise_error(StoryMapEditRefused, contain("cannot write this edit on its own lines yet")))

            with it("should put the thin slice back as it was"):
                expect(self.project.text(THIN_SLICE_FILE)).to(equal(self.identified))

    # (S) Refactor Story UI App To Web Domain Access: a scenario file is edited through the story model too.
    with context("opened on a scenario file"):
        with before.all:
            self.project, self.written, self.shown, self.story = _scenario_project()
            self.trace = self.project.story_at(self.shown, "Trace Story Through Artifacts")["scenarios"][0]

        with it("should take edits"):
            expect(self.shown["refusal"]).to(equal(""))

        with it("should show the story's scenarios"):
            expect([scenario["name"] for scenario in self.story["scenarios"]]).to(contain("An edit is saved in the story map file and rendered to the chosen formats"))

        with context("with a story's description edited"):
            with before.all:
                self.project, self.written, _, story = _scenario_project()
                # Only the count is kept: the mock's recorded calls hold the map made, and with it the graph, which
                # the let-go of the graph at the end of the file then found still held.
                with patch.object(GraphStoryMap, "story_map", autospec=True, side_effect=GraphStoryMap.story_map) as made:
                    self.described = self.project.call("story.edit_description", **_subject(story), description="The Story UI app reaches the story model through the web domain access pattern.")
                self.made = made.call_count

            with it("should answer the map with the story on it"):
                expect(self.project.story_at(self.described, "Refactor Story UI App To Web Domain Access")["name"]).to(equal("Refactor Story UI App To Web Domain Access"))

            # The setup showed the map before the edit, and the edit takes the map that show kept, while the graph has
            # changed in nothing since (card f630740e1c89): the map is made once, to read the edit back.
            with it("should make the map from the graph once, to read the edit back, the edit taking the map shown before it"):
                expect(self.made).to(equal(1))

        with context("with a step added to a scenario"):
            with before.all:
                self.project, self.written, _, story = _scenario_project()
                self.project.call("scenario.new_step", **_subject(story["scenarios"][0]), step_type="then", text="the story map file keeps its other lines")

            with it("should write the step under that scenario, ending the step above it in a line break, and change nothing else"):
                # Card 890959b3ddf7: the step above was left without the two spaces that end a markdown line, so it ran
                # into the new one.
                removed, added = _changed(self.written, self.project.text(SCENARIO_FILE))
                # The scenario ends with a Then, so a Then added is chained onto it as an And (card 27a56b0a00bc).
                expect((removed, added)).to(equal((removed, [removed[0].rstrip() + "  ", "  *And* the story map file keeps its other lines"])))
                expect(len(removed)).to(equal(1))

        # Seen on main, 2026-12-08 (chat fix): the second step added to a Given + But scenario was written above the
        # first, the answer left it out, and the steps' paths no longer followed the file.
        with context("with two steps added one after the other to a scenario of a Given and a But"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(GIVEN_BUT_FILE, GIVEN_BUT)
                shown = self.project.call("story-map.show", file=GIVEN_BUT_FILE)
                scenario = self.project.story_at(shown, "Open Story UI Side Panel From Chat Bar")["scenarios"][0]
                self.project.call("scenario.new_step", **_subject(scenario), step_type="when", text="the chat bar shows its status row")
                self.answered = self.project.call("scenario.new_step", **_subject(scenario), step_type="then", text="the status row shows the failure icon in red")
                self.steps = self.project.story_at(self.answered, "Open Story UI Side Panel From Chat Bar")["scenarios"][0]["steps"]

            with it("should write the steps in the order they were added, after the But"):
                lines = [line.strip() for line in self.project.text(GIVEN_BUT_FILE).splitlines() if line.startswith("*")]
                expect(lines).to(equal(["*Given* a call failed in this chat", "*But* nobody sent it to be fixed", "*When* the chat bar shows its status row", "*Then* the status row shows the failure icon in red"]))

            with it("should end each step line a step was added after in a line break, the last in none, and leave the Given as written"):
                lines = [line for line in self.project.text(GIVEN_BUT_FILE).splitlines() if line.startswith("*")]
                expect([line.endswith("  ") for line in lines]).to(equal([False, True, True, False]))

            with it("should answer every step of the scenario, in the file's order"):
                expect([step["text"] for step in self.steps]).to(equal(["a call failed in this chat", "the chat bar shows its status row", "the status row shows the failure icon in red"]))

            with it("should give each step its own path"):
                expect(len({step["read_path"] for step in self.steps})).to(equal(3))

        with context("with an And chained onto a step"):
            with before.all:
                self.project, self.written, _, story = _scenario_project()
                step = story["scenarios"][0]["steps"][0]
                self.step_text = step["text"]
                self.chained = self.project.call("step.new_continuation", **_subject(step), keyword="and", text="the story map file keeps its other lines")

            with it("should write the And line under that step and change nothing else"):
                removed, added = _changed(self.written, self.project.text(SCENARIO_FILE))
                expect((removed, [line.strip() for line in added])).to(equal(([], ["*And* the story map file keeps its other lines"])))

            with it("should show the And chained onto the step, not as a step of its own"):
                step = self.project.story_at(self.chained, "Refactor Story UI App To Web Domain Access")["scenarios"][0]["steps"][0]
                expect([chained["text"] for chained in step["ands"]][-1:]).to(equal(["the story map file keeps its other lines"]))

        # (S) Refactor Story UI App To Web Domain Access: a scenario's example rows are edited through each example.
        with it("should show each example row by the file and identity its own tools take"):
            expect(self.trace["examples"][0]["file"]).to(equal(SCENARIO_FILE))

        with it("should show each example row's fields as its table holds them"):
            expect(self.trace["examples"][0]["row"]).to(equal({"example": "example-1", "violation": "Ticket Archive name", "file": ".context/story-map.md", "lines": "86 to 88", "story": "Ticket Archive"}))

        with context("with an example's field edited"):
            with before.all:
                self.project, self.written, shown, _ = _scenario_project()
                trace = self.project.story_at(shown, "Trace Story Through Artifacts")["scenarios"][0]
                self.edited = self.project.call("example.edit_field", **_subject(trace["examples"][0]), field="lines", text="86 to 90")

            with it("should change only that example's row"):
                expect(_changed(self.written, self.project.text(SCENARIO_FILE))).to(equal((
                    ["| Ticket Archive name | .context/story-map.md | 86 to 88 | Ticket Archive |"],
                    ["| Ticket Archive name | .context/story-map.md | 86 to 90 | Ticket Archive |"],
                )))

            with it("should answer the example as its file now holds it"):
                trace = self.project.story_at(self.edited, "Trace Story Through Artifacts")["scenarios"][0]
                expect(trace["examples"][0]["row"]["lines"]).to(equal("86 to 90"))

        with context("with a field its example's row does not have edited"):
            with before.all:
                self.editing = _failure(lambda: self.project.call("example.edit_field", **_subject(self.trace["examples"][0]), field="owner", text="Person"))

            with it("should refuse a column the example's row does not have"):
                expect(lambda: _again(self.editing)).to(raise_error(StoryMapEditRefused, contain("has no owner column")))

        # (S) Edit Example Fields: a row its table names by its place has no cell to write a new name in.
        with context("with an example its table names by its place renamed through its example cell"):
            with before.all:
                self.project, self.written, shown, _ = _scenario_project()
                trace = self.project.story_at(shown, "Trace Story Through Artifacts")["scenarios"][0]
                self.renaming = _failure(lambda: self.project.call("example.edit_field", **_subject(trace["examples"][0]), field="example", text="archive name"))

            with it("should refuse the rename, saying the table has no column that names it"):
                expect(lambda: _again(self.renaming)).to(raise_error(StoryMapEditRefused, contain("example-1 is named by its place in its table")))

            with it("should leave the file as it was"):
                expect(self.project.text(SCENARIO_FILE)).to(equal(self.written))

    # (S) Refactor Story UI App To Web Domain Access: an example named by its example column is renamed in that cell.
    with context("opened on a scenario file whose examples are named"):
        with context("with an example renamed through its example column"):
            with before.all:
                self.project, scenario = _named_examples_project()
                self.renamed = self.project.call("example.edit_field", **_subject(scenario["examples"][1]), field="example", text="stopped")

            with it("should change only that cell of its row"):
                expect(_changed(NAMED_EXAMPLES, self.project.text(NAMED_EXAMPLES_FILE))).to(equal((["| not running | not running |"], ["| stopped | not running |"])))

            with it("should name the example by its new name"):
                scenario = self.project.story_at(self.renamed, "Open Story UI Side Panel From Chat Bar")["scenarios"][0]
                expect([example["name"] for example in scenario["examples"]]).to(equal(["not installed", "stopped", "running"]))

        with context("with an example removed"):
            with before.all:
                self.project, scenario = _named_examples_project()
                self.project.call("example.remove", **_subject(scenario["examples"][1]))

            with it("should take only that example's row out of the file"):
                expect(_changed(NAMED_EXAMPLES, self.project.text(NAMED_EXAMPLES_FILE))).to(equal((["| not running | not running |"], [])))

        # Card af5f9589588c: 37 scenarios files write "#### Examples" under "#### Scenario Outline"; the row was looked for
        # only up to that heading, so none was found and example.remove wrote nothing.
        with context("with an example removed under an Examples heading as high as its outline's"):
            with before.all:
                self.project, scenario = _named_examples_project(LEVEL_EXAMPLES)
                self.project.call("example.remove", **_subject(scenario["examples"][1]))

            with it("should take only that example's row out of the file"):
                expect(_changed(LEVEL_EXAMPLES, self.project.text(NAMED_EXAMPLES_FILE))).to(equal((["| not running | start button |"], [])))

        with context("with an example's field edited under an Examples heading as high as its outline's"):
            with before.all:
                self.project, scenario = _named_examples_project(LEVEL_EXAMPLES)
                self.project.call("example.edit_field", **_subject(scenario["examples"][1]), field="shown", text="restart button")

            with it("should change only that cell of its row"):
                expect(_changed(LEVEL_EXAMPLES, self.project.text(NAMED_EXAMPLES_FILE))).to(equal((["| not running | start button |"], ["| not running | restart button |"])))

    # (S) Refactor Story UI App To Web Domain Access: acceptance-test files are linked, not edited.
    with context("whose story has an acceptance-test file in the session"):
        with before.all:
            self.project = StoryMapProject.fresh()
            # The map checks only the files of the nodes it shows at its own level, so the story test, a story's own
            # file, is read as the tool that writes it reads it back.
            self.project.write(STORY_TEST_FILE, STORY_TEST)
            ToolCall({}, self.project.root).session.session_graph.read_again([self.project.root / STORY_TEST_FILE])
            self.shown = self.project.call("story-map.show", file=MAP_FILE)
            self.loaded = StoryMap.load(MAP_FILE, call=ToolCall({}, self.project.root))

        with it("should load for an edit the map the knowledge graph built of the file, its story linked to that file"):
            story = next(story for story in self.loaded.descendants.stories() if story.name == "Open Story UI Side Panel From Chat Bar")
            expect(story.story_test_files).to(equal([STORY_TEST_FILE]))

        with it("should link the story to that file"):
            expect(self.project.story_at(self.shown, "Open Story UI Side Panel From Chat Bar")["acceptance_tests"]).to(equal([STORY_TEST_FILE]))

        with it("should link no other story to it"):
            expect(self.project.story_at(self.shown, "Trace Story Through Artifacts")["acceptance_tests"]).to(equal([]))

    # (S) Open Story UI On Ticket Scope: the story map says which part of it the ticket's session covers.
    with context("listing every heading on the line after another's, its last story moved before a story of another epic, then that story's old epic removed (card 0d9abe774e6d)"):
        with before.all:
            self.project = StoryMapProject.fresh(LISTED_EPICS_MAP)
            self.project.call("story.move_before", **self.project.named("Wrap Book"), other=self.project.named("Add Book"))
            self.moved = self.project.text(MAP_FILE)
            self.project.call("epic.remove", **self.project.named("Gift Wrap"))

        with it("should keep its old epic's heading, moving only its own line to just before that story"):
            expect(self.moved).to(equal("# (E) Sell Books\n## (E) Pay\n### (S) Shopper --> Pay By Card\n## (E) Fill Cart\n### (S) Shopper --> Wrap Book\n### (S) Shopper --> Add Book\n## (E) Gift Wrap\n"))

        with it("should then take out the old epic's heading alone"):
            expect(self.project.text(MAP_FILE)).to(equal("# (E) Sell Books\n## (E) Pay\n### (S) Shopper --> Pay By Card\n## (E) Fill Cart\n### (S) Shopper --> Wrap Book\n### (S) Shopper --> Add Book\n"))

    with context("opened in a session whose ticket links its stories"):
        with before.all:
            self.project = StoryMapProject.fresh(SPACED_MAP)
            self.project.write(IDEA_FILE, f"# Checkout flow\n\n{_LINKED_KANBAN}\n\n{_LINKED_STORY_UI}\n")
            self.shown = self.project.call("story-map.open_in_session")

        with it("should scope the map to the stories the session links and the epics above them, in map order"):
            expect(self.shown["scope"]).to(equal([_in_map(_WORK_FORWARD), _in_map(_EDITOR_APPS), _in_map(f"{_EDITOR_APPS}/open-story-ui-side-panel-from-chat-bar"), _in_map(f"{_EDITOR_APPS}/open-kanban-side-panel-from-chat-bar")]))

        with it("should answer its scope from the knowledge graph as the map was shown, reading nothing into it again"):
            loaded = StoryMap.load(MAP_FILE, call=ToolCall({}, self.project.root))
            with patch.object(GraphReads, "current", side_effect=AssertionError("the graph was made current again for the scope")):
                expect([part.read_path for part in loaded.scope]).to(equal([_WORK_FORWARD, _EDITOR_APPS, f"{_EDITOR_APPS}/open-story-ui-side-panel-from-chat-bar", f"{_EDITOR_APPS}/open-kanban-side-panel-from-chat-bar"]))

    with context("opened in a session whose ticket links a story renamed through story.rename"):
        with before.all:
            self.project = StoryMapProject.fresh(SPACED_MAP)
            self.project.write(IDEA_FILE, f"# Checkout flow\n\n{_LINKED_STORY_UI}\n")
            self.project.call("story.rename", **self.project.named("Open Story UI Side Panel From Chat Bar"), name="Open Story UI Beside The Chat")
            self.shown = self.project.call("story-map.open_in_session")

        with it("should link the ticket's heading to the story's new path"):
            expect(self.project.text(IDEA_FILE)).to(contain(f"## Story: [Open Story UI Side Panel From Chat Bar](#{_EDITOR_APPS}/open-story-ui-beside-the-chat)\n"))

        with it("should scope the map to that story under its new name"):
            expect(self.shown["scope"]).to(equal([_in_map(_WORK_FORWARD), _in_map(_EDITOR_APPS), _in_map(f"{_EDITOR_APPS}/open-story-ui-beside-the-chat")]))

    with context("opened in a session whose ticket links a story renamed on the map by hand since"):
        with before.all:
            project = StoryMapProject.fresh(SPACED_MAP.replace("Open Story UI Side Panel From Chat Bar", "Open Story UI Beside The Chat"))
            project.write(IDEA_FILE, f"# Checkout flow\n\n{_LINKED_STORY_UI}\n")
            self.shown = project.call("story-map.open_in_session")

        with it("should scope the map to none of its stories, since no story stands at the path the ticket links"):
            expect(self.shown["scope"]).to(equal([]))

    with context("opened in a session whose ticket names a story in words alone"):
        with before.all:
            self.project = StoryMapProject.fresh(SPACED_MAP)
            self.project.write(IDEA_FILE, "# Checkout flow\n\n## Story: Open Kanban Side Panel From Chat Bar\n")
            self.shown = self.project.call("story-map.open_in_session")

        with it("should scope the map to none of its stories, since a name is no link"):
            expect(self.shown["scope"]).to(equal([]))

        with it("should leave the heading as the person wrote it"):
            expect(self.project.text(IDEA_FILE)).to(contain("## Story: Open Kanban Side Panel From Chat Bar\n"))

    with context("opened in a session that names no story"):
        with before.all:
            self.shown = self.read_only.shown

        with it("should scope the map to none of its stories, so the whole map shows"):
            expect(self.shown["scope"]).to(equal([]))

    with context("asked to write a format it does not write"):
        with before.all:
            project = self.read_only.project
            self.choosing = _failure(lambda: project.choose("python", True))

        with it("should refuse a format the story map does not write"):
            expect(lambda: _again(self.choosing)).to(raise_error(FormatNotOfferedError, contain("does not write python")))

    # Scout-3 (card c54890a386d5): two edits of one map at once, the Story UI and an agent, each shown before the other
    # saved. Neither edit may be lost: the later one is made on the map as the earlier one left it.
    with context("edited by a call shown before another call's edit saved"):
        with before.all:
            self.project = StoryMapProject.fresh()
            kanban, trace = self.project.named("Open Kanban Side Panel From Chat Bar"), self.project.named("Trace Story Through Artifacts")
            stale = StoryMap.load(MAP_FILE, call=ToolCall({}, self.project.root)).part_with(kanban["read_path"])
            self.project.call("story.edit_description", **trace, description="Traced end to end.")
            stale.rename("Open Kanban Beside The Chat")

        with it("should keep the other call's edit in the map's file"):
            expect(self.project.text(MAP_FILE)).to(contain("Traced end to end."))

        with it("should save the edit made on the map shown before"):
            expect(self.project.text(MAP_FILE)).to(contain("Open Kanban Beside The Chat"))

    # Scout-10 (card 6b4bfbcece20): a story map file holding headings the knowledge graph did not read, as the graph did
    # that placed two sub-epics in the board's story ui spec files. Showing the map, or editing it, must not drop them.
    with context("holding an epic the knowledge graph did not read, whose parts carry no identity yet"):
        with before.all:
            self.project = StoryMapProject.fresh(_laid_out(PAYING_MAP))
            self.written = self.project.text(MAP_FILE)
            with patch.object(GraphStoryMap, "story_map", _pay_for_orders_unread):
                self.project.call("story-map.show", file=MAP_FILE)

        with it("should write nothing to the file when it is shown"):
            expect(self.project.text(MAP_FILE)).to(equal(self.written))

    with context("holding an epic the knowledge graph did not read, edited"):
        with before.all:
            self.project = StoryMapProject.fresh(_laid_out(PAYING_MAP))
            self.written = self.project.text(MAP_FILE)
            with patch.object(GraphStoryMap, "story_map", _pay_for_orders_unread):
                trace = self.project.named("Trace Story Through Artifacts")
                self.renaming = _failure(lambda: self.project.call("story.rename", **trace, name="Trace A Story"))

        # Card d18804959547: a rename writes only the heading of the node renamed, so it drops no line of the file.
        with it("should rename the story"):
            expect(lambda: _again(self.renaming)).not_to(raise_error(StoryMapEditRefused))

        with it("should change only the renamed story's heading, keeping the headings the knowledge graph did not read"):
            expect(_changed(self.written, self.project.text(MAP_FILE))).to(equal((
                ["### (S) Person --> Trace Story Through Artifacts"],
                ["### (S) Person --> Trace A Story"],
            )))

    with context("whose scenario file declares named example tables, shown for the first time"):
        with before.all:
            self.project = StoryMapProject.fresh()
            self.written = self.project.copy(CHAT_BAR_SCENARIOS, SCENARIO_FILE)
            self.project.call("story-map.show", file=SCENARIO_FILE)

        with it("should change no line of the file, every example row kept"):
            expect(_changed(self.written, self.project.text(SCENARIO_FILE))).to(equal(([], [])))

    with context("holding two sibling sub-epics of one name, a story beside them renamed"):
        with before.all:
            self.project = StoryMapProject.fresh(TWIN_SUB_EPICS_MAP)
            trace = self.project.named("Trace Story Through Artifacts")
            self.refused = _failure(lambda: self.project.call("story.rename", **trace, name="Trace A Story"))
            self.written = self.project.text(MAP_FILE)

        with it("should save the rename"):
            expect(self.refused).to(equal(None))

        with it("should keep both sub-epics in the file"):
            expect(_lines_starting(self.written, "## (E) ew")).to(equal(2))


    # Exploratory testing, quill-03: a person gave a story, by hand, the name of a story under another sub-epic; the
    # graph read the two as one, so show answered both with the first's identity and refused the edit. Card
    # 4e8b08c5fa71 makes two stories of one name under two sub-epics two nodes, at two paths, so show answers both
    # with their own paths and the edit is saved.
    with context("holding two stories a person gave one name by hand, under two sub-epics"):
        with before.all:
            self.project = StoryMapProject.fresh(ORDERS_MAP.replace("Refund Card Payment", "Submit Order 1"))
            self.shown = self.project.call("story-map.show", file=MAP_FILE)
            self.editing = _failure(lambda: self.project.call("story.edit_description", **self.project.named("Submit Order 1"), description="Desc for submit."))

        with it("should say on show that an edit is saved"):
            expect(self.shown["refusal"]).to(equal(""))


        with it("should save the edit"):
            _again(self.editing)
            expect(self.project.text(MAP_FILE)).to(contain("Submit Order 1\n\nDesc for submit."))

        with it("should keep both stories in the file"):
            expect(_lines_starting(self.project.text(MAP_FILE), "### (S) Customer --> Submit Order 1")).to(equal(2))

    # Card e605f0e0bcc3: an edit changes the knowledge graph's nodes, and the save writes every file holding a changed
    # node. Scout-6 (94024ddb31e4): a story's name across the story map and its scenarios file.
    with context("whose story is renamed on the map, its scenarios file beside it"):
        with before.all:
            self.project, _, _, _ = _scenario_project()
            self.scenarios = self.project.text(SCENARIO_FILE)
            self.project.call("story.rename", **self.project.named("Trace Story Through Artifacts"), name="Follow Story Through Artifacts")

        with it("should rename the story's heading in its scenarios file, at the level it was written"):
            expect(_lines_starting(self.project.text(SCENARIO_FILE), "## Story: Follow Story Through Artifacts")).to(equal(1))

        with it("should leave the scenarios file's other lines as they were"):
            expect(_changed_lines(self.scenarios, self.project.text(SCENARIO_FILE))).to(equal(1))

    # Card 13ae4a805e89: a story linked on the map to its heading in its scenarios file kept the link's anchor on the old
    # heading once renamed, so the link led to no heading.
    with context("whose story is renamed on the map, the map linking it to its heading in its scenarios file"):
        with before.all:
            linked = HAND_WRITTEN_MAP.replace("### (S) Person --> Trace Story Through Artifacts", f"### (S) Person --> [Trace Story Through Artifacts](../{SCENARIO_FILE}#story-trace-story-through-artifacts)")
            self.project = StoryMapProject.fresh(linked)
            self.project.copy(CHAT_BAR_SCENARIOS, SCENARIO_FILE)
            self.project.call("story.rename", **self.project.named("Trace Story Through Artifacts"), name="Follow Story Through Artifacts")

        with it("should rename the story's heading in its scenarios file"):
            expect(_lines_starting(self.project.text(SCENARIO_FILE), "## Story: Follow Story Through Artifacts")).to(equal(1))

        with it("should link the story on the map to its renamed heading"):
            expect(self.project.text(MAP_FILE)).to(contain(f"[Follow Story Through Artifacts](../{SCENARIO_FILE}#story-follow-story-through-artifacts)"))

    with context("whose story is renamed on the map, then its scenarios file shown"):
        with before.all:
            self.project, _, _, _ = _scenario_project()
            self.project.call("story.rename", **self.project.named("Trace Story Through Artifacts"), name="Follow Story Through Artifacts")
            self.written = self.project.text(SCENARIO_FILE)
            self.shown = self.project.call("story-map.show", file=SCENARIO_FILE)

        with it("should show the scenarios file with the story's new name"):
            expect(_part_named(self.shown, "Follow Story Through Artifacts")["name"]).to(equal("Follow Story Through Artifacts"))

        with it("should write nothing more on that show"):
            expect(self.project.text(SCENARIO_FILE)).to(equal(self.written))

    with context("whose story is renamed from its scenarios file"):
        with before.all:
            self.project, _, _, _ = _scenario_project()
            self.project.call("story.rename", **self.project.named("Trace Story Through Artifacts", SCENARIO_FILE), name="Follow Story Through Artifacts")

        with it("should rename the story's heading in its scenarios file"):
            expect(_lines_starting(self.project.text(SCENARIO_FILE), "## Story: Follow Story Through Artifacts")).to(equal(1))

        # Card c5873405647e: an edit of a story's heading on the map links it to its scenarios file.
        with it("should rename the story on the story map, linked to its scenarios file"):
            expect(self.project.text(MAP_FILE)).to(contain(f"--> [Follow Story Through Artifacts](../{SCENARIO_FILE}#story-follow-story-through-artifacts)\n"))

    with context("whose sub-epic is renamed on the map, its scenarios file beside it"):
        with before.all:
            self.project, _, _, _ = _scenario_project()
            self.project.call("epic.rename", **self.project.named("Integrate Practice Content Editor Apps In Chat Bar"), name="Integrate Editor Apps In Chat Bar")

        with it("should rename the sub-epic's heading in its scenarios file, moved to the folder of its new path"):
            moved = SCENARIO_FILE.replace("/integrate-practice-content-editor-apps-in-chat-bar/", "/integrate-editor-apps-in-chat-bar/")
            expect(_lines_starting(self.project.text(moved), "# Sub-epic: Integrate Editor Apps In Chat Bar")).to(equal(1))

    # Scout-7 (1a4fb9bcfb5d): a story removed from the map leaves the increment that delivered it.
    with context("whose story is removed while an increment delivers it"):
        with before.all:
            self.project = _sliced_project()
            self.project.call("story.remove", **self.project.named("Trace Story Through Artifacts"))

        with it("should take the story's line out of thin-slice.md, and the blank line above it, the file's last"):
            expect(_changed(THIN_SLICE, self.project.text(THIN_SLICE_FILE))).to(equal((["", "- *Trace Story Through Artifacts*"], [])))

        with it("should keep no line of the story under a heading of lines kept from the file"):
            expect(self.project.text(MAP_FILE)).not_to(contain("Kept from this file"))

    # Card 359712e8a55f: the Story UI's Delete on this repository's map, each story's scenarios file beside it, was
    # refused, since the save wrote the scenarios file too and read it back holding the story; it now writes only the
    # removed node's lines.
    with context("opened on a snapshot of this repository's story map, its scenarios file beside it"):
        with context("with a story removed that an increment delivers"):
            with before.all:
                self.project = _snapshot_project()
                self.project.copy(CHAT_BAR_SCENARIOS, SNAPSHOT_SCENARIO_FILE)
                self.scenarios = self.project.text(SNAPSHOT_SCENARIO_FILE)
                story = self.project.named("Open Story UI Side Panel From Chat Bar")
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again, patch.object(FilesWritten, "save", autospec=True, side_effect=FilesWritten.save) as self.rendered:
                    self.removing = _failure(lambda: setattr(self, "shown", self.project.call("story.remove", **story)))

            with it("should save the removal"):
                _again(self.removing)

            # Card d18804959547: a removal takes out only the node's own lines.
            with it("should render no file whole"):
                expect(self.rendered.call_count).to(equal(0))

            with it("should take it off the knowledge graph without reading the files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should take out only the story's heading and the paragraph under it"):
                removed, added = _changed(self.project.written, self.project.text(MAP_FILE))
                expect(([line for line in removed if line], added)).to(equal((["#### (S) Person --> Open Story UI Side Panel From Chat Bar", 'Requested (2026-11-06, "chat band -> story UI side panel"): the chat bar opens the Story UI editor in a side panel on the active session\'s story map. Also Intended (the chat bar, as the CDD Kanban).'], [])))

            with it("should take only the story's line out of the thin slice"):
                removed, added = _changed(self.project.sliced, self.project.text(THIN_SLICE_FILE))
                expect(([line for line in removed if line], added)).to(equal((["- *Open Story UI Side Panel From Chat Bar*"], [])))

            # The person, 2026-12-18: a story removed in one format is removed in every other.
            with it("should take the story's section out of its scenarios file, the other stories kept"):
                expect(["## Story: Open Story UI Side Panel From Chat Bar" in self.project.text(SNAPSHOT_SCENARIO_FILE), len(self.project.text(SNAPSHOT_SCENARIO_FILE).split("## Story:")) == len(self.scenarios.split("## Story:")) - 1]).to(equal([False, True]))

            with it("should answer the map without the story"):
                expect(lambda: self.project.story_at(self.shown, "Open Story UI Side Panel From Chat Bar")).to(raise_error(LookupError))

        with context("with a story added to a sub-epic"):
            with before.all:
                self.project = _snapshot_project()
                self.project.copy(CHAT_BAR_SCENARIOS, SNAPSHOT_SCENARIO_FILE)
                self.scenarios = self.project.text(SNAPSHOT_SCENARIO_FILE)
                self.sub_epic = self.project.named("Integrate Practice Content Editor Apps In Chat Bar")
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again, patch.object(FilesWritten, "save", autospec=True, side_effect=FilesWritten.save) as self.rendered:
                    self.adding = _failure(lambda: setattr(self, "shown", self.project.call("epic.new_story", **self.sub_epic, name="Close Story UI Side Panel")))

            with it("should save the new story"):
                _again(self.adding)

            # Card d18804959547: an addition puts in only the node's own lines.
            with it("should render no file whole"):
                expect(self.rendered.call_count).to(equal(0))

            with it("should take the new story onto the knowledge graph without reading the map's files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should add only the story's heading, after the sub-epic's last story"):
                removed, added = _changed(self.project.written, self.project.text(MAP_FILE))
                expect((removed, [line for line in added if line])).to(equal(([], ["#### (S) --> Close Story UI Side Panel"])))

            with it("should answer the new story at its path under the sub-epic"):
                expect(self.project.story_at(self.shown, "Close Story UI Side Panel")["read_path"]).to(equal(f"{self.sub_epic['read_path']}/close-story-ui-side-panel"))

            with it("should leave the scenarios file as it was"):
                expect(self.project.text(SNAPSHOT_SCENARIO_FILE)).to(equal(self.scenarios))

        # Card 88a1408cfb86: the tools cover every fact a story's heading holds, so no story needs a hand edit for its actor.
        with context("with a story added to a sub-epic for an actor"):
            with before.all:
                self.project = _snapshot_project()
                self.sub_epic = self.project.named("Integrate Practice Content Editor Apps In Chat Bar")
                self.adding = _failure(lambda: setattr(self, "shown", self.project.call("epic.new_story", **self.sub_epic, name="Close Story UI Side Panel", actor="Chat Bar")))

            with it("should add the story's heading pointing from its actor"):
                _again(self.adding)
                removed, added = _changed(self.project.written, self.project.text(MAP_FILE))
                expect((removed, [line for line in added if line])).to(equal(([], ["#### (S) Chat Bar --> Close Story UI Side Panel"])))

        with context("with a story's actor changed"):
            with before.all:
                self.project = _snapshot_project()
                story = self.project.named("Open Story UI Side Panel From Chat Bar")
                self.changing = _failure(lambda: setattr(self, "shown", self.project.call("story.change_actor", **story, actor="Chat Bar")))

            with it("should write the story's heading pointing from its new actor, and no other line"):
                _again(self.changing)
                removed, added = _changed(self.project.written, self.project.text(MAP_FILE))
                expect((removed, added)).to(equal((["#### (S) Person --> Open Story UI Side Panel From Chat Bar"], ["#### (S) Chat Bar --> Open Story UI Side Panel From Chat Bar"])))

        with context("with a sub-epic added to an epic"):
            with before.all:
                self.project = _snapshot_project()
                self.adding = _failure(lambda: setattr(self, "shown", self.project.call("epic.new_epic", **self.project.named("Move Work Forward From Chat Bar"), name="Close Editor Apps")))

            with it("should add only the sub-epic's heading"):
                _again(self.adding)
                removed, added = _changed(self.project.written, self.project.text(MAP_FILE))
                expect((removed, [line for line in added if line])).to(equal(([], ["## (E) Close Editor Apps"])))

            with it("should answer the map with the new sub-epic last under its epic"):
                expect(_part_named(self.shown, "Move Work Forward From Chat Bar")["epics"][-1]["name"]).to(equal("Close Editor Apps"))

        # Card 81081705c5d7: in the Story UI, an epic added under a sub-epic that holds stories, as its child, stayed on
        # Saving forever.
        with context("with a sub-epic added to a sub-epic that holds stories"):
            with before.all:
                self.project = _snapshot_project()
                with patch.object(GraphReads, "refresh") as self.refreshed:
                    self.adding = _failure(lambda: setattr(self, "shown", self.project.call("epic.new_epic", **self.project.named("Register Agent Toolsets"), name="Register Toolset Packages")))

            with it("should save the new sub-epic"):
                _again(self.adding)

            with it("should read no file again, taking the sub-epic on the graph in place"):
                expect(self.refreshed.called).to(be_false)

            with it("should answer the map with the new sub-epic under the sub-epic"):
                expect([each["name"] for each in _part_named(self.shown, "Register Agent Toolsets")["epics"]]).to(equal(["Register Toolset Packages"]))

            with it("should keep the sub-epic's stories under it"):
                expect([each["name"] for each in _part_named(self.shown, "Register Agent Toolsets")["stories"]]).to(have_length(5))


        # Card 81081705c5d7: the Story UI adds a sub-epic at the head of its epic's row by adding it last, then moving it
        # before the first sub-epic.
        with context("with a sub-epic added to an epic, then moved before its first sub-epic"):
            with before.all:
                self.project = _snapshot_project()
                epic = self.project.named("Move Work Forward From Chat Bar")
                first = _part_named(self.project.call("story-map.show", file=MAP_FILE), "Move Work Forward From Chat Bar")["epics"][0]
                with patch.object(GraphReads, "refresh") as self.refreshed:
                    def added_first() -> None:
                        shown = self.project.call("epic.new_epic", **epic, name="Close Editor Apps")
                        added = _part_named(shown, "Move Work Forward From Chat Bar")["epics"][-1]
                        self.shown = self.project.call("epic.move_before", **_subject(added), other=_subject(first))
                    self.adding = _failure(added_first)

            with it("should save the move"):
                _again(self.adding)

            with it("should answer the map with the new sub-epic first under its epic"):
                expect(_part_named(self.shown, "Move Work Forward From Chat Bar")["epics"][0]["name"]).to(equal("Close Editor Apps"))

            with it("should read no file again"):
                expect(self.refreshed.called).to(be_false)

        with context("with an epic added to the map"):
            with before.all:
                self.project = _snapshot_project()
                self.adding = _failure(lambda: setattr(self, "shown", self.project.call("story-map.new_epic", file=MAP_FILE, name="Retire Old Boards")))

            with it("should add only the epic's heading, at the end of the map"):
                _again(self.adding)
                removed, added = _changed(self.project.written, self.project.text(MAP_FILE))
                expect((removed, [line for line in added if line])).to(equal(([], ["# (E) Retire Old Boards"])))

            with it("should answer the map with the new epic last"):
                expect(self.shown["epics"][-1]["name"]).to(equal("Retire Old Boards"))

        # The person restored a sub-epic into the file by hand, and the graph has not read it: the Story UI's next call
        # reads the story map's file again, taking the hand edit, and the edit is made on top of it; no other file is read.
        with context("with an epic added in the Story UI while the file holds a sub-epic the knowledge graph has not read"):
            with before.all:
                self.project = _snapshot_project()
                self.project.call("story-map.show", file=MAP_FILE)
                self.restored = "## (E) Archive Finished Boards\n\n### (S) Person --> Archive A Finished Board\n\n### (S) Person --> Restore A Finished Board\n\n"
                self.project.map.write_text(self.project.written.replace("## (E) Register Guidance And Actions", self.restored + "## (E) Register Guidance And Actions", 1), encoding="utf-8")
                with patch.object(GraphReads, "refresh", autospec=True, side_effect=GraphReads.refresh) as self.refreshed:
                    self.shown = self.project.call_from_story_ui("story-map.new_epic", file=MAP_FILE, name="Retire Old Boards")

            with it("should keep the restored sub-epic and its stories in the file"):
                expect([line for line in self.project.text(MAP_FILE).splitlines() if "Finished Board" in line]).to(have_length(3))

            with it("should write the new epic in the file"):
                expect(self.project.text(MAP_FILE)).to(contain("# (E) Retire Old Boards"))

            with it("should read only the story map's file again"):
                expect([[Path(path).resolve() for path in each.args[1]] for each in self.refreshed.call_args_list]).to(equal([[self.project.map.resolve()]]))

            with it("should answer the map with the markdown written up to the edit"):
                expect([(state["format"], state["behind"]) for state in self.shown["format_states"] if state["format"] == "markdown"]).to(equal([("markdown", 0)]))

            with it("should answer that no edit waits in the change log"):
                expect(self.shown["edits_wait"]).to(be_false)

        # Switch Format On And Synch It, "An edit that conflicts with a hand edit waits and turns the badge red": the
        # person renamed a story by hand, then renamed it again in the Story UI; the edit waits in the change log.
        with context("with a story renamed in the Story UI after the person renamed it by hand"):
            with before.all:
                self.project = _snapshot_project()
                story = self.project.named("Register Agent Operations")
                self.project.map.write_text(self.project.written.replace("--> Register Agent Operations\n", "--> Register Agent Operations By Hand\n", 1), encoding="utf-8")
                self.renaming = _failure(lambda: self.project.call_from_story_ui("story.rename", **story, name="Register Operations Of An Agent"))
                self.shown = self.project.call_from_story_ui("story-map.show", file=MAP_FILE)

            with it("should show the markdown one change behind, the rename waiting in the change log"):
                expect([(state["format"], state["behind"]) for state in self.shown["format_states"] if state["format"] == "markdown"]).to(equal([("markdown", 1)]))

            with it("should say the file no longer holds the story as the rename found it, and to put its name back"):
                failure = next(state["failure"] for state in self.shown["format_states"] if state["format"] == "markdown")
                expect(failure).to(contain("was changed by hand", "no longer holds Register Agent Operations", "put Register Agent Operations back"))

            # Card cb64efdd777e item 3: the Story UI decided this itself from each format's state.
            with it("should answer that the edits wait in the change log, a format active for the map having failed its write"):
                expect(self.shown["edits_wait"]).to(be_true)

        # An agent reads the answer of its call: an add on a file changed by hand is made on top of the hand edit, so the
        # agent goes on from a node the graph holds.
        with context("with a sub-epic added from a chat while the file holds a change the knowledge graph has not read"):
            with before.all:
                self.project = _snapshot_project()
                parent = self.project.call("story-map.show", file=MAP_FILE)["epics"][0]
                self.project.map.write_text(self.project.written + "\n<!-- a note written by hand -->\n", encoding="utf-8")
                self.adding = _failure(lambda: self.project.call_from_chat("epic.new_epic", file=MAP_FILE, read_path=parent["read_path"], name="Keep Every Edit In Change Log"))

            with it("should save the add"):
                _again(self.adding)

            with it("should keep the hand edit in the file"):
                expect(self.project.text(MAP_FILE)).to(contain("<!-- a note written by hand -->"))

            with it("should write the new sub-epic in the file"):
                expect(self.project.text(MAP_FILE)).to(contain("## (E) Keep Every Edit In Change Log"))

        with context("with an increment added"):
            with before.all:
                self.project = _snapshot_project()
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.adding = _failure(lambda: setattr(self, "shown", self.project.call("story-map.new_increment", file=MAP_FILE, name="Retire Old Boards")))

            with it("should save the new increment"):
                _again(self.adding)

            with it("should leave the story map file as it was"):
                expect(self.project.text(MAP_FILE)).to(equal(self.project.written))

            with it("should add only the increment's lines to the thin slice"):
                removed, added = _changed(self.project.sliced, self.project.text(THIN_SLICE_FILE))
                expect((removed, [line for line in added if line.startswith("#")])).to(equal(([], ["### Increment 18: Retire Old Boards"])))

            with it("should take the increment onto the knowledge graph without reading any file again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should answer the new increment at its path in the increments folder, so it is removed the same way"):
                expect(_part_named(self.shown, "Retire Old Boards")["read_path"]).to(equal("increments/retire-old-boards"))

        with context("with an increment removed"):
            with before.all:
                self.project = _snapshot_project()
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.removing = _failure(lambda: setattr(self, "shown", self.project.call("increment.remove", **self.project.named("Maybe Later"))))

            with it("should take the removal onto the knowledge graph without reading any file again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should answer the map without the increment"):
                expect([increment["name"] for increment in self.shown["increments"]]).not_to(contain("Maybe Later"))

            with it("should save the removal"):
                _again(self.removing)

            with it("should leave the story map file as it was"):
                expect(self.project.text(MAP_FILE)).to(equal(self.project.written))

            with it("should take only the increment's lines out of the thin slice"):
                removed, added = _changed(self.project.sliced, self.project.text(THIN_SLICE_FILE))
                expect(([line for line in removed if line.startswith("#")], added)).to(equal((["### Increment 17: Maybe Later"], [])))

        with context("with an increment renamed on the map"):
            with before.all:
                self.project = _snapshot_project()
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.renaming = _failure(lambda: setattr(self, "shown", self.project.call("increment.rename", **self.project.named("Maybe Later"), name="Later")))

            with it("should save the rename"):
                _again(self.renaming)

            with it("should change only its heading in the thin slice"):
                removed, added = _changed(self.project.sliced, self.project.text(THIN_SLICE_FILE))
                expect(([line[:29] for line in removed], [line[:23] for line in added])).to(equal((["### Increment 17: Maybe Later"], ["### Increment 17: Later"])))

            with it("should take the new name onto the knowledge graph without reading any file again"):
                expect(self.read_again.call_count).to(equal(0))

        # Card bab4be63da38: the graph finds the node an edit changes by its path, the names of the nodes above it and its
        # own, so a rename writes only the lines the edit changes.
        with context("with a story renamed on the hand-written map"):
            with before.all:
                self.project = StoryMapProject.fresh(_laid_out(HAND_WRITTEN_MAP))
                self.unmarked = self.project.text(MAP_FILE)
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.renaming = _failure(lambda: self.project.call("story.rename", **self.project.named("Open Kanban Side Panel From Chat Bar"), name="Open Kanban Beside The Chat"))

            with it("should save the rename"):
                _again(self.renaming)

            with it("should change only the story's heading"):
                expect(_changed(self.unmarked, self.project.text(MAP_FILE))).to(equal((
                    ["### (S) Person --> Open Kanban Side Panel From Chat Bar"], ["### (S) Person --> Open Kanban Beside The Chat"],
                )))

            with it("should take the new name onto the knowledge graph without reading any file again"):
                expect(self.read_again.call_count).to(equal(0))

        with context("with a sub-epic removed"):
            with before.all:
                self.project = _snapshot_project()
                self.project.copy(CHAT_BAR_SCENARIOS, SNAPSHOT_SCENARIO_FILE)
                self.removing = _failure(lambda: self.project.call("epic.remove", **self.project.named("Integrate Practice Content Editor Apps In Chat Bar")))

            with it("should save the removal"):
                _again(self.removing)

            with it("should take out the sub-epic's heading and every story heading under it"):
                removed, added = _changed(self.project.written, self.project.text(MAP_FILE))
                expect(([line for line in removed if line.startswith("#")][:2], added)).to(equal((["### (E) Integrate Practice Content Editor Apps In Chat Bar", "#### (S) Person --> Open Story UI Side Panel From Chat Bar"], [])))

        # Card c2d99a0ce156: a rename on this repository's map went through the whole save, about 25 s; it now writes
        # only the heading lines that name the node, in the map and each file beside it, and the graph takes the new
        # name on its nodes.
        with context("with a story renamed that an increment delivers"):
            with before.all:
                self.project = _snapshot_project()
                self.project.copy(CHAT_BAR_SCENARIOS, SNAPSHOT_SCENARIO_FILE)
                self.scenarios = self.project.text(SNAPSHOT_SCENARIO_FILE)
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.renaming = _failure(lambda: setattr(self, "shown", self.project.call("story.rename", **self.project.named("Open Story UI Side Panel From Chat Bar"), name="Open Story UI Beside The Chat")))

            with it("should save the rename"):
                _again(self.renaming)

            with it("should take the new name onto the knowledge graph without reading the map's files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should change only the story's heading on the map, linked to its scenarios file"):
                removed, added = _changed(self.project.written, self.project.text(MAP_FILE))
                expect((removed, added)).to(equal((["#### (S) Person --> Open Story UI Side Panel From Chat Bar"], [f"#### (S) Person --> [Open Story UI Beside The Chat](../{SNAPSHOT_SCENARIO_FILE}#story-open-story-ui-beside-the-chat)"])))


            with it("should change only the story's line in the thin slice"):
                expect(_changed(self.project.sliced, self.project.text(THIN_SLICE_FILE))).to(equal((["- *Open Story UI Side Panel From Chat Bar*"], ["- *Open Story UI Beside The Chat*"])))

            with it("should change only the story's heading in its scenarios file"):
                removed, added = _changed(self.scenarios, self.project.text(SNAPSHOT_SCENARIO_FILE))
                expect((removed, added)).to(equal((["## Story: Open Story UI Side Panel From Chat Bar"], ["## Story: Open Story UI Beside The Chat"])))

            with it("should answer the map with the story renamed"):
                expect(self.project.story_at(self.shown, "Open Story UI Beside The Chat")["read_path"].rsplit("/", 1)[-1]).to(equal("open-story-ui-beside-the-chat"))

        # A rename takes the sub-epic's folder with it, since the folder alone gives its scenarios file its path.
        with context("with a sub-epic renamed, its scenarios file beside it"):
            with before.all:
                self.project = _snapshot_project()
                self.project.copy(CHAT_BAR_SCENARIOS, SNAPSHOT_SCENARIO_FILE)
                self.scenarios = self.project.text(SNAPSHOT_SCENARIO_FILE)
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.renaming = _failure(lambda: setattr(self, "shown", self.project.call("epic.rename", **self.project.named("Integrate Practice Content Editor Apps In Chat Bar"), name="Open Editor Apps In Chat Bar")))
                self.moved = SNAPSHOT_SCENARIO_FILE.replace("integrate-practice-content-editor-apps-in-chat-bar/", "open-editor-apps-in-chat-bar/")

            with it("should save the rename"):
                _again(self.renaming)

            with it("should take the new name onto the knowledge graph without reading the map again"):
                read = [Path(file).name for call in self.read_again.call_args_list for file in call.args[1]]
                expect(read).not_to(contain(Path(MAP_FILE).name))

            with it("should change only the sub-epic's heading on the map"):
                removed, added = _changed(self.project.written, self.project.text(MAP_FILE))
                expect((removed, added)).to(equal((["### (E) Integrate Practice Content Editor Apps In Chat Bar"], ["### (E) Open Editor Apps In Chat Bar"])))

            with it("should move the sub-epic's scenarios file to the folder of its new path"):
                expect(((self.project.root / SNAPSHOT_SCENARIO_FILE).exists(), (self.project.root / self.moved).exists())).to(equal((False, True)))

            with it("should change only the sub-epic's heading in its scenarios file"):
                removed, added = _changed(self.scenarios, self.project.text(self.moved))
                expect((removed, added)).to(equal((["# Sub-epic: Integrate Practice Content Editor Apps In Chat Bar"], ["# Sub-epic: Open Editor Apps In Chat Bar"])))

            with it("should answer the map with the sub-epic renamed"):
                expect(_part_named(self.shown, "Open Editor Apps In Chat Bar")["read_path"].rsplit("/", 1)[-1]).to(equal("open-editor-apps-in-chat-bar"))

        # A story test in code beside the story's scenarios file is joined to the story by the scenarios file, which
        # heads the story at the story test's call, so the story's edits are written at that call.
        with context("with a scenario added to a story and its actor changed, its story test in Python beside its scenarios file"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(FIRST_SCENARIOS_FILE, "# Story: Open Story UI Side Panel From Chat Bar\n\n## Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
                self.project.write(STORY_TEST_FILE, HEADED_STORY_TEST)
                self.project.call("story.new_scenario", **self.project.named("Open Story UI Side Panel From Chat Bar", FIRST_SCENARIOS_FILE), name="Press closes the editor")
                self.project.call("story.change_actor", **self.project.named("Open Story UI Side Panel From Chat Bar"), actor="Person")
                self.written = self.project.text(STORY_TEST_FILE)

            with it("should write the actor on the comment line above the story's call"):
                expect(self.written.splitlines()[2:5]).to(equal(["# Story: Open Story UI Side Panel From Chat Bar", "# Actor: Person", 'with story("Open Story UI Side Panel From Chat Bar"):']))

            with it("should put the new scenario in after the story's last scenario"):
                expect(self.written.splitlines()[8:]).to(equal(['    with scenario("Press closes the editor"):', "        pass"]))

        # Card 90d6cee13b0c (issue #179): a first scenario added to a story named by the story map, which shows none of
        # the scenarios its scenarios file holds, failed in Python although no story test writes the story, so the change
        # waited in the log and every later change waited behind it.
        with context("with a first scenario added from a chat to a story named by the story map, no story test writing the story"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.call_from_chat("story.new_scenario", **self.project.named("Open Story UI Side Panel From Chat Bar"), name="Press opens the editor")
                self.changes = ToolCall({}, self.project.root).session.graph.changes

            with it("should write no story test"):
                expect((self.project.root / STORY_TEST_FILE).exists()).to(be_false)

            with it("should fail in Python for nothing, no story test writing the story"):
                expect(self.changes.failure_of("python")).to(equal(""))

        # Card ae8fedf4cb0f: a move under another epic was refused in Python while a story test sat under the epic, and
        # moved no folder, so the folder under story_tests no longer gave its files their path.
        with context("with a sub-epic moved under another epic, its scenarios file and its story test in Python in its folder"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(SCENARIO_FILE, "# Sub-epic: Integrate Practice Content Editor Apps In Chat Bar\n\n## Story: Open Story UI Side Panel From Chat Bar\n\n#### Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
                self.project.write(STORY_TEST_FILE, HEADED_STORY_TEST)
                self.project.call("story-map.new_epic", file=MAP_FILE, name="Deploy Story UI App")
                sub_epic, parent = self.project.named("Integrate Practice Content Editor Apps In Chat Bar"), self.project.named("Deploy Story UI App")
                with _no_file_read_again():
                    self.shown = self.project.call_from_chat("epic.move_under", **sub_epic, parent=parent)
                self.changes = ToolCall({}, self.project.root).session.graph.changes
                self.moved = lambda file: file.replace("move-work-forward-from-chat-bar/", "deploy-story-ui-app/")

            with it("should fail in Python for nothing"):
                expect(self.changes.failure_of("python")).to(equal(""))

            with it("should move its story test to the folder its new path names, as it was"):
                expect(self.project.text(self.moved(STORY_TEST_FILE))).to(equal(HEADED_STORY_TEST))

            with it("should move its scenarios file to the folder its new path names"):
                expect((self.project.root / self.moved(SCENARIO_FILE)).exists()).to(equal(True))

            with it("should leave nothing in the folder its old path names"):
                expect((self.project.root / "story_tests" / CHAT_BAR_FOLDER).exists()).to(be_false)

            with it("should show the story's story test at its new place"):
                shown = self.project.call("story-map.show", file=MAP_FILE)
                expect(self.project.story_at(shown, "Open Story UI Side Panel From Chat Bar")["acceptance_tests"]).to(equal([self.moved(STORY_TEST_FILE)]))

            with it("should hold its scenario in the knowledge graph at its new path, read from its scenarios file's new place, with no file read again (card e64ce20c93d4)"):
                expect(_scenario_files(self.project, "deploy-story-ui-app/integrate-practice-content-editor-apps-in-chat-bar/open-story-ui-side-panel-from-chat-bar/press-opens-the-editor")).to(equal([self.moved(SCENARIO_FILE)]))

            with it("should leave the knowledge graph holding no node read from the folder its old path names"):
                expect(_files_held_under(self.project, f"story_tests/{CHAT_BAR_FOLDER}/")).to(equal([]))

        with context("with a sub-epic moved one level deeper, its scenarios file linking a document above story_tests (card c2d6d17c39bf)"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(SCENARIO_FILE, "# Sub-epic: Integrate Practice Content Editor Apps In Chat Bar\n\n## Story: Open Story UI Side Panel From Chat Bar\n\n#### Scenario: Press opens the editor\n\n*When* the Person presses the side panel button of the [Repo](../../../space/repo/.context/repo-model.md#repo)\n")
                self.project.call("story-map.new_epic", file=MAP_FILE, name="Deploy Story UI App")
                self.project.call("epic.new_epic", **self.project.named("Deploy Story UI App"), name="Host Apps")
                with _no_file_read_again():
                    self.project.call_from_chat("epic.move_under", **self.project.named("Integrate Practice Content Editor Apps In Chat Bar"), parent=self.project.named("Host Apps"))
                self.moved = SCENARIO_FILE.replace("move-work-forward-from-chat-bar/", "deploy-story-ui-app/host-apps/")
                self.scenario = "deploy-story-ui-app/host-apps/integrate-practice-content-editor-apps-in-chat-bar/open-story-ui-side-panel-from-chat-bar/press-opens-the-editor"

            with it("should write its link to reach the document from the new folder"):
                expect(self.project.text(self.moved)).to(contain("the side panel button of the [Repo](../../../../space/repo/.context/repo-model.md#repo)\n"))

            with it("should hold the step in the knowledge graph with the link as its file now writes it"):
                stories = ToolCall({}, self.project.root).session.graph.practices.named("stories").reading.in_graph
                expect([node.get_fact("written_text") for node in stories.nodes_at_path(f"{self.scenario}/step-1")]).to(equal(["the Person presses the side panel button of the [Repo](../../../../space/repo/.context/repo-model.md#repo)"]))

        with context("with a story moved before a story of another epic out of the scenarios file and the story test in Python it shares with its sub-epic's other stories (card c2d6d17c39bf)"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(SCENARIO_FILE, SHARED_SCENARIOS)
                self.project.write(SHARED_STORY_TEST_FILE, SHARED_STORY_TEST)
                self.project.call("story-map.new_epic", file=MAP_FILE, name="Deploy Story UI App")
                self.project.call("epic.new_story", **self.project.named("Deploy Story UI App"), name="Host The App", actor="Person")
                with _no_file_read_again():
                    self.project.call_from_chat("story.move_before", **self.project.named("Open Story UI Side Panel From Chat Bar"), other=self.project.named("Host The App"))
                self.own = "story_tests/deploy-story-ui-app/open-story-ui-side-panel-from-chat-bar/open_story_ui_side_panel_from_chat_bar_story.test.md"
                self.story = "deploy-story-ui-app/open-story-ui-side-panel-from-chat-bar"
                self.stories = ToolCall({}, self.project.root).session.graph.practices.named("stories").reading.in_graph
                self.own_test = "story_tests/deploy-story-ui-app/open-story-ui-side-panel-from-chat-bar/open_story_ui_side_panel_from_chat_bar_story.test.py"
                self.changes = ToolCall({}, self.project.root).session.graph.changes

            with it("should fail in Python for nothing"):
                expect(self.changes.failure_of("python")).to(equal(""))

            with it("should write its section in its own file under its new path, with the term, the table and the Background it uses"):
                expect(self.project.text(self.own)).to(equal(SHARED_STORY_OWN_FILE))

            with it("should leave in the shared file only the other story and what it uses"):
                expect(self.project.text(SCENARIO_FILE)).to(equal(SHARED_SCENARIOS_LEFT))

            with it("should hold its scenario in the knowledge graph read from its own file"):
                expect(_scenario_files(self.project, f"{self.story}/press-opens-the-editor")).to(equal([self.own]))

            with it("should hold the example it took under the story, read from its own file"):
                expect(_scenario_files(self.project, f"{self.story}/story-ui-panel")).to(equal([self.own]))

            with it("should hold its own scenarios file as a File node of the knowledge graph"):
                expect(self.stories.file_node(self.own)).not_to(equal(None))

            with it("should hold its own story test as a spec of the knowledge graph, as the shared story test is"):
                bdd = ToolCall({}, self.project.root).session.graph.practices.named("bdd").reading.in_graph
                expect([node.type for node in bdd.nodes() if node.source is not None and node.source.file == self.own_test]).to(equal(["Spec"]))

            with it("should hold nothing of the story read from the shared file"):
                expect([node.node_id for node in self.stories.nodes() if node.source is not None and node.source.file == SCENARIO_FILE and node.path.startswith(self.story)]).to(equal([]))

            with it("should write its block in its own story test under its new path, below what the shared story test writes above its stories"):
                expect(self.project.text(self.own_test)).to(equal(_SHARED_STORY_TEST_HEAD + _STORY_UI_BLOCK))

            with it("should leave in the shared story test only the other story's block"):
                expect(self.project.text(SHARED_STORY_TEST_FILE)).to(equal(_SHARED_STORY_TEST_HEAD + _KANBAN_BLOCK))

            with it("should hold its scenario in the knowledge graph written in its own story test, on the line its block puts it"):
                places = [node.places.get("python") for node in self.stories.nodes_at_path(f"{self.story}/press-opens-the-editor")]
                expect([(place.file, place.line) for place in places if place is not None]).to(equal([(self.own_test, 6)]))

            with it("should hold the other story's scenario written in the shared story test on its line there"):
                places = [node.places.get("python") for node in self.stories.nodes_at_path(f"{CHAT_BAR_FOLDER}/open-kanban-side-panel-from-chat-bar/press-opens-the-board")]
                expect([(place.file, place.line) for place in places if place is not None]).to(equal([(SHARED_STORY_TEST_FILE, 6)]))

            with it("should hold the other story's scenario at its line in the shared file"):
                held = [node.source.start_line for node in self.stories.nodes_at_path(f"{CHAT_BAR_FOLDER.split('/')[0]}/integrate-practice-content-editor-apps-in-chat-bar/open-kanban-side-panel-from-chat-bar/press-opens-the-board")]
                expect(held).to(equal([self.project.text(SCENARIO_FILE).splitlines().index("#### Scenario: Press opens the board") + 1]))

        with context("with a story's scenarios moved to another scenarios file of its sub-epic, out of the file it shares with the sub-epic's other story (card df1025fcc70a)"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(SCENARIO_FILE, SHARED_SCENARIOS)
                self.project.write(JOINED_SCENARIOS_FILE, _JOINED_HEAD)
                with _no_file_read_again():
                    self.project.call_from_chat("story.move_scenarios_to", **self.project.named("Open Story UI Side Panel From Chat Bar"), into=JOINED_SCENARIOS_FILE)
                self.story = f"{CHAT_BAR_FOLDER}/open-story-ui-side-panel-from-chat-bar"
                self.stories = ToolCall({}, self.project.root).session.graph.practices.named("stories").reading.in_graph
                self.changes = ToolCall({}, self.project.root).session.graph.changes

            with it("should fail in markdown for nothing"):
                expect(self.changes.failure_of("markdown")).to(equal(""))

            with it("should fail in Python for nothing"):
                expect(self.changes.failure_of("python")).to(equal(""))

            with it("should write its section after what the other file holds, with the term, the table and the Background it uses"):
                expect(self.project.text(JOINED_SCENARIOS_FILE)).to(equal(_JOINED_HEAD + "\n" + SHARED_STORY_OWN_FILE.replace("deploy-story-ui-app/", f"{CHAT_BAR_FOLDER}/")))

            with it("should leave in the file it shared only the other story and what it uses"):
                expect(self.project.text(SCENARIO_FILE)).to(equal(SHARED_SCENARIOS_LEFT))

            with it("should hold its scenario in the knowledge graph at its path, read from the other file"):
                expect(_scenario_files(self.project, f"{self.story}/press-opens-the-editor")).to(equal([JOINED_SCENARIOS_FILE]))

            with it("should hold nothing of the story read from the file it shared"):
                expect([node.node_id for node in self.stories.nodes() if node.source is not None and node.source.file == SCENARIO_FILE and node.path.startswith(self.story)]).to(equal([]))

            with it("should hold the other story's scenario at its line in the file it shared"):
                held = [node.source.start_line for node in self.stories.nodes_at_path(f"{CHAT_BAR_FOLDER}/open-kanban-side-panel-from-chat-bar/press-opens-the-board")]
                expect(held).to(equal([self.project.text(SCENARIO_FILE).splitlines().index("#### Scenario: Press opens the board") + 1]))

        with context("with the last story's scenarios moved out of the scenarios file it shared, into another scenarios file of its sub-epic, beside a story test named for the file it leaves (card df1025fcc70a)"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(SCENARIO_FILE, SHARED_SCENARIOS)
                self.project.write(JOINED_SCENARIOS_FILE, _JOINED_HEAD)
                self.project.write(SHARED_STORY_TEST_FILE, _SCENARIOS_NAMED + SHARED_STORY_TEST)
                self.project.call_from_chat("story.move_scenarios_to", **self.project.named("Open Story UI Side Panel From Chat Bar"), into=JOINED_SCENARIOS_FILE)
                with _no_file_read_again():
                    self.project.call_from_chat("story.move_scenarios_to", **self.project.named("Open Kanban Side Panel From Chat Bar"), into=JOINED_SCENARIOS_FILE)
                self.stories = ToolCall({}, self.project.root).session.graph.practices.named("stories").reading.in_graph
                self.changes = ToolCall({}, self.project.root).session.graph.changes

            with it("should fail in markdown for nothing"):
                expect(self.changes.failure_of("markdown")).to(equal(""))

            with it("should fail in Python for nothing"):
                expect(self.changes.failure_of("python")).to(equal(""))

            with it("should take away the scenarios file it left, which heads no story now"):
                expect((self.project.root / SCENARIO_FILE).exists()).to(be_false)

            with it("should give the story test named for that file the other file's name, naming the other file in it"):
                expect(self.project.text(JOINED_STORY_TEST_FILE)).to(equal(_SCENARIOS_NAMED.replace(Path(SCENARIO_FILE).name, Path(JOINED_SCENARIOS_FILE).name) + SHARED_STORY_TEST))

            with it("should leave no story test under the old name"):
                expect((self.project.root / SHARED_STORY_TEST_FILE).exists()).to(be_false)

            with it("should hold nothing in the knowledge graph read from the file taken away or the story test's old name"):
                expect([node.node_id for node in self.stories.nodes() if node.source is not None and node.source.file in (SCENARIO_FILE, SHARED_STORY_TEST_FILE)]).to(equal([]))

            with it("should hold each scenario written in the story test under its new name"):
                places = [node.places.get("python") for scenario in ("open-story-ui-side-panel-from-chat-bar/press-opens-the-editor", "open-kanban-side-panel-from-chat-bar/press-opens-the-board") for node in self.stories.nodes_at_path(f"{CHAT_BAR_FOLDER}/{scenario}")]
                expect([place.file for place in places if place is not None]).to(equal([JOINED_STORY_TEST_FILE, JOINED_STORY_TEST_FILE]))

            with it("should head the sub-epic in no file taken away"):
                headed = [file for node in self.stories.nodes_at_path(CHAT_BAR_FOLDER) for file, _line in node.get_fact("headed_in") or []]
                expect(headed).not_to(contain(SCENARIO_FILE))

        with context("with the last story moved out of a scenarios file that still writes a note, a term and an examples table no story links (card b49f00b5b0f2)"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(SCENARIO_FILE, _SCENARIOS_WITH_TEXT_LEFT)
                self.project.write(JOINED_SCENARIOS_FILE, _JOINED_HEAD)
                self.project.call_from_chat("story.move_scenarios_to", **self.project.named("Open Story UI Side Panel From Chat Bar"), into=JOINED_SCENARIOS_FILE)
                with _no_file_read_again():
                    self.answer = self.project.call_from_chat("story.move_scenarios_to", **self.project.named("Open Kanban Side Panel From Chat Bar"), into=JOINED_SCENARIOS_FILE)
                self.stories = ToolCall({}, self.project.root).session.graph.practices.named("stories").reading.in_graph

            with it("should write each above the other file's stories"):
                above = self.project.text(JOINED_SCENARIOS_FILE).partition("## Story:")[0]
                expect(above).to(equal(_JOINED_HEAD + "\n" + _NOTE_LEFT + "\n## Domain terms\n\n" + _TERM_LEFT + "\n## Examples\n\n" + _TABLE_LEFT))

            with it("should take away the scenarios file it left"):
                expect((self.project.root / SCENARIO_FILE).exists()).to(be_false)

            with it("should hold each scenario at its line in the other file"):
                lines = self.project.text(JOINED_SCENARIOS_FILE).splitlines()
                held = [node.source.start_line for node in self.stories.nodes("Scenario") if node.source is not None and node.source.file == JOINED_SCENARIOS_FILE]
                expect(sorted(held)).to(equal([at for at, line in enumerate(lines, 1) if line.startswith("#### Scenario:")]))

            with it("should say in its answer that nothing is left"):
                expect(self.answer["text_left"]).to(equal(""))

        with context("with the last story moved out of a scenarios file that still writes a Background its stories never started from (card b49f00b5b0f2)"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(SCENARIO_FILE, _SHARED_HEAD + _KANBAN_TERM + "\n" + _KANBAN_SECTION + "\n" + _BACKGROUND_LEFT)
                self.project.write(JOINED_SCENARIOS_FILE, _JOINED_HEAD)
                self.project.write(SHARED_STORY_TEST_FILE, SHARED_STORY_TEST)
                self.answer = self.project.call_from_chat("story.move_scenarios_to", **self.project.named("Open Kanban Side Panel From Chat Bar"), into=JOINED_SCENARIOS_FILE)

            with it("should keep the scenarios file it left, with the Background"):
                expect(self.project.text(SCENARIO_FILE)).to(contain(_BACKGROUND_LEFT))

            with it("should name in its answer the file kept and the Background left in it"):
                expect(self.answer["text_left"]).to(contain(SCENARIO_FILE, 'Background: Docked: "*Given* the chat is docked"'))

            with it("should leave the story test named for that file its name"):
                expect((self.project.root / SHARED_STORY_TEST_FILE).exists()).to(be_true)

        with context("with the last story moved out of a scenarios file whose name a story test quotes where it loads its shared stories and in a step (card b49f00b5b0f2)"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(SCENARIO_FILE, _SHARED_HEAD + _KANBAN_TERM + "\n" + _KANBAN_SECTION)
                self.project.write(JOINED_SCENARIOS_FILE, _JOINED_HEAD)
                self.folder, self.old, self.new = self.project.root / "story_tests" / CHAT_BAR_FOLDER, "integrate-practice-content-editor-apps-in-chat-bar", "open-side-panels"
                self.project.write(f"story_tests/{CHAT_BAR_FOLDER}/{self.old}.story.shared.py", "shared_stories = None\n")
                self.project.write(f"story_tests/{CHAT_BAR_FOLDER}/{self.old}.story.domain.spec.py", _loading_shared(self.old))
                self.project.call_from_chat("story.move_scenarios_to", **self.project.named("Open Kanban Side Panel From Chat Bar"), into=JOINED_SCENARIOS_FILE)

            with it("should name the other file where it loads its shared stories, and leave the step's words"):
                expect((self.folder / f"{self.new}.story.domain.spec.py").read_text(encoding="utf-8")).to(equal(_loading_shared(self.new)))

        with context("with the last story moved to its own folder out of a scenarios file that still writes a term no story links (card b49f00b5b0f2)"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(SCENARIO_FILE, _SHARED_HEAD + _KANBAN_TERM + _TERM_LEFT + "\n" + _KANBAN_SECTION)
                self.project.call_from_chat("story.move_scenarios_to", **self.project.named("Open Kanban Side Panel From Chat Bar"), into=f"story_tests/{CHAT_BAR_FOLDER}/open-kanban-side-panel-from-chat-bar/open_kanban_side_panel_from_chat_bar_story.test.md")

            with it("should keep the scenarios file of the sub-epic, with the term"):
                expect(self.project.text(SCENARIO_FILE)).to(equal(_SHARED_HEAD + _TERM_LEFT))

        with context("with a story's scenarios moved to a scenarios file of another sub-epic (card df1025fcc70a)"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(SCENARIO_FILE, SHARED_SCENARIOS)
                self.elsewhere = "story_tests/move-work-forward-from-chat-bar/open-apps-in-chat-bar/open_apps_in_chat_bar_story.test.md"
                self.project.write(self.elsewhere, "# Sub-epic: Open Apps In Chat Bar\n")
                self.moving = lambda: self.project.call_from_chat("story.move_scenarios_to", **self.project.named("Open Story UI Side Panel From Chat Bar"), into=self.elsewhere)

            with it("should be refused, naming the sub-epic's folder"):
                expect(self.moving).to(raise_error(StoryMapEditRefused, contain(f"story_tests/{CHAT_BAR_FOLDER}")))

            with it("should leave the file it shares as it was"):
                expect(self.project.text(SCENARIO_FILE)).to(equal(SHARED_SCENARIOS))

        # A read of a node at no line reads nothing; only an edit of it is refused.
        with context("with a story moved out of the story test in Python it shares with a story the graph also holds at no line of it"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(SCENARIO_FILE, SHARED_SCENARIOS)
                self.project.write(SHARED_STORY_TEST_FILE, SHARED_STORY_TEST)
                self.project.call("story-map.new_epic", file=MAP_FILE, name="Deploy Story UI App")
                self.project.call("epic.new_story", **self.project.named("Deploy Story UI App"), name="Host The App", actor="Person")
                stories = ToolCall({}, self.project.root).session.graph.practices.named("stories").reading.in_graph
                kanban = next(node for node in stories.nodes_at_path(f"{CHAT_BAR_FOLDER}/open-kanban-side-panel-from-chat-bar") if node.type == "Story")
                kanban.set_fact("headed_in", [*(kanban.get_fact("headed_in") or []), (SHARED_STORY_TEST_FILE, 0)])
                self.project.call_from_chat("story.move_before", **self.project.named("Open Story UI Side Panel From Chat Bar"), other=self.project.named("Host The App"))
                self.own_test = "story_tests/deploy-story-ui-app/open-story-ui-side-panel-from-chat-bar/open_story_ui_side_panel_from_chat_bar_story.test.py"
                self.changes = ToolCall({}, self.project.root).session.graph.changes

            with it("should fail in Python for nothing"):
                expect(self.changes.failure_of("python")).to(equal(""))

            with it("should write its block in its own story test, below what the shared story test writes above its stories"):
                expect(self.project.text(self.own_test)).to(equal(_SHARED_STORY_TEST_HEAD + _STORY_UI_BLOCK))

        with context("with a story moved one level deeper, under a sub-epic of another epic, out of the story test in TypeScript it shares with its sub-epic's other stories (card c13e024f9ee0)"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.head, self.moved_block, self.kept_block = _brace_story_test("../../../story-test")
                self.shared = SHARED_STORY_TEST_FILE.replace(".py", ".ts")
                self.project.write(SCENARIO_FILE, SHARED_SCENARIOS)
                self.project.write(self.shared, self.head + self.moved_block + "\n" + self.kept_block)
                self.project.call("fidelity-session-output.choose_format", session=SESSION_FILE, practice="stories", fidelity="acceptance_tests", format="typescript", is_chosen=True)
                self.project.call("story-map.new_epic", file=MAP_FILE, name="Deploy Story UI App")
                self.project.call("epic.new_epic", **self.project.named("Deploy Story UI App"), name="Host Apps")
                self.project.call("epic.new_story", **self.project.named("Host Apps"), name="Host The App", actor="Person")
                with _no_file_read_again():
                    self.project.call_from_chat("story.move_before", **self.project.named("Open Story UI Side Panel From Chat Bar"), other=self.project.named("Host The App"))
                self.own = "story_tests/deploy-story-ui-app/host-apps/open-story-ui-side-panel-from-chat-bar/open_story_ui_side_panel_from_chat_bar_story.test.ts"
                self.changes = ToolCall({}, self.project.root).session.graph.changes

            with it("should fail in TypeScript for nothing"):
                expect(self.changes.failure_of("typescript")).to(equal(""))

            with it("should write its block in its own story test, its step library imported from the new folder"):
                expect(self.project.text(self.own)).to(equal(self.head.replace("../../../story-test", "../../../../story-test") + self.moved_block))

            with it("should leave in the shared story test only the other story's block"):
                expect(self.project.text(self.shared)).to(equal(self.head + self.kept_block))

            with it("should hold its scenario in the knowledge graph written in its own story test"):
                stories = ToolCall({}, self.project.root).session.graph.practices.named("stories").reading.in_graph
                places = [node.places.get("typescript") for node in stories.nodes_at_path("deploy-story-ui-app/host-apps/open-story-ui-side-panel-from-chat-bar/press-opens-the-editor")]
                expect([(place.file, place.line) for place in places if place is not None]).to(equal([(self.own, 7)]))

        with context("with a story moved before a story of another epic out of the story test in JavaScript it shares with its sub-epic's other stories (card c13e024f9ee0)"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.head, self.moved_block, self.kept_block = _brace_story_test("../../../story-test.js")
                self.shared = SHARED_STORY_TEST_FILE.replace(".py", ".js")
                self.project.write(SCENARIO_FILE, SHARED_SCENARIOS)
                self.project.write(self.shared, self.head + self.moved_block + "\n" + self.kept_block)
                self.project.call("fidelity-session-output.choose_format", session=SESSION_FILE, practice="stories", fidelity="acceptance_tests", format="javascript", is_chosen=True)
                self.project.call("story-map.new_epic", file=MAP_FILE, name="Deploy Story UI App")
                self.project.call("epic.new_story", **self.project.named("Deploy Story UI App"), name="Host The App", actor="Person")
                with _no_file_read_again():
                    self.project.call_from_chat("story.move_before", **self.project.named("Open Story UI Side Panel From Chat Bar"), other=self.project.named("Host The App"))
                self.own = "story_tests/deploy-story-ui-app/open-story-ui-side-panel-from-chat-bar/open_story_ui_side_panel_from_chat_bar_story.test.js"
                self.changes = ToolCall({}, self.project.root).session.graph.changes

            with it("should fail in JavaScript for nothing"):
                expect(self.changes.failure_of("javascript")).to(equal(""))

            with it("should write its block in its own story test, below the shared story test's import"):
                expect(self.project.text(self.own)).to(equal(self.head + self.moved_block))

            with it("should leave in the shared story test only the other story's block"):
                expect(self.project.text(self.shared)).to(equal(self.head + self.kept_block))

        with context("with the same story moved again once the project is put back, the files the first move wrote gone"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(SCENARIO_FILE, SHARED_SCENARIOS)
                self.project.call("story-map.new_epic", file=MAP_FILE, name="Deploy Story UI App")
                self.project.call("epic.new_story", **self.project.named("Deploy Story UI App"), name="Host The App", actor="Person")
                with _no_file_read_again():
                    self.project.call_from_chat("story.move_before", **self.project.named("Open Story UI Side Panel From Chat Bar"), other=self.project.named("Host The App"))

            with it("should write its section in its own file as the first move did"):
                expect(self.project.text("story_tests/deploy-story-ui-app/open-story-ui-side-panel-from-chat-bar/open_story_ui_side_panel_from_chat_bar_story.test.md")).to(equal(SHARED_STORY_OWN_FILE))

        with context("with a story moved before a story of another epic, its story test in Python in its own folder"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(STORY_TEST_FILE, HEADED_STORY_TEST)
                self.project.call("story-map.new_epic", file=MAP_FILE, name="Deploy Story UI App")
                self.project.call("epic.new_story", **self.project.named("Deploy Story UI App"), name="Host The App", actor="Person")
                self.project.call_from_chat("story.move_before", **self.project.named("Open Story UI Side Panel From Chat Bar"), other=self.project.named("Host The App"))
                self.changes = ToolCall({}, self.project.root).session.graph.changes
                self.moved = f"story_tests/deploy-story-ui-app/open-story-ui-side-panel-from-chat-bar/{STORY_TEST_FILE.rpartition('/')[2]}"

            with it("should fail in Python for nothing"):
                expect(self.changes.failure_of("python")).to(equal(""))

            with it("should move its story test to the folder its new path names, as it was"):
                expect(self.project.text(self.moved)).to(equal(HEADED_STORY_TEST))

            with it("should leave nothing in the folder its old path names"):
                expect((self.project.root / STORY_TEST_FILE).parent.exists()).to(be_false)

        with context("with a sub-epic whose story files a move left in the folder its old path names, brought to its path"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.left = lambda file: file.replace("move-work-forward-from-chat-bar/", "left-behind/")
                self.project.write(self.left(SCENARIO_FILE), "# Sub-epic: Integrate Practice Content Editor Apps In Chat Bar\n\n## Story: Open Story UI Side Panel From Chat Bar\n\n#### Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
                self.project.write(self.left(STORY_TEST_FILE), HEADED_STORY_TEST)
                sub_epic, old_path = self.project.named("Integrate Practice Content Editor Apps In Chat Bar"), "left-behind/integrate-practice-content-editor-apps-in-chat-bar"
                self.reading = _files_read_again()
                with self.reading as self.read_again:
                    self.answer = self.project.call_from_chat("epic.move_story_tests", **sub_epic, old_path=old_path)
                self.again = _failure(lambda: self.project.call_from_chat("epic.move_story_tests", **sub_epic, old_path=old_path))
                self.changes = ToolCall({}, self.project.root).session.graph.changes

            with it("should answer the move with the story map, refusing nothing"):
                expect(self.answer).not_to(have_key("error"))

            with it("should move its story test to the folder its path names"):
                expect(self.project.text(STORY_TEST_FILE)).to(equal(HEADED_STORY_TEST))

            with it("should move its scenarios file to the folder its path names"):
                expect((self.project.root / SCENARIO_FILE).exists()).to(equal(True))

            with it("should leave nothing in the folder its old path names"):
                expect((self.project.root / "story_tests" / "left-behind").exists()).to(be_false)

            with it("should change nothing when asked again, and refuse nothing"):
                expect(self.again).to(equal(None))

            with it("should leave the knowledge graph holding no node read from the folder its old path names (card e64ce20c93d4)"):
                expect(_files_held_under(self.project, "story_tests/left-behind/")).to(equal([]))

            # Card d61f64bfe8b3: a story left in a folder its path no longer names hangs under no epic, so where its new
            # folder places it is what a read there works out from the story map; moved in place, its nodes kept their
            # bare paths and step.rename found none of them. Its story tests are read with it: read without them, the
            # scenarios lost the examples only a story test gives.
            with it("should read again, in process, only the story files moved, at both their places"):
                expect(self.read_again).to(equal([[self.left(SCENARIO_FILE), SCENARIO_FILE, self.left(STORY_TEST_FILE), STORY_TEST_FILE]]))

            # Card e208ac102b89: the read again of a story file a move left behind read every story file of the
            # project with it, since its old place was gone; on this repository that was a whole graph build in a worker,
            # over seven minutes inside the call.
            with it("should read with them no other story's file and not the story map"):
                expect([sorted(files) for files in self.reading.read_with]).to(equal([sorted(files) for files in self.read_again]))

            with it("should hold the story's scenario at the path its new folder gives it (card d61f64bfe8b3)"):
                expect(_scenario_files(self.project, "move-work-forward-from-chat-bar/integrate-practice-content-editor-apps-in-chat-bar/open-story-ui-side-panel-from-chat-bar/press-opens-the-editor")).to(equal([SCENARIO_FILE]))

            with it("should fail in Python for nothing"):
                expect(self.changes.failure_of("python")).to(equal(""))

        # Card b96239eac850: the move took each story file of the formats the session writes, so the board's story test
        # in TypeScript, a language no format of the session writes, stayed in the folder its old path names.
        with context("with a sub-epic whose story files a move left in the folder its old path names, the board's story test in TypeScript among them, brought to its path"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.left = lambda file: file.replace("move-work-forward-from-chat-bar/", "left-behind/")
                self.project.write(self.left(SCENARIO_FILE), "# Sub-epic: Integrate Practice Content Editor Apps In Chat Bar\n\n## Story: Open Story UI Side Panel From Chat Bar\n\n#### Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
                self.project.write(self.left(STORY_TEST_FILE), HEADED_STORY_TEST)
                self.project.write(self.left(BOARD_STORY_TEST_FILE), BOARD_STORY_TEST)
                sub_epic, old_path = self.project.named("Integrate Practice Content Editor Apps In Chat Bar"), "left-behind/integrate-practice-content-editor-apps-in-chat-bar"
                self.answer = self.project.call_from_chat("epic.move_story_tests", **sub_epic, old_path=old_path)

            with it("should answer the move with the story map, refusing nothing"):
                expect(self.answer).not_to(have_key("error"))

            with it("should move the board's story test to the folder its path names, importing what it imported"):
                expect(self.project.text(BOARD_STORY_TEST_FILE)).to(equal(BOARD_STORY_TEST))

            with it("should leave nothing in the folder its old path names"):
                expect((self.project.root / "story_tests" / "left-behind").exists()).to(be_false)

        # Card 9dd645c9121d: the move took each story file of every language Stories reads, so the screenshots a walk of
        # the story keeps beside them stayed in the folder its old path names.
        with context("with a sub-epic whose story files a move left in the folder its old path names, a walk's screenshot among them, brought to its path"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.left = lambda file: file.replace("move-work-forward-from-chat-bar/", "left-behind/")
                self.project.write(self.left(SCENARIO_FILE), "# Sub-epic: Integrate Practice Content Editor Apps In Chat Bar\n\n## Story: Open Story UI Side Panel From Chat Bar\n\n#### Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
                self.project.write(self.left(STORY_TEST_FILE), HEADED_STORY_TEST)
                (self.project.root / self.left(WALK_SCREENSHOT_FILE)).parent.mkdir(parents=True, exist_ok=True)
                (self.project.root / self.left(WALK_SCREENSHOT_FILE)).write_bytes(WALK_SCREENSHOT)
                with _files_read_again() as self.read_again:
                    self.answer = self.project.call_from_chat("epic.move_story_tests", **self.project.named("Integrate Practice Content Editor Apps In Chat Bar"), old_path="left-behind/integrate-practice-content-editor-apps-in-chat-bar")

            with it("should answer the move with the story map, refusing nothing"):
                expect(self.answer).not_to(have_key("error"))

            with it("should move the walk's screenshot to the folder its path names, byte for byte"):
                expect((self.project.root / WALK_SCREENSHOT_FILE).read_bytes()).to(equal(WALK_SCREENSHOT))

            with it("should leave nothing in the folder its old path names"):
                expect((self.project.root / "story_tests" / "left-behind").exists()).to(be_false)

            with it("should read the screenshot again at neither place"):
                expect([place for pair in self.read_again for place in pair if place.endswith(".png")]).to(equal([]))

        # Card eadf8b9128b7: a story map links each story to the file that writes its scenarios, so a move of that file
        # leaves the link on the old folder unless the move rewrites it.
        with context("with a sub-epic whose story files a move left in the folder its old path names, the story map linking a story to its scenarios file there, brought to its path"):
            with before.all:
                left = SCENARIO_FILE.replace("move-work-forward-from-chat-bar/", "left-behind/")
                linked = HAND_WRITTEN_MAP.replace("### (S) Person --> Open Story UI Side Panel From Chat Bar", f"### (S) Person --> [Open Story UI Side Panel From Chat Bar](../{left}#story-open-story-ui-side-panel-from-chat-bar)")
                self.project = StoryMapProject.fresh(linked)
                self.project.write(left, "# Sub-epic: Integrate Practice Content Editor Apps In Chat Bar\n\n## Story: Open Story UI Side Panel From Chat Bar\n\n#### Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
                sub_epic = self.project.named("Integrate Practice Content Editor Apps In Chat Bar")
                with _files_read_again() as self.read_again:
                    self.answer = self.project.call_from_chat("epic.move_story_tests", **sub_epic, old_path="left-behind/integrate-practice-content-editor-apps-in-chat-bar")
                self.changes = ToolCall({}, self.project.root).session.graph.changes

            with it("should answer the move with the story map, refusing nothing"):
                expect(self.answer).not_to(have_key("error"))

            with it("should link the story on the story map to its scenarios file in the folder its path names"):
                expect(self.project.map.read_text(encoding="utf-8")).to(contain(f"[Open Story UI Side Panel From Chat Bar](../{SCENARIO_FILE}#story-open-story-ui-side-panel-from-chat-bar)"))

            with it("should leave no link on the story map to the folder its old path names"):
                expect(self.project.map.read_text(encoding="utf-8")).not_to(contain("left-behind/"))

            with it("should leave the knowledge graph holding no node of the story map that links to the folder its old path names"):
                expect(_map_nodes_naming(self.project, "left-behind/")).to(equal([]))

            with it("should read the story map again for nothing"):
                expect([file for files in self.read_again for file in files if file == MAP_FILE]).to(equal([]))

            with it("should fail in Python for nothing"):
                expect(self.changes.failure_of("python")).to(equal(""))

        with context("with a sub-epic whose story files a move already brought to its path, the story map still linking a story to its scenarios file in the folder its old path names"):
            with before.all:
                left = SCENARIO_FILE.replace("move-work-forward-from-chat-bar/", "left-behind/")
                linked = HAND_WRITTEN_MAP.replace("### (S) Person --> Open Story UI Side Panel From Chat Bar", f"### (S) Person --> [Open Story UI Side Panel From Chat Bar](../{left}#story-open-story-ui-side-panel-from-chat-bar)")
                self.project = StoryMapProject.fresh(linked)
                self.project.write(SCENARIO_FILE, "# Sub-epic: Integrate Practice Content Editor Apps In Chat Bar\n\n## Story: Open Story UI Side Panel From Chat Bar\n\n#### Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
                sub_epic = self.project.named("Integrate Practice Content Editor Apps In Chat Bar")
                self.answer = self.project.call_from_chat("epic.move_story_tests", **sub_epic, old_path="left-behind/integrate-practice-content-editor-apps-in-chat-bar")

            with it("should answer the move with the story map, refusing nothing"):
                expect(self.answer).not_to(have_key("error"))

            with it("should link the story on the story map to its scenarios file in the folder its path names"):
                expect(self.project.map.read_text(encoding="utf-8")).to(contain(f"[Open Story UI Side Panel From Chat Bar](../{SCENARIO_FILE}#story-open-story-ui-side-panel-from-chat-bar)"))

        # Card 13ae4a805e89: this repository's top epic Move Work Forward On Board was renamed on the map by hand, its
        # story files left in move-work-forward-on-session-board, so the graph read their stories under an epic the map
        # does not hold, and scenario.remove found none of them at the map's path. The move brings the whole epic's folder,
        # its sub-epics' folders inside it, to the path the map gives it.
        with context("with a top epic whose story files sit in the folder another name of it names, a sub-epic of a sub-epic among them, brought to its path"):
            with before.all:
                old, new = "story_tests/move-work-forward-on-session-board/steer-ticket-sessions/open-ticket-sessions/open_ticket_sessions_story.test.md", "story_tests/move-work-forward-on-board/steer-ticket-sessions/open-ticket-sessions/open_ticket_sessions_story.test.md"
                self.moved = new
                board_map = f"# (E) Move Work Forward On Board\n## (E) Steer Ticket Sessions\n### (E) [Open Ticket Sessions](../{old})\n#### (S) Person --> [Open Ticket Session](../{old}#story-open-ticket-session)\n"
                self.project = StoryMapProject.fresh(board_map)
                self.project.write(old, "# Sub-epic: Open Ticket Sessions\n\n## Story: Open Ticket Session\n\n#### Scenario: Open a new ticket\n\n*When* the Person opens a new ticket\n\n#### Scenario: Keep the ticket button off with no chat\n\n*When* the Person opens the board with no chat\n")
                self.answer = self.project.call_from_chat("epic.move_story_tests", **self.project.named("Move Work Forward On Board"), old_path="move-work-forward-on-session-board")
                self.removed = _failure(lambda: self.project.call_from_chat("scenario.remove", **self.project.named("Keep the ticket button off with no chat", new)))
                self.map_path = _part_named(self.project.call("story-map.show", file=new), "Open a new ticket")["read_path"]

            with it("should answer the move with the story map, refusing nothing"):
                expect(self.answer).not_to(have_key("error"))

            with it("should move the sub-epic's scenarios file into the folder the map's path names"):
                expect((self.project.root / self.moved).exists()).to(equal(True))

            with it("should leave nothing in the folder the other name names"):
                expect((self.project.root / "story_tests" / "move-work-forward-on-session-board").exists()).to(be_false)

            with it("should link the sub-epic and its story on the map to the moved scenarios file"):
                expect(self.project.map.read_text(encoding="utf-8")).not_to(contain("move-work-forward-on-session-board"))

            with it("should hold the scenarios at the map's path"):
                expect(self.map_path).to(equal("move-work-forward-on-board/steer-ticket-sessions/open-ticket-sessions/open-ticket-session/open-a-new-ticket"))

            with it("should let scenario.remove take a scenario out of the moved file"):
                expect((self.removed, "Keep the ticket button off" in self.project.text(self.moved))).to(equal((None, False)))

        # Card d5c47813ab39: story.new_scenario on the story map failed on 2026-12-12 for Switch Format On And Synch It,
        # whose scenarios sit in its own folder's file headed by the story alone. The cause was a put-off read after a
        # restart (fixed in 5a09b3886, card a8f3f31312ab); this holds that a story's own file, headed by no epic, takes a
        # scenario added through the map, which only a sub-epic's file was shown doing.
        with context("with a scenario added from a chat to a story named by the story map, its scenarios in its own folder's file headed by the story alone"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(FIRST_SCENARIOS_FILE, "## Story: Open Story UI Side Panel From Chat Bar\n\n### Domain terms\n\n- ++Side Panel++ — the pane beside the chat\n\n---\n\n## Behaviors\n\n#### Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
                self.answer = self.project.call_from_chat("story.new_scenario", **self.project.named("Open Story UI Side Panel From Chat Bar"), name="Press closes the editor")

            with it("should answer the addition, refusing nothing"):
                expect(self.answer).not_to(have_key("error"))

            with it("should put the new scenario in after the story's last scenario in its own scenarios file"):
                expect(self.project.text(FIRST_SCENARIOS_FILE)).to(contain("*When* the Person presses the side panel button\n\n#### Scenario: Press closes the editor"))

        # Card 90d6cee13b0c: the story map shows none of a story's scenarios, so a scenario added to a story named by the
        # map is put in its story test by the name the change gives it.
        with context("with a scenario added from a chat to a story named by the story map, its scenarios in its sub-epic's scenarios file and its story test in Python"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(SCENARIO_FILE, "# Sub-epic: Integrate Practice Content Editor Apps In Chat Bar\n\n## Story: Open Story UI Side Panel From Chat Bar\n\n#### Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
                self.project.write(STORY_TEST_FILE, HEADED_STORY_TEST)
                self.project.call_from_chat("story.new_scenario", **self.project.named("Open Story UI Side Panel From Chat Bar"), name="Press closes the editor")
                self.changes = ToolCall({}, self.project.root).session.graph.changes

            with it("should fail in Python for nothing"):
                expect(self.changes.failure_of("python")).to(equal(""))

            with it("should put the new scenario in after the story's last scenario in its story test"):
                expect(self.project.text(STORY_TEST_FILE).splitlines()[7:]).to(equal(['    with scenario("Press closes the editor"):', "        pass"]))

            # Card 7f1d5a4349a6: the scenario went into a new scenarios file in the story's folder, a second file of the
            # story's scenarios beside the one the graph names.
            with it("should put the new scenario in after the story's last scenario in the scenarios file that holds them"):
                expect(self.project.text(SCENARIO_FILE)).to(contain("*When* the Person presses the side panel button\n\n#### Scenario: Press closes the editor"))

            with it("should write no scenarios file in the story's folder"):
                expect((self.project.root / FIRST_SCENARIOS_FILE).exists()).to(be_false)

        # Card 32ff18843138 (issue #181): a format that writes changes late, as graph.synch or a replay of the change log
        # as the graph loads writes them, writes each from the map as it now stands. A new scenario was put with every
        # step the map now gives it, then each new step and And put again, so the story test held them twice and more.
        # Each step is found by its path and put only where the story test lacks it.
        with context("with a scenario, its steps and an And added while Python was switched off, then synched"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(FIRST_SCENARIOS_FILE, "# Story: Open Story UI Side Panel From Chat Bar\n\n## Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
                self.project.write(STORY_TEST_FILE, HEADED_STORY_TEST)
                for fidelity, other in (("scenarios", "markdown"), ("acceptance_tests", "typescript")):
                    self.project.call("fidelity-session-output.choose_format", session=SESSION_FILE, practice="stories", fidelity=fidelity, format=other, is_chosen=True)
                    self.project.call("fidelity-session-output.choose_format", session=SESSION_FILE, practice="stories", fidelity=fidelity, format="python", is_chosen=False)
                self.project.call("story.new_scenario", **self.project.named("Open Story UI Side Panel From Chat Bar", FIRST_SCENARIOS_FILE), name="Press closes the editor")
                added = self.project.named("Press closes the editor", FIRST_SCENARIOS_FILE)
                self.project.call("scenario.new_step", **added, step_type="when", text="the Person presses the side panel button again")
                self.project.call("scenario.new_step", **added, step_type="then", text="the editor closes")
                self.project.call("step.new_continuation", **self.project.named("the editor closes", FIRST_SCENARIOS_FILE), keyword="And", text="the chat bar shows the button")
                for fidelity in ("scenarios", "acceptance_tests"):
                    self.project.call("fidelity-session-output.choose_format", session=SESSION_FILE, practice="stories", fidelity=fidelity, format="python", is_chosen=True)
                self.project.call("graph.synch")
                self.written = self.project.text(STORY_TEST_FILE)

            with it("should write the new scenario with each of its steps once, in their order"):
                # Card 890959b3ddf7: each step's body is the line that fails until it is written, never a pass that
                # makes the scenario's test pass empty.
                expect(self.written.splitlines()[7:]).to(equal([
                    '    with scenario("Press closes the editor"):',
                    '        with when("the Person presses the side panel button again"):',
                    "            raise NotImplementedError",
                    '        with then("the editor closes"):',
                    "            raise NotImplementedError",
                    '        with and_("the chat bar shows the button"):',
                    "            raise NotImplementedError",
                ]))

        # Card d5c47813ab39: a step.remove the change log kept for a format behind was replayed on 2026-12-11 onto its
        # scenarios file, which the graph had read without the step: the replay found the next step at the removed one's
        # place and was refused, and every later change of the file waited behind it. A removal its own file holds
        # already is written only in the formats behind, and the step now at its place is left as it is. The story test
        # loses the step at the removed step's place among its scenario's steps, once for the two fidelities that write
        # it, never the step of the same kind the graph pairs with the scenarios file's step there.
        with context("with a step removed while Python was switched off, then synched, the step after it of its own kind"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(FIRST_SCENARIOS_FILE, "# Story: Open Story UI Side Panel From Chat Bar\n\n## Scenario: Press opens the editor\n\n*Given* the chat bar is open  \n*When* the Person opens the chat bar menu  \n*When* the Person presses the side panel button  \n*Then* the editor opens\n")
                self.project.write(STORY_TEST_FILE, 'from story_test import given, scenario, story, then, when\n\n# Story: Open Story UI Side Panel From Chat Bar\nwith story("Open Story UI Side Panel From Chat Bar"):\n    with scenario("Press opens the editor"):\n        with given("the chat bar is open"):\n            pass\n        with when("the Person opens the chat bar menu"):\n            pass\n        with when("the Person presses the side panel button"):\n            pass\n        with then("the editor opens"):\n            pass\n')
                for fidelity, other in (("scenarios", "markdown"), ("acceptance_tests", "typescript")):
                    self.project.call("fidelity-session-output.choose_format", session=SESSION_FILE, practice="stories", fidelity=fidelity, format=other, is_chosen=True)
                    self.project.call("fidelity-session-output.choose_format", session=SESSION_FILE, practice="stories", fidelity=fidelity, format="python", is_chosen=False)
                self.project.call("step.remove", **self.project.named("the Person opens the chat bar menu", FIRST_SCENARIOS_FILE))
                for fidelity in ("scenarios", "acceptance_tests"):
                    self.project.call("fidelity-session-output.choose_format", session=SESSION_FILE, practice="stories", fidelity=fidelity, format="python", is_chosen=True)
                self.synched = self.project.call("graph.synch")

            with it("should leave no format waiting"):
                expect(self.synched["waiting"]).to(equal([]))

            with it("should keep the step that took the removed step's place in the scenarios file"):
                expect(self.project.text(FIRST_SCENARIOS_FILE)).to(contain("*When* the Person presses the side panel button"))

            with it("should take the removed step out of the story test"):
                expect(self.project.text(STORY_TEST_FILE)).not_to(contain("the Person opens the chat bar menu"))

            with it("should keep the step that took the removed step's place in the story test"):
                expect(self.project.text(STORY_TEST_FILE)).to(contain('with when("the Person presses the side panel button")'))

        # Issue 288: a step renamed, then a step before it removed, each kept in the change log for a format behind; the
        # late replay looked for the renamed step at the number the removal then took from it.
        with context("with a step renamed and a step before it removed while Python was switched off, then synched"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(FIRST_SCENARIOS_FILE, "# Story: Open Story UI Side Panel From Chat Bar\n\n## Scenario: Press opens the editor\n\n*Given* the chat bar is open  \n*When* the Person opens the chat bar menu  \n*When* the Person presses the side panel button  \n*Then* the editor opens\n")
                self.project.write(STORY_TEST_FILE, 'from story_test import given, scenario, story, then, when\n\n# Story: Open Story UI Side Panel From Chat Bar\nwith story("Open Story UI Side Panel From Chat Bar"):\n    with scenario("Press opens the editor"):\n        with given("the chat bar is open"):\n            pass\n        with when("the Person opens the chat bar menu"):\n            pass\n        with when("the Person presses the side panel button"):\n            pass\n        with then("the editor opens"):\n            pass\n')
                for fidelity, other in (("scenarios", "markdown"), ("acceptance_tests", "typescript")):
                    self.project.call("fidelity-session-output.choose_format", session=SESSION_FILE, practice="stories", fidelity=fidelity, format=other, is_chosen=True)
                    self.project.call("fidelity-session-output.choose_format", session=SESSION_FILE, practice="stories", fidelity=fidelity, format="python", is_chosen=False)
                self.project.call("step.rename", **self.project.named("the Person presses the side panel button", FIRST_SCENARIOS_FILE), name="the Person presses the editor button")
                self.project.call("step.remove", **self.project.named("the Person opens the chat bar menu", FIRST_SCENARIOS_FILE))
                for fidelity in ("scenarios", "acceptance_tests"):
                    self.project.call("fidelity-session-output.choose_format", session=SESSION_FILE, practice="stories", fidelity=fidelity, format="python", is_chosen=True)
                self.synched = self.project.call("graph.synch")
                self.story_test = self.project.text(STORY_TEST_FILE)

            with it("should leave no format waiting"):
                expect(self.synched["waiting"]).to(equal([]))

            with it("should write the rename on the step renamed, and take the removed step out, in the story test"):
                steps = [line.strip() for line in self.story_test.splitlines() if line.strip().startswith("with ") and "scenario" not in line and "story(" not in line]
                expect(steps).to(equal(['with given("the chat bar is open"):', 'with when("the Person presses the editor button"):', 'with then("the editor opens"):']))

        # Card d38c48929817: an And or But step removed on its own is held by a step, not a scenario, and
        # Step.removal_replayed_in answered it not written, so it waited in the change log for every later synch.
        with context("with an And step removed while Python was switched off, then synched, another And step after it"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(FIRST_SCENARIOS_FILE, "# Story: Open Story UI Side Panel From Chat Bar\n\n## Scenario: Press opens the editor\n\n*Given* the chat bar is open  \n*And* the chat bar menu is open  \n*And* the side panel button shows  \n*When* the Person presses the side panel button  \n*Then* the editor opens\n")
                self.project.write(STORY_TEST_FILE, 'from story_test import and_, given, scenario, story, then, when\n\n# Story: Open Story UI Side Panel From Chat Bar\nwith story("Open Story UI Side Panel From Chat Bar"):\n    with scenario("Press opens the editor"):\n        with given("the chat bar is open"):\n            pass\n        with and_("the chat bar menu is open"):\n            pass\n        with and_("the side panel button shows"):\n            pass\n        with when("the Person presses the side panel button"):\n            pass\n        with then("the editor opens"):\n            pass\n')
                for fidelity, other in (("scenarios", "markdown"), ("acceptance_tests", "typescript")):
                    self.project.call("fidelity-session-output.choose_format", session=SESSION_FILE, practice="stories", fidelity=fidelity, format=other, is_chosen=True)
                    self.project.call("fidelity-session-output.choose_format", session=SESSION_FILE, practice="stories", fidelity=fidelity, format="python", is_chosen=False)
                self.project.call("step.remove", **self.project.named("the chat bar menu is open", FIRST_SCENARIOS_FILE))
                for fidelity in ("scenarios", "acceptance_tests"):
                    self.project.call("fidelity-session-output.choose_format", session=SESSION_FILE, practice="stories", fidelity=fidelity, format="python", is_chosen=True)
                self.synched = self.project.call("graph.synch")

            with it("should leave no format waiting"):
                expect(self.synched["waiting"]).to(equal([]))

            with it("should keep the And step that took the removed step's place in the scenarios file"):
                expect(self.project.text(FIRST_SCENARIOS_FILE)).to(contain("*And* the side panel button shows"))

            with it("should take the removed And step out of the story test"):
                expect(self.project.text(STORY_TEST_FILE)).not_to(contain("the chat bar menu is open"))

            with it("should keep the step it continued and the And step after it in the story test"):
                expect(self.project.text(STORY_TEST_FILE)).to(contain('with given("the chat bar is open"):\n            pass\n        with and_("the side panel button shows")'))

        # Card 32ff18843138: a scenario the story test holds with nothing in it holds only pass, which its first step
        # replaces rather than following.
        with context("with a step added to a scenario its story test holds with nothing in it"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(FIRST_SCENARIOS_FILE, "# Story: Open Story UI Side Panel From Chat Bar\n\n## Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
                self.project.write(STORY_TEST_FILE, HEADED_STORY_TEST)
                self.project.call("story.new_scenario", **self.project.named("Open Story UI Side Panel From Chat Bar", FIRST_SCENARIOS_FILE), name="Press closes the editor")
                self.project.call("scenario.new_step", **self.project.named("Press closes the editor", FIRST_SCENARIOS_FILE), step_type="then", text="the editor closes")
                self.written = self.project.text(STORY_TEST_FILE)

            with it("should put the step in place of the scenario's pass"):
                expect(self.written.splitlines()[7:]).to(equal(['    with scenario("Press closes the editor"):', '        with then("the editor closes"):', "            raise NotImplementedError"]))

        # Card 890959b3ddf7: a scenario moved before one its story test does not hold failed in Python, "python cannot
        # write one Scenario's own lines yet", though the story test had nothing to move, or another scenario to go before.
        with context("with a scenario moved before one its story test does not hold, and nothing the story test holds after that one"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(FIRST_SCENARIOS_FILE, "# Story: Open Story UI Side Panel From Chat Bar\n\n## Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n\n## Scenario: Press closes the editor\n\n*When* the Person presses the side panel button again\n")
                self.project.write(STORY_TEST_FILE, HEADED_STORY_TEST)
                self.project.call("story.new_scenario", **self.project.named("Open Story UI Side Panel From Chat Bar", FIRST_SCENARIOS_FILE), name="Press twice keeps it open")
                self.project.call_from_chat("scenario.move_before", **self.project.named("Press twice keeps it open", FIRST_SCENARIOS_FILE), other=self.project.named("Press closes the editor", FIRST_SCENARIOS_FILE))
                self.changes = ToolCall({}, self.project.root).session.graph.changes

            with it("should fail in Python for nothing"):
                expect(self.changes.failure_of("python")).to(equal(""))

            with it("should leave the scenario last in the story test"):
                expect([line.strip() for line in self.project.text(STORY_TEST_FILE).splitlines() if "with scenario(" in line]).to(equal(['with scenario("Press opens the editor"):', 'with scenario("Press twice keeps it open"):']))

        with context("with a scenario moved before one its story test does not hold, which a scenario the story test holds follows"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(FIRST_SCENARIOS_FILE, "# Story: Open Story UI Side Panel From Chat Bar\n\n## Scenario: Press closes the editor\n\n*When* the Person presses the side panel button again\n\n## Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
                self.project.write(STORY_TEST_FILE, HEADED_STORY_TEST)
                self.project.call("story.new_scenario", **self.project.named("Open Story UI Side Panel From Chat Bar", FIRST_SCENARIOS_FILE), name="Press twice keeps it open")
                self.project.call_from_chat("scenario.move_before", **self.project.named("Press twice keeps it open", FIRST_SCENARIOS_FILE), other=self.project.named("Press closes the editor", FIRST_SCENARIOS_FILE))
                self.changes = ToolCall({}, self.project.root).session.graph.changes

            with it("should fail in Python for nothing"):
                expect(self.changes.failure_of("python")).to(equal(""))

            with it("should move the scenario before the first one after it that the story test holds"):
                expect([line.strip() for line in self.project.text(STORY_TEST_FILE).splitlines() if "with scenario(" in line]).to(equal(['with scenario("Press twice keeps it open"):', 'with scenario("Press opens the editor"):']))

        # Issue #218: python failed a scenario's move, "python cannot write one Scenario's own lines yet", where its story
        # test held the scenario just before its target already, so the move had nothing to write there. The story's
        # block is made to take no move, as the block python failed on did not, so only a move that writes nothing passes.
        with context("with a scenario moved before one its story test already holds it just before"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(FIRST_SCENARIOS_FILE, "# Story: Open Story UI Side Panel From Chat Bar\n\n## Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n\n## Scenario: Press closes the editor\n\n*When* the Person presses the side panel button again\n\n## Scenario: Press twice keeps it open\n\n*When* the Person presses the side panel button twice\n")
                self.held = 'from story_test import scenario, story, when\n\n# Story: Open Story UI Side Panel From Chat Bar\nwith story("Open Story UI Side Panel From Chat Bar"):\n    with scenario("Press opens the editor"):\n        with when("the Person presses the side panel button"):\n            pass\n\n    with scenario("Press twice keeps it open"):\n        pass\n\n    with scenario("Press closes the editor"):\n        pass\n'
                self.project.write(STORY_TEST_FILE, self.held)
                with patch.object(StoryNode, "parts_moved_in_code", return_value=False):
                    self.project.call_from_chat("scenario.move_before", **self.project.named("Press twice keeps it open", FIRST_SCENARIOS_FILE), other=self.project.named("Press closes the editor", FIRST_SCENARIOS_FILE))
                self.changes = ToolCall({}, self.project.root).session.graph.changes

            with it("should fail in Python for nothing"):
                expect(self.changes.failure_of("python")).to(equal(""))

            with it("should leave the story test as it was"):
                expect(self.project.text(STORY_TEST_FILE)).to(equal(self.held))

        # Issue #218: the failed write named the scenarios file, which python never writes, not the story test it failed on.
        # Issue 286: python then failed every such move; the scenario's own block is moved before its target's instead.
        with context("with a scenario moved before one its story test holds it after, the story's block taking no move"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(FIRST_SCENARIOS_FILE, "# Story: Open Story UI Side Panel From Chat Bar\n\n## Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n\n## Scenario: Press closes the editor\n\n*When* the Person presses the side panel button again\n\n## Scenario: Press twice keeps it open\n\n*When* the Person presses the side panel button twice\n")
                self.project.write(STORY_TEST_FILE, 'from story_test import scenario, story, when\n\n# Story: Open Story UI Side Panel From Chat Bar\nwith story("Open Story UI Side Panel From Chat Bar"):\n    with scenario("Press opens the editor"):\n        with when("the Person presses the side panel button"):\n            pass\n\n    with scenario("Press closes the editor"):\n        pass\n\n    with scenario("Press twice keeps it open"):\n        pass\n')
                with patch.object(StoryNode, "parts_moved_in_code", return_value=False):
                    self.project.call_from_chat("scenario.move_before", **self.project.named("Press twice keeps it open", FIRST_SCENARIOS_FILE), other=self.project.named("Press closes the editor", FIRST_SCENARIOS_FILE))
                self.changes = ToolCall({}, self.project.root).session.graph.changes

            with it("should fail in Python for nothing"):
                expect(self.changes.failure_of("python")).to(equal(""))

            with it("should move the scenario's block, with its body, before its target's in the story test"):
                expect(self.project.text(STORY_TEST_FILE)).to(equal('from story_test import scenario, story, when\n\n# Story: Open Story UI Side Panel From Chat Bar\nwith story("Open Story UI Side Panel From Chat Bar"):\n    with scenario("Press opens the editor"):\n        with when("the Person presses the side panel button"):\n            pass\n\n    with scenario("Press twice keeps it open"):\n        pass\n\n    with scenario("Press closes the editor"):\n        pass\n'))

        # Card f21325449365: a step is at a path its place gives it (step-1), not its name, so a step renamed, then its
        # scenario renamed, is found again at the scenario's new path and its own step-1 when a format behind writes it.
        with context("with a step renamed, then its scenario renamed"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(FIRST_SCENARIOS_FILE, "# Story: Open Story UI Side Panel From Chat Bar\n\n## Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
                step = _part_named(self.project.call("story-map.show", file=FIRST_SCENARIOS_FILE), "the Person presses the side panel button")
                self.project.call("step.rename", **_subject(step), name="the Person presses the side panel's button")
                self.project.call("scenario.rename", **self.project.named("Press opens the editor", FIRST_SCENARIOS_FILE), name="Press shows the editor")
                call = ToolCall({}, self.project.root)
                graph = call.session.graph
                renamed = next(change for change in graph.changes.after(0) if change.node_type.endswith(".Step") and change.operation == "rename")
                self.found = graph.node_changed_by(renamed, call)

            with it("should find the step at its scenario's new path and its own place"):
                expect(self.found.read_path).to(equal(f"{CHAT_BAR_FOLDER}/open-story-ui-side-panel-from-chat-bar/press-shows-the-editor/step-1"))

        with context("with an epic renamed"):
            with before.all:
                self.project = _snapshot_project()
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.renaming = _failure(lambda: setattr(self, "shown", self.project.call("epic.rename", **self.project.named("Move Work Forward From Chat Bar"), name="Advance Work From Chat Bar")))

            with it("should save the rename"):
                _again(self.renaming)

            with it("should take the new name onto the knowledge graph without reading the map's files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should change only the epic's heading on the map"):
                removed, added = _changed(self.project.written, self.project.text(MAP_FILE))
                expect((removed, added)).to(equal((["# (E) Move Work Forward From Chat Bar"], ["# (E) Advance Work From Chat Bar"])))

            with it("should answer the map with the epic renamed"):
                expect(_part_named(self.shown, "Advance Work From Chat Bar")["read_path"]).to(equal("advance-work-from-chat-bar"))

        # A description edit writes only the lines under the node's heading, and the graph takes it, moving the lines of
        # every node below, so the next edit is written at the right lines.
        with context("with an epic's description edited, then a story below it renamed"):
            with before.all:
                self.project = _snapshot_project()
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.describing = _failure(lambda: setattr(self, "described", self.project.call("epic.edit_description", **self.project.named("Move Work Forward From Chat Bar"), description="Work moves forward from the chat bar.\n\nIt opens the board and the Story UI beside the chat.")))
                    self.described_text = self.project.text(MAP_FILE)
                    self.renaming = _failure(lambda: self.project.call("story.rename", **self.project.named("Open Story UI Side Panel From Chat Bar"), name="Open Story UI Beside The Chat"))

            with it("should save the description"):
                _again(self.describing)

            with it("should take the description onto the knowledge graph without reading the map's files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should change only the lines under the epic's heading"):
                removed, added = _changed(self.project.written, self.described_text)
                expect(([line for line in removed if line], [line for line in added if line])).to(equal(([CHAT_BAR_EPIC_DESCRIPTION], ["Work moves forward from the chat bar.", "It opens the board and the Story UI beside the chat."])))

            with it("should answer the map with the new description"):
                expect(_part_named(self.described, "Move Work Forward From Chat Bar")["description_text"]).to(equal("Work moves forward from the chat bar.\n\nIt opens the board and the Story UI beside the chat."))

            with it("should rename the story below at its own heading"):
                _again(self.renaming)
                removed, added = _changed(self.described_text, self.project.text(MAP_FILE))
                expect((removed, added)).to(equal((["#### (S) Person --> Open Story UI Side Panel From Chat Bar"], ["#### (S) Person --> Open Story UI Beside The Chat"])))

        # An increment's description is written in the thin slice: only the lines under its heading there change, and
        # the graph takes it, moving the lines of every increment below, so the next edit there is written at the right
        # lines.
        with context("with an increment's description edited, then an increment below it removed"):
            with before.all:
                self.project = _snapshot_project()
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.describing = _failure(lambda: setattr(self, "described", self.project.call("increment.edit_description", **self.project.named("Suggest The Next Step"), description="The chat proposes the next command.\n\nIt captures handoffs, corrections and decisions.\n\nNo slicing notes yet.")))
                    self.read_while_describing = self.read_again.call_count
                    self.described_slice = self.project.text(THIN_SLICE_FILE)
                self.removing = _failure(lambda: self.project.call("increment.remove", **self.project.named("Maybe Later")))

            with it("should save the description"):
                _again(self.describing)

            with it("should take the description onto the knowledge graph without reading any file again"):
                expect(self.read_while_describing).to(equal(0))

            with it("should leave the story map file as it was"):
                expect(self.project.text(MAP_FILE)).to(equal(self.project.written))

            with it("should change only the lines under the increment's heading in the thin slice"):
                removed, added = _changed(self.project.sliced, self.described_slice)
                expect(([line[:14] for line in removed if line], [line for line in added if line])).to(equal((["**Outcome:** t", "**Slicing note"], ["The chat proposes the next command.", "It captures handoffs, corrections and decisions.", "No slicing notes yet."])))

            with it("should answer the map with the new description"):
                expect(_part_named(self.described, "Suggest The Next Step")["description_text"]).to(equal("The chat proposes the next command.\n\nIt captures handoffs, corrections and decisions.\n\nNo slicing notes yet."))

            with it("should remove the increment below at its own lines"):
                _again(self.removing)
                removed, added = _changed(self.described_slice, self.project.text(THIN_SLICE_FILE))
                expect(([line for line in removed if line.startswith("#")], added)).to(equal((["### Increment 17: Maybe Later"], [])))

        # Card d18804959547: a scenarios file read by itself sits under a "Stories" epic the file never writes; every
        # edit of the file is still written at its own lines and taken onto the knowledge graph in place, without
        # reading the files again.
        with context("with a scenario described"):
            with before.all:
                self.project = _scenarios_snapshot_project()
                failing = self.project.named("An install that fails says what failed and how to fix it", SNAPSHOT_SCENARIO_FILE)
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.editing = _failure(lambda: self.project.call("scenario.edit_description", **failing, description="The install says what failed."))

            with it("should save the description"):
                _again(self.editing)

            with it("should take it onto the knowledge graph without reading the files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should write only the description under the scenario's heading"):
                removed, added = _changed(self.project.scenarios_given, self.project.text(SNAPSHOT_SCENARIO_FILE))
                expect((removed, [line for line in added if line])).to(equal(([], ["The install says what failed."])))

        with context("with a step added to a scenario"):
            with before.all:
                self.project = _scenarios_snapshot_project()
                failing = self.project.named("An install that fails says what failed and how to fix it", SNAPSHOT_SCENARIO_FILE)
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.adding = _failure(lambda: self.project.call("scenario.new_step", **failing, step_type="then", text="the app status row says what failed"))

            with it("should save the step"):
                _again(self.adding)

            with it("should take it onto the knowledge graph without reading the files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should write only the step's line, and the line break that ends the step line above it"):
                removed, added = _changed(self.project.scenarios_given, self.project.text(SNAPSHOT_SCENARIO_FILE))
                # The scenario ends with a Then, so a Then added is chained onto it as an And (card 27a56b0a00bc).
                expect((removed, added)).to(equal((removed, [removed[0].rstrip() + "  ", "  *And* the app status row says what failed"])))

        with context("with a step's text edited"):
            with before.all:
                self.project = _scenarios_snapshot_project()
                shown = self.project.call("story-map.show", file=SNAPSHOT_SCENARIO_FILE)
                step = _part_named(shown, "An install that fails says what failed and how to fix it")["steps"][1]
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.editing = _failure(lambda: setattr(self, "edited", self.project.call("step.rename", **_subject(step), name="the Person clicks the app status row")))

            with it("should save the step"):
                _again(self.editing)

            with it("should take it onto the knowledge graph without reading the files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should write only the step's line"):
                removed, added = _changed(self.project.scenarios_given, self.project.text(SNAPSHOT_SCENARIO_FILE))
                expect(([line.rstrip() for line in removed], [line.rstrip() for line in added])).to(equal((["*When* the Person opens the ++Story UI editor++ from the app status row"], ["*When* the Person clicks the app status row"])))

            with it("should answer the scenario with the step as it now says"):
                scenario = _part_named(self.edited, "An install that fails says what failed and how to fix it")
                expect(scenario["steps"][1]["text"]).to(equal("the Person clicks the app status row"))

        with context("with an And chained onto a step"):
            with before.all:
                self.project = _scenarios_snapshot_project()
                shown = self.project.call("story-map.show", file=SNAPSHOT_SCENARIO_FILE)
                step = _part_named(shown, "An install that fails says what failed and how to fix it")["steps"][1]
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.chaining = _failure(lambda: setattr(self, "chained", self.project.call("step.new_continuation", **_subject(step), keyword="and", text="the chat bar shows the install")))

            with it("should save the And"):
                _again(self.chaining)

            with it("should take it onto the knowledge graph without reading the files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should write only the And's line, indented under the step"):
                removed, added = _changed(self.project.scenarios_given, self.project.text(SNAPSHOT_SCENARIO_FILE))
                expect((removed, added)).to(equal(([], ["  *And* the chat bar shows the install  "])))

            with it("should answer the step with the And chained onto it"):
                scenario = _part_named(self.chained, "An install that fails says what failed and how to fix it")
                expect([chained["text"] for chained in scenario["steps"][1]["ands"]]).to(equal(["the chat bar shows the install"]))

        # (S) Edit Step Keyword And Text: only the keyword of a step's line changes.
        with context("with a step's keyword changed"):
            with before.all:
                self.project = _scenarios_snapshot_project()
                shown = self.project.call("story-map.show", file=SNAPSHOT_SCENARIO_FILE)
                self.step = _part_named(shown, "An install that fails says what failed and how to fix it")["steps"][1]
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.editing = _failure(lambda: setattr(self, "edited", self.project.call("step.edit_keyword", **_subject(self.step), keyword="Given")))

            with it("should save the step"):
                _again(self.editing)

            with it("should take it onto the knowledge graph without reading the files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should write only the keyword of the step's line"):
                removed, added = _changed(self.project.scenarios_given, self.project.text(SNAPSHOT_SCENARIO_FILE))
                expect(([line.rstrip() for line in removed], [line.rstrip() for line in added])).to(equal((["*When* the Person opens the ++Story UI editor++ from the app status row"], ["*Given* the Person opens the ++Story UI editor++ from the app status row"])))

            with it("should answer the scenario with the step under its new keyword"):
                scenario = _part_named(self.edited, "An install that fails says what failed and how to fix it")
                expect(scenario["steps"][1]["keyword"]).to(equal("Given"))

        with context("with a step's keyword changed to one that chains it onto the step above"):
            with before.all:
                self.project = _scenarios_snapshot_project()
                shown = self.project.call("story-map.show", file=SNAPSHOT_SCENARIO_FILE)
                step = _part_named(shown, "An install that fails says what failed and how to fix it")["steps"][1]
                self.editing = _failure(lambda: self.project.call("step.edit_keyword", **_subject(step), keyword="And"))

            with it("should refuse it, naming the keywords the step takes"):
                expect(lambda: _again(self.editing)).to(raise_error(StoryMapEditRefused, contain("takes Given, When or Then, not And")))

            with it("should leave the file as it was"):
                expect(self.project.text(SNAPSHOT_SCENARIO_FILE)).to(equal(self.project.scenarios_given))

        with context("with an example's field edited"):
            with before.all:
                self.project = _scenarios_snapshot_project()
                shown = self.project.call("story-map.show", file=SNAPSHOT_SCENARIO_FILE)
                example = _part_named(shown, "A Stories file's editor tile opens that file in the Story UI editor")["examples"][0]
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.editing = _failure(lambda: setattr(self, "edited", self.project.call("example.edit_field", **_subject(example), field="what it shows", text="the epics story-map.md holds")))

            with it("should save the field"):
                _again(self.editing)

            with it("should take it onto the knowledge graph without reading the files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should write only the example's row"):
                removed, added = _changed(self.project.scenarios_given, self.project.text(SNAPSHOT_SCENARIO_FILE))
                expect((removed, added)).to(equal((["| story-map.md | the epics, sub-epics and stories story-map.md holds |"], ["| story-map.md | the epics story-map.md holds |"])))

            with it("should answer the example with its row as it now reads"):
                example = _part_named(self.edited, "A Stories file's editor tile opens that file in the Story UI editor")["examples"][0]
                expect(example["row"]["what it shows"]).to(equal("the epics story-map.md holds"))

        with context("with a scenario added to a story"):
            with before.all:
                self.project = _scenarios_snapshot_project()
                story = self.project.named("Open Story UI Side Panel From Chat Bar", SNAPSHOT_SCENARIO_FILE)
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.adding = _failure(lambda: self.project.call("story.new_scenario", **story, name="Closing the side panel keeps the editor ready"))

            with it("should save the scenario"):
                _again(self.adding)

            with it("should take it onto the knowledge graph without reading the files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should write only the scenario's heading, at the level of the story's other scenarios"):
                removed, added = _changed(self.project.scenarios_given, self.project.text(SNAPSHOT_SCENARIO_FILE))
                expect((removed, [line.split(" <!--")[0] for line in added if line])).to(equal(([], ["#### Scenario: Closing the side panel keeps the editor ready"])))

        with context("with a scenario removed"):
            with before.all:
                self.project = _scenarios_snapshot_project()
                tile = self.project.named("A file of another practice has no story-map editor tile", SNAPSHOT_SCENARIO_FILE)
                with patch.object(SessionGraph, "read_again", autospec=True, side_effect=SessionGraph.read_again) as self.read_again:
                    self.removing = _failure(lambda: self.project.call("scenario.remove", **tile))

            with it("should save the removal"):
                _again(self.removing)

            with it("should take it onto the knowledge graph without reading the files again"):
                expect(self.read_again.call_count).to(equal(0))

            with it("should take out only the scenario's lines"):
                removed, added = _changed(self.project.scenarios_given, self.project.text(SNAPSHOT_SCENARIO_FILE))
                expect(([line for line in removed if line][:1], added)).to(equal((["#### Scenario: A file of another practice has no story-map editor tile"], [])))

        with context("with the last story moved out of the scenarios file that heads its sub-epic into one that headed no story yet (card 74c5be121f19)"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(SCENARIO_FILE, SHARED_SCENARIOS)
                self.project.write(JOINED_SCENARIOS_FILE, _JOINED_HEAD)
                for story in ("Open Story UI Side Panel From Chat Bar", "Open Kanban Side Panel From Chat Bar"):
                    self.project.call_from_chat("story.move_scenarios_to", **self.project.named(story), into=JOINED_SCENARIOS_FILE)
                self.held = _headings_and_counts(self.project)
                _built_again(self.project)
                self.read = _headings_and_counts(self.project)
                self.renamed = StoryMapProject.fresh()
                self.renamed.write(SCENARIO_FILE, _SHARED_HEAD + _KANBAN_TERM + "\n" + _KANBAN_SECTION)
                self.renamed.write(JOINED_SCENARIOS_FILE, _JOINED_HEAD)
                self.renamed.call_from_chat("story.move_scenarios_to", **self.renamed.named("Open Kanban Side Panel From Chat Bar"), into=JOINED_SCENARIOS_FILE)
                self.renamed.call_from_chat("epic.rename", **self.renamed.named("Integrate Practice Content Editor Apps In Chat Bar"), name="Open Editor Apps")

            with it("should head the sub-epic in the other file, as a fresh read of it does"):
                expect(self.held["SubEpic", "Integrate Practice Content Editor Apps In Chat Bar"]).to(equal(self.read["SubEpic", "Integrate Practice Content Editor Apps In Chat Bar"]))

            with it("should count each story's scenarios as a fresh read of it does"):
                expect(self.held).to(equal(self.read))

            with it("should write a new name given the sub-epic straight after in the other file's heading"):
                expect([line for path in self.renamed.root.glob("story_tests/**/open_side_panels_story.test.md") for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("# ")]).to(equal(["# Sub-epic: Open Editor Apps"]))

        with context("with a second scenario added to a story, and a step to its first (card 74c5be121f19)"):
            with before.all:
                self.project = StoryMapProject.fresh()
                self.project.write(SCENARIO_FILE, SHARED_SCENARIOS)
                story = self.project.named("Open Story UI Side Panel From Chat Bar")
                self.project.call_from_chat("story.new_scenario", **story, name="Press it twice")
                self.project.call_from_chat("scenario.new_step", file=SCENARIO_FILE, read_path=f"{story['read_path']}/press-opens-the-editor", step_type="then", text="the board stays open")
                self.held = _headings_and_counts(self.project)
                _built_again(self.project)

            with it("should count the story's scenarios, and each scenario's steps, as a fresh read does"):
                expect(self.held).to(equal(_headings_and_counts(self.project)))

        with context("with a story renamed, or the stories beside it removed (card 74c5be121f19)"):
            with before.all:
                self.held, self.read = [], []
                for name in ("Handle Artifacts", "Open Kanban Side Panel From Chat Bars"):
                    project = StoryMapProject.fresh()
                    project.call_from_chat("story.rename", **project.named("Trace Story Through Artifacts"), name=name)
                    self.held.append(_name_facts(project))
                    _built_again(project)
                    self.read.append(_name_facts(project))
                self.left = StoryMapProject.fresh()
                for name in ("Trace Story Through Artifacts", "Open Kanban Side Panel From Chat Bar"):
                    self.left.call_from_chat("story.remove", **self.left.named(name))

            with it("should hold what the story map's rules read of the new name, and of the names beside it, as a fresh read does"):
                expect(self.held).to(equal(self.read))

            with it("should hold the sub-epic left with one story as holding too few"):
                expect(_name_facts(self.left)["SubEpic", "Integrate Practice Content Editor Apps In Chat Bar"]).to(have_keys(child_count=1, child_band="error"))

    # Scout-9 (ee30a80e12d4): a renamed story whose heading is a link keeps the link.
    with context("whose story heading is a link, renamed"):
        with before.all:
            self.project = StoryMapProject.fresh(_laid_out(HAND_WRITTEN_MAP).replace("--> Trace Story Through Artifacts\n", "--> [Trace Story Through Artifacts](../docs/trace.md)\n"))
            self.project.write("docs/trace.md", "# Trace\n")
            self.project.call("story.rename", **self.project.named("Trace Story Through Artifacts"), name="Follow Story Through Artifacts")

        with it("should rename the story inside its link"):
            expect(self.project.text(MAP_FILE)).to(contain("--> [Follow Story Through Artifacts](../docs/trace.md)\n"))

    # Scout-8 (ab8e96e3bb77): renaming a story on a map with a scenarios file beside it changes only its heading,
    # every time.
    with context("whose story is renamed again and again, a scenarios file beside its map"):
        with before.all:
            self.project = _orders_project()
            self.maps = []
            for was, name in (("Submit Order 1", "Submit Order"), ("Submit Order", "Submit Order 1"), ("Submit Order 1", "Submit Order")):
                self.project.call("story.rename", **self.project.named(was), name=name)
                self.maps.append(self.project.text(MAP_FILE))

        # Card c5873405647e: an edit of a story's heading on the map links it to its scenarios file.
        with it("should change only the story's heading on the first rename, linked to its scenarios file"):
            expect(_changed(ORDERS_MAP, self.maps[0])).to(equal((["### (S) Customer --> Submit Order 1"], [f"### (S) Customer --> [Submit Order](../{ORDERS_SCENARIOS_FILE}#story-submit-order)"])))

        with it("should put the map back as it was on the rename back, the story still linked to its scenarios file"):
            expect(self.maps[1]).to(equal(ORDERS_MAP.replace("--> Submit Order 1\n", f"--> [Submit Order 1](../{ORDERS_SCENARIOS_FILE}#story-submit-order-1)\n")))

        with it("should change only the story's heading on the rename after"):
            expect(self.maps[2]).to(equal(self.maps[0]))

    with context("whose story is renamed to the name of another story on the map"):
        with before.all:
            self.project = StoryMapProject.fresh(_laid_out(PAYING_MAP))
            self.written = self.project.text(MAP_FILE)
            card = self.project.named("Pay By Card")
            self.renaming = _failure(lambda: self.project.call("story.rename", **card, name="Trace Story Through Artifacts"))

        with it("should refuse the rename, saying another story on the map has that name"):
            expect(lambda: _again(self.renaming)).to(raise_error(StoryMapEditRefused, contain("another story on .context/story-map.md is called Trace Story Through Artifacts")))

        with it("should leave the file as it was"):
            expect(self.project.text(MAP_FILE)).to(equal(self.written))

    with context("given a new story named as another story on the map"):
        with before.all:
            self.project = StoryMapProject.fresh(_laid_out(PAYING_MAP))
            payment = self.project.named("Take Payment")
            self.adding = _failure(lambda: self.project.call("epic.new_story", **payment, name="Trace Story Through Artifacts"))

        with it("should refuse the new story, saying another story on the map has that name"):
            expect(lambda: _again(self.adding)).to(raise_error(StoryMapEditRefused, contain("another story on .context/story-map.md is called Trace Story Through Artifacts")))

    # Card d18279df00df: a scenario's id named its file and its own name only, so the second story's scenario of one name
    # was the first story's node, and a rename to the name of another story's scenario was refused.
    with context("holding two stories whose scenarios file gives each a scenario of one name"):
        with before.all:
            self.project = StoryMapProject.fresh(_laid_out(SHELF_MAP))
            self.project.write(SHELF_SCENARIOS_FILE, SHELF_SCENARIOS)
            self.project.call("step.rename", file=SHELF_SCENARIOS_FILE, read_path="sell-books/take-orders/cancel-order/on-its-shelf/step-3", name="the book is on sale again")
            self.stepped = self.project.text(SHELF_SCENARIOS_FILE)
            self.renaming = _failure(lambda: self.project.call("scenario.rename", file=SHELF_SCENARIOS_FILE, read_path="sell-books/take-orders/place-order/kept", name="On its shelf"))

        with it("should rename a step of the second story's scenario in that scenario alone"):
            expect(self.stepped).to(equal(SHELF_SCENARIOS.replace("the book is back on sale", "the book is on sale again")))

        with it("should rename a scenario of the first story to the name of the second story's scenario"):
            _again(self.renaming)
            expect(_lines_starting(self.project.text(SHELF_SCENARIOS_FILE), "#### Scenario: On its shelf")).to(equal(2))

    with context("holding two stories whose scenarios file gives each an outline, one renamed to the other's name"):
        with before.all:
            self.project = StoryMapProject.fresh(_laid_out(SHELF_MAP))
            self.project.write(SHELF_SCENARIOS_FILE, SHELF_OUTLINES)
            self.project.call("scenario.rename", file=SHELF_SCENARIOS_FILE, read_path="sell-books/take-orders/place-order/kept", name="On its shelf")
            self.ids = (_held_ids(self.project, SHELF_SCENARIOS_FILE), _fresh_ids(self.project, SHELF_SCENARIOS_FILE))

        with it("should give each outline, its steps and its own examples the id a fresh read gives"):
            expect(self.ids[0]).to(equal(self.ids[1]))

    # Card 260305b8af37: a rename called only the renamed scenario by a new id, and its steps kept the old one, so the
    # graph's ids differed from a fresh read's until the file was read again, and a UX map's step links lost their joins.
    with context("holding two stories whose scenarios file gives each a scenario of one name, a scenario renamed into that name and out of it"):
        with before.all:
            self.project = StoryMapProject.fresh(_laid_out(SHELF_MAP))
            self.project.write(SHELF_SCENARIOS_FILE, SHELF_SCENARIOS)
            self.ids = []
            for tool, read_path, name in (
                ("scenario.rename", "sell-books/take-orders/place-order/kept", "On its shelf"),
                ("scenario.rename", "sell-books/take-orders/place-order/on-its-shelf", "Kept again"),
                ("scenario.rename", "sell-books/take-orders/place-order/kept-again", "On its shelf"),
                ("story.rename", "sell-books/take-orders/cancel-order", "Withdraw Order"),
            ):
                self.project.call(tool, file=MAP_FILE if tool == "story.rename" else SHELF_SCENARIOS_FILE, read_path=read_path, name=name)
                self.ids.append((_held_ids(self.project, SHELF_SCENARIOS_FILE), _fresh_ids(self.project, SHELF_SCENARIOS_FILE)))

        with it("should give each scenario and step of the file the id a fresh read gives, once a scenario is renamed into the other story's scenario's name"):
            expect(self.ids[0][0]).to(equal(self.ids[0][1]))

        with it("should give each scenario and step of the file the id a fresh read gives, once that scenario is renamed out of it again"):
            expect(self.ids[1][0]).to(equal(self.ids[1][1]))

        with it("should give each scenario and step of the file the id a fresh read gives, once a story holding one of the two is renamed"):
            expect(self.ids[3][0]).to(equal(self.ids[3][1]))

    # Card d929f8c5fa3a: no node tool added an example to a story's own Examples table, which its scenarios share, so
    # the scenarios file and the story test's examples line could only be written by hand.
    with context("holding a story whose scenarios file keeps an Examples table and whose story test carries its examples, given an example"):
        with before.all:
            self.project = _shelf_examples_project()
            started = time.monotonic()
            self.adding = _failure(lambda: self.project.call("story.new_example", file=SHELF_SCENARIOS_FILE, read_path="sell-books/take-orders/place-order", cells={"book": "Grand Atlas", "price": "20"}))
            self.took = time.monotonic() - started

        with it("should take the example within a second"):
            _again(self.adding)
            expect(self.took < 1.0).to(equal(True))

        with it("should write only the example's row, after the last row of the story's table"):
            expect(self.project.text(SHELF_SCENARIOS_FILE)).to(equal(SHELF_EXAMPLES.replace("| Tiny Tales | 5 |\n", "| Tiny Tales | 5 |\n| Grand Atlas | 20 |\n", 1)))

        with it("should write the example on the line its story test carries the story's examples on"):
            expect(self.project.text(PLACE_ORDER_TEST_FILE)).to(equal(PLACE_ORDER_TEST.replace('"price": "5"}}', '"price": "5"}, "Grand Atlas": {"book": "Grand Atlas", "price": "20"}}', 1)))

        with it("should fail in Python for nothing"):
            expect(ToolCall({}, self.project.root).session.graph.changes.failure_of("python")).to(equal(""))

        with it("should hold the example under the story, with the ids a fresh read gives"):
            expect(_held_ids(self.project, SHELF_SCENARIOS_FILE)).to(equal(_fresh_ids(self.project, SHELF_SCENARIOS_FILE)))

    with context("holding a story with no Examples table and a story test, given its first example in a table of its own"):
        with before.all:
            self.project = _shelf_examples_project()
            started = time.monotonic()
            self.adding = _failure(lambda: self.project.call("story.new_example", file=SHELF_SCENARIOS_FILE, read_path="sell-books/take-orders/cancel-order", cells={"book": "Night Trains", "reason": "changed mind"}, table="cancelled books"))
            self.took = time.monotonic() - started

        with it("should take the example within a second"):
            _again(self.adding)
            expect(self.took < 1.0).to(equal(True))

        with it("should write an Examples heading under the story, the table's group heading, its columns and its row, before its first scenario"):
            table = "### Examples\n\n#### cancelled books\n\n| book | reason |\n| --- | --- |\n| Night Trains | changed mind |\n\n"
            expect(self.project.text(SHELF_SCENARIOS_FILE)).to(equal(SHELF_EXAMPLES.replace("## Story: Cancel Order\n\n", "## Story: Cancel Order\n\n" + table, 1)))

        with it("should write the example on a line of its own above the story's block in its story test"):
            line = '# background-examples: {"Night Trains": {"book": "Night Trains", "reason": "changed mind", "group": "cancelled books"}}\n'
            expect(self.project.text(CANCEL_ORDER_TEST_FILE)).to(equal(CANCEL_ORDER_TEST.replace('with story("Cancel Order")', line + 'with story("Cancel Order")', 1)))

        with it("should hold the example under the story, with the ids a fresh read gives"):
            expect(_held_ids(self.project, SHELF_SCENARIOS_FILE)).to(equal(_fresh_ids(self.project, SHELF_SCENARIOS_FILE)))

        with it("should read back from its story test the example a fresh read of its scenarios file gives, its group with it"):
            expect(_story_test_examples(self.project, CANCEL_ORDER_TEST_FILE)).to(equal({"Night Trains": _fresh_examples(self.project, SHELF_SCENARIOS_FILE)["Night Trains"]}))

    with context("holding a story whose scenarios file keeps an Examples table, given examples its table cannot take"):
        with before.all:
            self.project = _shelf_examples_project()
            story = {"file": SHELF_SCENARIOS_FILE, "read_path": "sell-books/take-orders/place-order"}
            self.unknown = _failure(lambda: self.project.call("story.new_example", **story, cells={"book": "Grand Atlas", "weight": "2 kg"}))
            self.taken = _failure(lambda: self.project.call("story.new_example", **story, cells={"book": "Tiny Tales", "price": "7"}))

        with it("should refuse a column the table does not have, naming its columns"):
            expect(lambda: _again(self.unknown)).to(raise_error(StoryMapEditRefused, contain("no column weight; its columns are book, price")))

        with it("should refuse a name another of its rows has"):
            expect(lambda: _again(self.taken)).to(raise_error(StoryMapEditRefused, contain("already has an example called Tiny Tales")))

        with it("should leave the file as it was"):
            expect(self.project.text(SHELF_SCENARIOS_FILE)).to(equal(SHELF_EXAMPLES))

    # Card bcc401f28ddf, the review of card d929f8c5fa3a: a pipe in a cell was written as a slash, and the cases below
    # had no example.
    with context("holding a story whose scenarios file keeps an Examples table, given an example a cell of which holds a pipe"):
        with before.all:
            self.project = _shelf_examples_project()
            self.adding = _failure(lambda: self.project.call("story.new_example", file=SHELF_SCENARIOS_FILE, read_path="sell-books/take-orders/place-order", cells={"book": "Tiny | Atlas", "price": "20"}))

        with it("should write the pipe escaped, as a markdown table cell writes one"):
            _again(self.adding)
            expect(self.project.text(SHELF_SCENARIOS_FILE)).to(equal(SHELF_EXAMPLES.replace("| Tiny Tales | 5 |\n", "| Tiny Tales | 5 |\n| Tiny \\| Atlas | 20 |\n", 1)))

        with it("should read the cell back from the scenarios file as it was typed"):
            expect(_fresh_examples(self.project, SHELF_SCENARIOS_FILE)).to(have_key("Tiny | Atlas", {"book": "Tiny | Atlas", "price": "20"}))

        with it("should write the cell as it was typed on the line its story test carries the story's examples on"):
            expect(self.project.text(PLACE_ORDER_TEST_FILE)).to(contain('"Tiny | Atlas": {"book": "Tiny | Atlas", "price": "20"}'))

    with context("holding a story whose scenarios file keeps two Examples tables, given an example naming neither"):
        with before.all:
            self.project = _shelf_project_without_story_tests(SHELF_TWO_TABLES)
            self.adding = _failure(lambda: self.project.call("story.new_example", file=SHELF_SCENARIOS_FILE, read_path="sell-books/take-orders/place-order", cells={"book": "Night Trains"}))

        with it("should refuse the example, naming each table"):
            expect(lambda: _again(self.adding)).to(raise_error(StoryMapEditRefused, contain("name one of priced books, gift books")))

        with it("should leave the file as it was"):
            expect(self.project.text(SHELF_SCENARIOS_FILE)).to(equal(SHELF_TWO_TABLES))

    with context("holding a story whose Examples heading holds a table, given an example of a group it has no table of"):
        with before.all:
            self.project = _shelf_project_without_story_tests(SHELF_EXAMPLES)
            self.adding = _failure(lambda: self.project.call("story.new_example", file=SHELF_SCENARIOS_FILE, read_path="sell-books/take-orders/place-order", cells={"book": "Grand Atlas", "wrap": "gold"}, table="gift books"))

        with it("should write the group's heading, its columns and its row after the story's table, under its Examples heading"):
            _again(self.adding)
            table = "| Tiny Tales | 5 |\n\n#### gift books\n\n| book | wrap |\n| --- | --- |\n| Grand Atlas | gold |\n"
            expect(self.project.text(SHELF_SCENARIOS_FILE)).to(equal(SHELF_EXAMPLES.replace("| Tiny Tales | 5 |\n", table, 1)))

        with it("should hold the example under the story, with the ids a fresh read gives"):
            expect(_held_ids(self.project, SHELF_SCENARIOS_FILE)).to(equal(_fresh_ids(self.project, SHELF_SCENARIOS_FILE)))

    with context("holding a story whose Examples table has no example or name column, given examples its first column does not name"):
        with before.all:
            self.project = _shelf_project_without_story_tests(SHELF_EXAMPLES)
            story = {"file": SHELF_SCENARIOS_FILE, "read_path": "sell-books/take-orders/place-order"}
            self.unnamed = _failure(lambda: self.project.call("story.new_example", **story, cells={"price": "7"}))
            self.named_otherwise = _failure(lambda: self.project.call("story.new_example", **story, cells={"book": "Grand Atlas", "price": "7"}, name="atlas"))

        with it("should refuse an example whose first column is empty, asking for its name"):
            expect(lambda: _again(self.unnamed)).to(raise_error(StoryMapEditRefused, contain("named in its book column: give the example a name")))

        with it("should refuse a name its first column says otherwise"):
            expect(lambda: _again(self.named_otherwise)).to(raise_error(StoryMapEditRefused, contain("its book column names each example and says Grand Atlas, not atlas")))

        with it("should leave the file as it was"):
            expect(self.project.text(SHELF_SCENARIOS_FILE)).to(equal(SHELF_EXAMPLES))

    with context("holding a story whose outline keeps an Examples table of its own, given an example the story's scenarios share"):
        with before.all:
            self.project = _shelf_project_without_story_tests(SHELF_OUTLINES)
            self.adding = _failure(lambda: self.project.call("story.new_example", file=SHELF_SCENARIOS_FILE, read_path="sell-books/take-orders/place-order", cells={"book": "Grand Atlas"}))

        with it("should write the story's own Examples heading and table before its outline"):
            _again(self.adding)
            table = "## Story: Place Order\n\n### Examples\n\n| book |\n| --- |\n| Grand Atlas |\n\n"
            expect(self.project.text(SHELF_SCENARIOS_FILE)).to(equal(SHELF_OUTLINES.replace("## Story: Place Order\n\n", table, 1)))

        with it("should leave the outline's Examples table as it was"):
            expect(self.project.text(SHELF_SCENARIOS_FILE)).to(contain("#### Examples\n\n| scenario | count |\n| --- | --- |\n| one book | 1 |\n"))

        with it("should hold the example under the story, with the ids a fresh read gives"):
            expect(_held_ids(self.project, SHELF_SCENARIOS_FILE)).to(equal(_fresh_ids(self.project, SHELF_SCENARIOS_FILE)))

    with context("holding a story with no story test, given an example"):
        with before.all:
            self.project = _shelf_project_without_story_tests(SHELF_EXAMPLES)
            self.adding = _failure(lambda: self.project.call("story.new_example", file=SHELF_SCENARIOS_FILE, read_path="sell-books/take-orders/place-order", cells={"book": "Grand Atlas", "price": "20"}))

        with it("should write the example's row in its scenarios file"):
            _again(self.adding)
            expect(self.project.text(SHELF_SCENARIOS_FILE)).to(equal(SHELF_EXAMPLES.replace("| Tiny Tales | 5 |\n", "| Tiny Tales | 5 |\n| Grand Atlas | 20 |\n", 1)))

        with it("should write no story test"):
            expect(sorted(str(path.relative_to(self.project.root)) for path in (self.project.root / "story_tests").rglob("*.py"))).to(equal([]))

        with it("should fail in Python for nothing"):
            expect(ToolCall({}, self.project.root).session.graph.changes.failure_of("python")).to(equal(""))

    # Card 53fd2e4e3b1a: the map an edit saved is kept for the next call by the session's graph, in a table of weak
    # keys (*MapsKeptAfterEdits*), and a kept map that held the graph would keep a graph whose story map was edited
    # once the session let go of it. The let-go closes the practices' nodes and readings (card e7b35642083b), so the
    # kept map holds none of it. Last in the file, since every context after it would open the graph again.
    with context("with a story and a step of its scenarios renamed, then its graph let go of by the session"):
        with before.all:
            self.project = StoryMapProject.fresh()
            self.project.write(FIRST_SCENARIOS_FILE, "# Story: Open Story UI Side Panel From Chat Bar\n\n## Scenario: Press opens the editor\n\n*When* the Person presses the side panel button\n")
            self.project.call("step.rename", **self.project.named("the Person presses the side panel button", FIRST_SCENARIOS_FILE), name="the Person clicks the side panel button")
            self.project.call("story.rename", **self.project.named("Trace Story Through Artifacts"), name="Follow Story Through Artifacts")
            session_graph = ToolCall({}, self.project.root).session.session_graph
            self.let_go = weakref.ref(session_graph.graph)
            session_graph.let_go_when_idle(time.monotonic() + IDLE_GRAPH_SECONDS + 1)
            gc.collect()

        with it("should keep none of the graph, so a collection frees it"):
            expect(self.let_go()).to(equal(None))

    # Card 74c5be121f19 (was 2944b1d6112c): an example a story shares was called by its file and its name alone, so the second
    # story's took the node of the first, its row and its story test with it.
    with context("holding two stories of one scenarios file, the second given an example named as one of the first is"):
        with before.all:
            self.project = _shelf_examples_project()
            self.project.call("story.new_example", file=SHELF_SCENARIOS_FILE, read_path="sell-books/take-orders/cancel-order", cells={"book": "Tiny Tales", "reason": "torn"})
            self.examples = _example_rows(self.project, SHELF_SCENARIOS_FILE)
            self.ids = [(_held_ids(self.project, SHELF_SCENARIOS_FILE), _fresh_ids(self.project, SHELF_SCENARIOS_FILE))]
            self.tests = (self.project.text(PLACE_ORDER_TEST_FILE), self.project.text(CANCEL_ORDER_TEST_FILE))
            self.project.call("story.rename", file=MAP_FILE, read_path="sell-books/take-orders/cancel-order", name="Withdraw Order")
            self.ids.append((_held_ids(self.project, SHELF_SCENARIOS_FILE), _fresh_ids(self.project, SHELF_SCENARIOS_FILE)))

        with it("should hold an example under each story, with its own row on its own line"):
            expect(self.examples).to(equal([
                ("sell-books/take-orders/cancel-order/tiny-tales", "torn", "| Tiny Tales | torn |"),
                ("sell-books/take-orders/place-order/tiny-tales", "5", "| Tiny Tales | 5 |"),
            ]))

        with it("should give each example the id a fresh read gives"):
            expect(self.ids[0][0]).to(equal(self.ids[0][1]))

        with it("should give each example the id a fresh read gives once one of the two stories is renamed"):
            expect(self.ids[1][0]).to(equal(self.ids[1][1]))

        with it("should write the example in the story test of the second story alone"):
            line = '# background-examples: {"Tiny Tales": {"book": "Tiny Tales", "reason": "torn"}}\n'
            expect(self.tests).to(equal((PLACE_ORDER_TEST, CANCEL_ORDER_TEST.replace('with story("Cancel Order")', line + 'with story("Cancel Order")', 1))))

    # Card 74c5be121f19: the graph placed every row on the first line of the file that named one alike, so an edit of the
    # second outline's row wrote over the first's.
    with context("holding two stories whose outlines each have a row of one name, the row of the second edited"):
        with before.all:
            self.project = _shelf_project_without_story_tests(SHELF_OUTLINES)
            self.project.call("example.edit_field", file=SHELF_SCENARIOS_FILE, read_path="sell-books/take-orders/cancel-order/on-its-shelf/one-book", field="count", text="4")

        with it("should change that row and no other line"):
            expect(self.project.text(SHELF_SCENARIOS_FILE)).to(equal(SHELF_OUTLINES.replace("| one book | 3 |", "| one book | 4 |")))

        with it("should hold each row as a fresh read gives it"):
            expect(_example_rows(self.project, SHELF_SCENARIOS_FILE)).to(equal([
                ("sell-books/take-orders/cancel-order/on-its-shelf/one-book", "4", "| one book | 4 |"),
                ("sell-books/take-orders/place-order/kept/one-book", "1", "| one book | 1 |"),
            ]))

    # Card 74c5be121f19 (was c303ed9298bd): the renamed nodes were let go of and held again without asking whether another
    # node holds their new id, and the second held pushed the first out of the graph.
    with context("holding a scenario renamed to a name that gives two nodes of its file one id"):
        with before.all:
            self.project = _shelf_project_without_story_tests(SHELF_THREE_SCENARIOS)
            kept = {"file": SHELF_SCENARIOS_FILE, "read_path": "sell-books/take-orders/place-order/kept"}
            self.refusals = [_failure(lambda name=name: self.project.call("scenario.rename", **kept, name=name)) for name in ("Cancel Order/On its shelf", "On its shelf")]
            self.ids = (_held_ids(self.project, SHELF_SCENARIOS_FILE), _fresh_ids(self.project, SHELF_SCENARIOS_FILE))

        # Card 967f33d57d1f: refused before any line is written, naming the scenario already there.
        with it("should refuse the rename to the name of another scenario of its story"):
            expect(lambda: _again(self.refusals[0])).to(raise_error(NodeNotRenamable))

        with it("should refuse the rename that gives another scenario the id a third one holds"):
            expect(lambda: _again(self.refusals[1])).to(raise_error(StoryMapEditRefused))

        with it("should leave the scenarios file as it was"):
            expect(self.project.text(SHELF_SCENARIOS_FILE)).to(equal(SHELF_THREE_SCENARIOS))

        with it("should hold every scenario and step a fresh read gives"):
            expect(self.ids[0]).to(equal(self.ids[1]))

    # Card 74c5be121f19 (was 8e4cc202707f): each kind of node whose id names a scenario or a story, beside a fresh read. A
    # story's own background, a row whose name holds a colon and the rows of a scenario made an outline kept another id.
    with context("holding a scenarios file each kind of whose nodes is named by a scenario or story renamed"):
        with before.all:
            kept, place_order = "sell-books/take-orders/place-order/kept", "sell-books/take-orders/place-order"
            given = "*Given* a quiet morning  \n  *And* an open till\n\n"
            # Far enough above the first story's heading that the file's title names the story it stands under.
            alone = "#### Scenario: Alone\n\n" + "*When* a book is sold\n*Then* it is gone\n\n" * 7
            naming_no_row = SHELF_OUTLINES.replace("| scenario | count |\n| --- | --- |\n| one book | ", "| count |\n| --- |\n| ")
            self.ids = {of: _ids_once_renamed(scenarios, path, *edits) for of, (scenarios, path, *edits) in {
                "own background": (SHELF_SCENARIOS.replace("#### Scenario: Kept\n\n", f"#### Scenario: Kept\n\n##### Background\n\n{given}"), kept),
                "shared background": (SHELF_SCENARIOS.replace("## Story: Place Order\n\n", f"## Story: Place Order\n\n### Background\n\n{given}"), place_order),
                "rows by place": (naming_no_row, kept),
                "row with a colon": (SHELF_OUTLINES.replace("one book", "at 9:30"), kept),
                "shared examples": (SHELF_EXAMPLES, place_order),
                "no story": (SHELF_SCENARIOS.replace("## Story: Place Order", f"{alone}## Story: Place Order"), "sell-books/take-orders/sub-epic-take-orders/alone"),
                "made an outline": (SHELF_OUTLINES.replace("Scenario Outline", "Scenario"), kept, "scenario.make_outline"),
            }.items()}

        with it("should give a scenario with a background of its own the ids a fresh read gives"):
            held, fresh = self.ids["own background"]
            expect(held).to(equal(fresh))

        with it("should give a story whose scenarios share a background the ids a fresh read gives"):
            held, fresh = self.ids["shared background"]
            expect(held).to(equal(fresh))

        with it("should give the rows of an outline that names none of them the ids a fresh read gives"):
            held, fresh = self.ids["rows by place"]
            expect(held).to(equal(fresh))

        with it("should give a row whose name holds a colon the id a fresh read gives"):
            held, fresh = self.ids["row with a colon"]
            expect(held).to(equal(fresh))

        with it("should give the examples a story shares the ids a fresh read gives"):
            held, fresh = self.ids["shared examples"]
            expect(held).to(equal(fresh))

        with it("should give a scenario under no story the ids a fresh read gives"):
            held, fresh = self.ids["no story"]
            expect(held).to(equal(fresh))

        with it("should give the rows of a scenario made an outline the ids a fresh read gives"):
            held, fresh = self.ids["made an outline"]
            expect(held).to(equal(fresh))

    # Card 74c5be121f19 (was 18f0eefae679): an edit of one cell wrote the whole row as the graph holds it, whose words say no
    # backticks and no links, and a cell under a header that is a link was written nowhere.
    with context("holding an outline whose rows write names in backticks and links, its cells edited one by one"):
        with before.all:
            self.project = _shelf_project_without_story_tests(SHELF_NAMING_FILES)
            self.rows = []
            for row, field, text in (("one-book", "said", "kept"), ("two-books", "named", "`shelf.md`"), ("two-books", "cart", "full")):
                self.project.call("example.edit_field", file=SHELF_SCENARIOS_FILE, read_path=f"sell-books/take-orders/place-order/kept/{row}", field=field, text=text)
                self.rows.append(_lines_after(self.project.text(SHELF_SCENARIOS_FILE), "| --- | --- | --- | --- |")[:2])

        with it("should keep every other cell of the row as it was written"):
            expect(self.rows[0][0]).to(equal("| one book | [its cart](#cart) | `.context/a.md` | kept |"))

        with it("should keep the backticks a cell is given"):
            expect(self.rows[1][1]).to(equal("| *two books* | empty | `shelf.md` | `gone` |"))

        with it("should write a cell whose column header is a link"):
            expect(self.rows[2][1]).to(equal("| *two books* | full | `shelf.md` | `gone` |"))

    with context("whose whiteboard holds no epic, only a person's note, with a story's actor changed"):
        with before.all:
            self.note = {"type": "note", "text": "Ask Ann", "x": 5, "y": 6, "w": 70, "h": 80}
            self.project = _project_with_board(json.dumps({"order": ["note"], "elements": {"note": self.note}}))
            self.project.call("story.change_actor", **self.project.named("Open Kanban Side Panel From Chat Bar"), actor="Person")
            self.board = json.loads(self.project.text(".context/story-map.whiteboard"))

        with it("should draw the whole map on the board"):
            read = WhiteboardStoryMap().parse(json.dumps(self.board))
            written = MarkdownStoryMap().parse(self.project.text(".context/story-map.md"))
            expect([story.name for story in read.descendants.stories()]).to(equal([story.name for story in written.descendants.stories()]))

        with it("should keep the person's note where it stood"):
            expect(self.board["elements"].get("note")).to(equal(self.note))

    with context("whose whiteboard is a file no board can be read from, with a story's actor changed"):
        with before.all:
            self.project, self.said = _project_with_board('{"elements": {'), ""
            try:
                self.project.call("story.change_actor", **self.project.named("Open Kanban Side Panel From Chat Bar"), actor="Person")
            except UnreadableBoard as unreadable:
                self.said = str(unreadable)

        with it("should say the board cannot be read"):
            expect(self.said).to(contain("Not a whiteboard file"))

        with it("should write nothing in the file"):
            expect(self.project.text(".context/story-map.whiteboard")).to(equal('{"elements": {'))
