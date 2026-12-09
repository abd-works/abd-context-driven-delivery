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
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402
from story_test import and_, given, scenario, story, then, when  # noqa: E402

# Epic: Map Work Into Knowledge Graph
# Sub-epic: Write Edits To Active Formats
# Map: ../../../../.context/story-map.md
# Scenarios: write_node_edit_to_json_story.test.md#story-write-node-edit-to-json

SESSION = "write-json"
TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.ux.model.nodes:Screen",
)
UX_MAP = "ux/ux.json"
# The ordering UX map, whose first screen, Catalog, the example renames Story Map, writing its `"name"` line.
UX_MAP_TEXT = (Path(__file__).resolve().parents[4] / "cdd_guidance/practices/ux/model/_examples/trip/ordering-ux-map.json").read_text(encoding="utf-8")


class JsonProject:
    """A throwaway project holding the UX map in JSON, whose node tools run on a cdd server's toolsets as an agent's
    chat calls them. JSON is the map's own format, which every edit of a screen read from it writes first, so it is
    active without being chosen: the information architecture offers no choice of it."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / SESSION
        session.mkdir(parents=True)
        (session / "session.json").write_text(json.dumps({"name": SESSION}), encoding="utf-8")
        (self.root / UX_MAP).parent.mkdir(parents=True)
        (self.root / UX_MAP).write_text(UX_MAP_TEXT, encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(reference) for reference in TOOLSETS])
        self.server.invoke("sessions.switch", {"name": SESSION, "create": True})

    def call_from_chat(self, tool: str, **arguments: str) -> dict:
        """tool called as an agent in a chat calls it, as the cdd server answers a chat's call."""
        answered = self.server.answer(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool, answers_a_chat=True)))
        return json.loads(json.dumps(answered, default=data_of))

    @property
    def written(self) -> str:
        return (self.root / UX_MAP).read_text(encoding="utf-8")

    @property
    def json_passed(self) -> int:
        return ToolCall({}, self.root).session.graph.changes.position_of("json")

    @property
    def last_change(self) -> int:
        return ToolCall({}, self.root).session.graph.changes.last_position

    def lines_changed(self) -> list[tuple[str, str]]:
        """Each line of the map that differs from what it was written with, as it was and as it is."""
        return [(before, after) for before, after in zip(UX_MAP_TEXT.splitlines(), self.written.splitlines()) if before != after]


# Story: Write Node Edit To Json
# Actor: Agent
with story("Write Node Edit To Json"):
    with scenario("Each practice writes its node's edit on the node's own lines in its json file | UX | screen Story Map | ux/ux.json"):
        with given("the json format is active for the UX practice"):
            self.project = JsonProject()
        with and_("ux/ux.json holds the screen Catalog on its own lines"):
            pass
        with when("the Agent renames the screen Catalog Story Map through its node tool"):
            # Agent -> screen.rename -> PersistentNode.persist(change) -> JsonScreen.renamed_on_own_lines
            #   -> NodeLines.renamed -> NodeNames.call -> ChangeLog.passed("json")
            self.project.call_from_chat("screen.rename", file=UX_MAP, read_path="ordering/catalog", name="Story Map")
        with then("ux/ux.json holds the new name on the screen's own lines"):
            expect(self.project.lines_changed()).to(equal([('      "name": "Catalog",', '      "name": "Story Map",')]))
        with and_("every other line of ux/ux.json is as it was"):
            expect(len(self.project.written.splitlines())).to(equal(len(UX_MAP_TEXT.splitlines())))
        with and_("the json format has passed the rename in the Change Log"):
            expect(self.project.json_passed).to(equal(self.project.last_change))
