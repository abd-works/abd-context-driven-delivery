from __future__ import annotations

import json
import sys
from pathlib import Path

from expects import equal, expect

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.installation.data_class import data_of
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice  # noqa: E402
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import FILES, MAP_FILE, SCENARIO, SHOWN, ShopProject, graph_read_from  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402
from story_test import and_, given, scenario, story, then, when  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from node_edit_examples import UX_MAP, UX_MAP_TEXT  # noqa: E402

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
        return ToolCall({}, self.root).session.graph.changes.lowest_position_of("json")

    @property
    def last_change(self) -> int:
        return ToolCall({}, self.root).session.graph.changes.last_position

    def lines_changed(self) -> list[tuple[str, str]]:
        """Each line of the map that differs from what it was written with, as it was and as it is."""
        return [(before, after) for before, after in zip(UX_MAP_TEXT.splitlines(), self.written.splitlines()) if before != after]


class SlicedShop(ShopProject):
    """The shop project whose UX map is kept as the knowledge graph's slice, as a render and each node tool write it: its
    screen Book List holds the button Open, which carries out the pair of picking a book."""

    SCREEN = {"file": MAP_FILE, "read_path": "shop/book-list"}

    def __init__(self) -> None:
        super().__init__(ux_map=UxGraphSlice(graph_read_from(FILES)).text_of("ux.json"), beside={})
        # Written once by a node tool, so the file reads as each later write of the slice leaves it.
        self.call_from_chat("screen.edit_field", {**self.SCREEN, "field": "layout", "text": "two columns"})
        self.seeded = self.map_text

    def steps_shown(self) -> list[list[str]]:
        """The path each link from a screen to a step keeps, as the file holds it."""
        return [edge["facts"]["step_path"] for edge in json.loads(self.map_text)["practices"]["ux"]["edges"] if edge["kind"] == "showsSteps"]

    def lines_kept(self) -> bool:
        """Whether every line the file was seeded with is still there, in its order."""
        written = iter(self.map_text.splitlines())
        return all(line in written for line in self.seeded.splitlines())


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
            #   -> NodeLines.renamed -> NamedLines.renamed_on(the lines the graph's links to the screen are named on)
            #   -> NodeNames.call -> ChangeLog.passed("json")
            self.project.call_from_chat("screen.rename", file=UX_MAP, read_path="ordering/catalog", name="Story Map")
        with then("ux/ux.json holds the new name on the screen's own lines"):
            expect(self.project.lines_changed()[0]).to(equal(('      "name": "Catalog",', '      "name": "Story Map",')))
        with and_("every other line of ux/ux.json is as it was"):
            # but the transition and the interaction that refer to the screen, which now name it by its new path.
            referring = [('        "path": "catalog"', '        "path": "story-map"'), ('          "path": "catalog"', '          "path": "story-map"')]
            expect((self.project.lines_changed()[1:], len(self.project.written.splitlines()))).to(equal((referring, len(UX_MAP_TEXT.splitlines()))))
        with and_("the json format has passed the rename in the Change Log"):
            expect(self.project.json_passed).to(equal(self.project.last_change))
    with scenario("A step added to a screen of a map kept as the graph's slice is one link in its json file"):
        with given("a screen of a UX map kept as the knowledge graph's slice in `ux/ux.json`, whose button carries out a When→Then pair of its story"):
            self.shop = SlicedShop()
        with when("the **Agent** adds the pair's Then, by its path, to what the screen shows"):
            # Agent -> screen.link -> PersistentNode.linked -> ShownStepLinks.taken -> ShownSteps.set_to(links) -> UxGraphSlice.written
            self.refused = self.shop.call_from_chat("screen.link", {**SlicedShop.SCREEN, "relation": "showsSteps", "target": SHOWN})
            # Every When runs before the first Then is checked, so what this one left is kept.
            self.shown, self.kept = self.shop.steps_shown(), self.shop.lines_kept()
        with then("`ux/ux.json` holds one link from the screen to the Then, keeping the Then's path"):
            expect((self.refused, self.shown)).to(equal(("", [[f"{SCENARIO}/step-5"]])))
        with and_("every other line of `ux/ux.json` is as it was"):
            expect(self.kept).to(equal(True))
        with when("the **Agent** takes the Then out of what the screen shows"):
            self.refused_out = self.shop.call_from_chat("screen.unlink", {**SlicedShop.SCREEN, "relation": "showsSteps", "target": SHOWN})
        with then("`ux/ux.json` is as it was before the Then was added"):
            expect((self.refused_out, self.shop.map_text)).to(equal(("", self.shop.seeded)))
