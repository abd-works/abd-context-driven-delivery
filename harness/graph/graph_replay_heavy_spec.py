"""A graph replaying its change log as it loads, inside the chat's call that loaded it, on a throwaway project whose
story map draws in drawio: a drawing changed by hand after the load read it is not read again in that call, since on a
large project reading a story map's drawing again reads every story for minutes and the call never answers
meanwhile (the epic.new_story that hung on 2026-12-09). The change is drawn onto the drawing with what the person
changed put back onto it (*DrawingMerge*, card 8821c7a75dd6), so nothing waits for graph.synch."""

import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import be_empty, contain, equal, expect
from mamba import after, before, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(_REPO).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.stories import Stories  # noqa: E402
from harness.agent_tools.agent_tools import ToolsetReference  # noqa: E402
from harness.agent_tools.tool_call import ToolCall, ToolRequest  # noqa: E402
from harness.graph.change_log import CHANGE_LOG_FILE_NAME, FidelityFormat  # noqa: E402
from harness.graph.graph_reads import GraphReads  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402

_SESSION = "replay-drawio"
_SESSION_FILE = f".sessions/{_SESSION}/session.json"
_STORY_MAP = ".context/story-map.md"
_DRAWING = ".context/story-map.drawio"
_MAP_TEXT = "# (E) Sell Books\n## (E) Fill Cart\n### (S) Shopper --> Add Book\n### (S) Shopper --> Remove Book\n"
_DRAWIO = FidelityFormat("stories", "story_map", "drawio")
_TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
    "cdd_guidance.practices.stories.model.story_map:Epic",
)
# Change 5, a story a chat added, which the markdown wrote and the drawing has not, as a server that stopped between
# the two leaves it.
_ADDED = {"position": 5, "node_type": "cdd_guidance.practices.stories.model.story_map.Epic", "node_path": "sell-books/fill-cart", "file": _STORY_MAP, "operation": "new_story", "arguments": {"name": "Pay For Books", "actor": "Shopper"}, "source": "chat", "node_name": "Fill Cart", "practice": "stories"}
_HAND_CELL = '<mxCell id="by-hand" value="drawn by hand" vertex="1" parent="1"><mxGeometry x="900" y="900" width="80" height="40" as="geometry"/></mxCell></root>'


def _drawn(text: str) -> str:
    formats = Stories().formats
    return formats.adapter_class("drawio")().render(formats.adapter_class("markdown")().parse(text))


class _StoppedProject:
    """A throwaway project whose server stopped with change 5 written in the story map and not in its drawing, whose
    drawing, as that server drew it, a hand changes after the next server's load and before that load replays the log."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        (self.root / _SESSION_FILE).parent.mkdir(parents=True)
        (self.root / _SESSION_FILE).write_text(json.dumps({"name": _SESSION}), encoding="utf-8")
        (self.root / _STORY_MAP).parent.mkdir(parents=True)
        (self.root / _STORY_MAP).write_text(_MAP_TEXT + "### (S) Shopper --> Pay For Books\n", encoding="utf-8")
        (self.root / _DRAWING).write_text(_drawn(_MAP_TEXT), encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(reference) for reference in _TOOLSETS])
        self.server.invoke("sessions.switch", {"name": _SESSION, "create": True})
        for chosen in ("markdown", "drawio"):
            self.server.invoke("fidelity-session-output.choose_format", {"session": _SESSION_FILE, "practice": "stories", "fidelity": "story_map", "format": chosen, "is_chosen": True})
        held = [{"last": 4}, _ADDED, {"practice": "stories", "fidelity": "story_map", "format": "markdown", "passed": 5}, {"practice": "stories", "fidelity": "story_map", "format": "drawio", "passed": 4}]
        (self.root / ".sessions" / _SESSION / CHANGE_LOG_FILE_NAME).write_text("\n".join(json.dumps(line) for line in held) + "\n", encoding="utf-8")
        self.refreshed: list[list[str]] = []
        self._replayed_once, self._refresh = GraphReads._replayed_once, GraphReads.refresh
        GraphReads._replayed_once = self._hand_edit_then_replay()
        GraphReads.refresh = self._counted_refresh()

    def _hand_edit_then_replay(self):
        """The replay as the graph loads, after a hand changes the drawing: first the graph holds the drawing's render
        stamp as the server that drew it left it, since a drawing the graph never wrote holds no hand edit it could tell
        (*RenderStamps* ``changed_by_hand``), and a graph opened by names reads no drawing as it loads."""
        replayed_once, drawing = self._replayed_once, self.root / _DRAWING

        def hand_edited(reads: GraphReads) -> None:
            if not reads._replayed and reads.holds_whole_read:
                reads._graph.render_stamps.stamp(drawing, drawing.read_text(encoding="utf-8"))
                drawing.write_text(drawing.read_text(encoding="utf-8").replace("</root>", _HAND_CELL), encoding="utf-8")
            replayed_once(reads)
        return hand_edited

    def _counted_refresh(self):
        refresh, refreshed = self._refresh, self.refreshed

        def counted(reads: GraphReads, paths: list[str], checks: bool = True):
            refreshed.append(list(paths))
            return refresh(reads, paths, checks)
        return counted

    def leave(self) -> None:
        GraphReads._replayed_once, GraphReads.refresh = self._replayed_once, self._refresh

    def shown_for_a_chat(self) -> object:
        """The story map shown for a chat's call, the first call that loads the graph."""
        return self.server.answer("story-map.show", ToolCall({"file": _STORY_MAP}, self.root, ToolRequest(tool="story-map.show", answers_a_chat=True)))

    @property
    def drawio_behind(self) -> int:
        return ToolCall({}, self.root).session.graph.changes.behind(_DRAWIO)


with description("a graph replaying its change log as a chat's call loads it, onto a drawing changed by hand") as self:
    with before.each:
        self.project = _StoppedProject()
        self.project.shown_for_a_chat()

    with after.each:
        # A before.each that failed made no project: the example then fails with that failure, not with this hook's.
        if hasattr(self, "project"):
            self.project.leave()

    with it("should read no file again inside the call"):
        expect(self.project.refreshed).to(be_empty)

    with it("should keep the hand edit in the drawing"):
        expect((self.project.root / _DRAWING).read_text(encoding="utf-8")).to(contain("drawn by hand"))

    with it("should draw the change onto the drawing, the hand edit kept"):
        expect(self.project.drawio_behind).to(equal(0))
