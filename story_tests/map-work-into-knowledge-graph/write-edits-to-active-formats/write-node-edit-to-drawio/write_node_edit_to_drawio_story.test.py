from __future__ import annotations

import json
from pathlib import Path

from expects import equal, expect

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.installation.data_class import data_of
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.stories import Stories  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402
from story_test import and_, given, scenario, story, then, when  # noqa: E402

# Epic: Map Work Into Knowledge Graph
# Sub-epic: Write Edits To Active Formats
# Map: ../../../../.context/story-map.md
# Scenarios: write_node_edit_to_drawio_story.test.md#story-write-node-edit-to-drawio

SESSION = "write-drawio"
SESSION_FILE = f".sessions/{SESSION}/session.json"
TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
)
STORY_MAP = ".context/story-map.md"
STORY_MAP_TEXT = """# (E) Sell Books
## (E) Fill Cart
### (S) Shopper --> Add Book
### (S) Shopper --> Remove Book
"""
STORY_MAP_DRAWING = ".context/story-map.drawio"


class DrawioProject:
    """A throwaway project holding one practice's file and the drawing its drawio format renders of it, whose node
    tools run on a cdd server's toolsets as an agent's chat calls them, with drawio chosen beside the file's own format
    for the fidelity that writes both."""

    def __init__(self, file: str, text: str, drawing: str, drawn: str, practice: str, fidelity: str) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / SESSION
        session.mkdir(parents=True)
        (session / "session.json").write_text(json.dumps({"name": SESSION}), encoding="utf-8")
        self.drawing, self.drawn = drawing, drawn
        for path, written in ((file, text), (drawing, drawn)):
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(written, encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(reference) for reference in TOOLSETS])
        self.server.invoke("sessions.switch", {"name": SESSION, "create": True})
        for chosen in (Path(file).suffix.lstrip(".").replace("md", "markdown"), "drawio"):
            self.server.invoke("fidelity-session-output.choose_format", {"session": SESSION_FILE, "practice": practice, "fidelity": fidelity, "format": chosen, "is_chosen": True})

    def call_from_chat(self, tool: str, **arguments: str) -> dict:
        """tool called as an agent in a chat calls it, as the cdd server answers a chat's call."""
        answered = self.server.answer(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool, answers_a_chat=True)))
        return json.loads(json.dumps(answered, default=data_of))

    @property
    def written(self) -> str:
        return (self.root / self.drawing).read_text(encoding="utf-8")

    @property
    def drawio_passed(self) -> int:
        return ToolCall({}, self.root).session.graph.changes.position_of("drawio")

    @property
    def last_change(self) -> int:
        return ToolCall({}, self.root).session.graph.changes.last_position


def drawn_by(practice: type, text: str) -> str:
    """text, written in the practice's markdown, as the practice's drawio format renders it."""
    formats = practice().formats
    return formats.adapter_class("drawio")().render(formats.adapter_class("markdown")().parse(text))


# Story: Write Node Edit To Drawio
# Actor: Agent
with story("Write Node Edit To Drawio"):
    with scenario("Each practice writes its node's edit on the node's own lines in its drawio file | Stories | story Add Book | .context/story-map.drawio"):
        with given("the drawio format is active for the Stories practice"):
            self.project = DrawioProject(STORY_MAP, STORY_MAP_TEXT, STORY_MAP_DRAWING, drawn_by(Stories, STORY_MAP_TEXT), "stories", "story_map")
        with and_(".context/story-map.drawio holds the story Add Book on its own lines"):
            pass
        with when("the Agent renames the story Add Book through its node tool"):
            # Agent -> story.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("drawio", change)
            #   -> DrawnCells.renamed(old_id, new_id, label) -> ChangeLog.passed("drawio")
            self.project.call_from_chat("story.rename", file=STORY_MAP, read_path="sell-books/fill-cart/add-book", name="Add Title")
        with then(".context/story-map.drawio holds the new name on the story's own lines"):
            expect('value="Add Title"' in self.project.written).to(equal(True))
        with and_("every other line of .context/story-map.drawio is as it was"):
            moved = self.project.drawn.replace('"sell-books/fill-cart/add-book', '"sell-books/fill-cart/add-title').replace('value="Add Book"', 'value="Add Title"')
            expect(self.project.written).to(equal(moved))
        with and_("the drawio format has passed the rename in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))
