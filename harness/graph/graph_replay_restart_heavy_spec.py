"""A cdd server restarted on a throwaway project whose Change Log keeps a story map change its drawing has not written,
and whose story map changed after the graph was saved: the first call to load the graph is a chat's call of another
practice, a UX screen's, and an edit of the story map arrives while it loads. The replay of the log runs against the
graph as loaded: the story practice's changed files are read once before it, whichever of the two calls replays it,
and none inside it, so a log of many changes never reads the working copy again for each one in the server's own process (card 0e0b37790f77,
issue #180, where a screen.remove_interaction waited minutes on that read and a graph.batch edit waited behind it)."""

import contextlib
import json
import sys
import threading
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
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest  # noqa: E402
from harness.graph.change_log import CHANGE_LOG_FILE_NAME  # noqa: E402
from harness.graph.graph_reads import GraphReads  # noqa: E402
from harness.graph.write_failures import EditWaitsInChangeLog  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402

_SESSION = "replay-restart"
_SESSION_FILE = f".sessions/{_SESSION}/session.json"
_STORY_MAP = ".context/story-map.md"
_DRAWING = ".context/story-map.drawio"
_MAP_TEXT = "# (E) Sell Books\n## (E) Fill Cart\n### (S) Shopper --> Add Book\n### (S) Shopper --> Remove Book\n"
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
_HELD = [{"last": 4}, _ADDED, {"practice": "stories", "fidelity": "story_map", "format": "markdown", "passed": 5}, {"practice": "stories", "fidelity": "story_map", "format": "drawio", "passed": 4}]
_ANSWERED_WITHIN_SECONDS = 120


def _drawn(text: str) -> str:
    formats = Stories().formats
    return formats.adapter_class("drawio")().render(formats.adapter_class("markdown")().parse(text))


def _chat_call(tool: str, arguments: dict, root: Path) -> ToolCall:
    return ToolCall(arguments, root, ToolRequest(tool=tool, answers_a_chat=True))


class _RestartedProject:
    """A throwaway project whose graph a first server read and saved; then its story map gained the change the log
    keeps, and the server was restarted, the session's graph let go of so the next call opens the graph saved. Each
    refresh the graph's reads carry out from then is recorded: whether it ran inside the replay, and in a worker."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        (self.root / _SESSION_FILE).parent.mkdir(parents=True)
        (self.root / _SESSION_FILE).write_text(json.dumps({"name": _SESSION}), encoding="utf-8")
        (self.root / _STORY_MAP).parent.mkdir(parents=True)
        (self.root / _STORY_MAP).write_text(_MAP_TEXT, encoding="utf-8")
        (self.root / _DRAWING).write_text(_drawn(_MAP_TEXT), encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(reference) for reference in _TOOLSETS])
        self.server.invoke("sessions.switch", {"name": _SESSION, "create": True})
        for chosen in ("markdown", "drawio"):
            self.server.invoke("fidelity-session-output.choose_format", {"session": _SESSION_FILE, "practice": "stories", "fidelity": "story_map", "format": chosen, "is_chosen": True})
        self.server.answer("story-map.show", _chat_call("story-map.show", {"file": _STORY_MAP}, self.root))
        session = ToolCall({}, self.root).session
        session.graph.reads.save_whole()
        (self.root / _STORY_MAP).write_text(_MAP_TEXT + "### (S) Shopper --> Pay For Books\n", encoding="utf-8")
        (self.root / ".sessions" / _SESSION / CHANGE_LOG_FILE_NAME).write_text("\n".join(json.dumps(line) for line in _HELD) + "\n", encoding="utf-8")
        session.session_graph.forget()
        self.refreshes: list[tuple[bool, bool]] = []
        self._refresh = GraphReads._refresh
        GraphReads._refresh = self._recorded_refresh()

    def _recorded_refresh(self):
        refresh, refreshes = self._refresh, self.refreshes

        def recorded(reads: GraphReads, paths, task, *rest, **named):
            refreshes.append((reads._graph.replaying_log, task.apart))
            return refresh(reads, paths, task, *rest, **named)
        return recorded

    def leave(self) -> None:
        GraphReads._refresh = self._refresh

    def loaded_and_edited_at_once(self) -> list[bool]:
        """Load the graph for a chat's call of a UX screen and, once it has begun, rename a story for another chat;
        whether each is answered in time."""
        loading = threading.Event()

        def screen_loaded() -> None:
            call = ToolCall({}, self.root, ToolRequest(tool="screen.remove_interaction", answers_a_chat=True), reporter=lambda _said: loading.set())
            with CALLS_BEING_ANSWERED.answering(call):
                ToolCall({}, self.root).session.session_graph.current_of("ux", [], call)

        def story_renamed() -> None:
            # Made beside the load's build, the rename may find the story map changed since the graph kept it, as the
            # build has not answered yet: it then waits in the change log, told, which is answer enough here.
            with contextlib.suppress(EditWaitsInChangeLog):
                self.server.answer("story.rename", _chat_call("story.rename", {"file": _STORY_MAP, "read_path": "sell-books/fill-cart/add-book", "name": "Add Paperback"}, self.root))

        calls = [threading.Thread(target=screen_loaded, daemon=True), threading.Thread(target=story_renamed, daemon=True)]
        calls[0].start()
        loading.wait(_ANSWERED_WITHIN_SECONDS)
        calls[1].start()
        for call in calls:
            call.join(_ANSWERED_WITHIN_SECONDS)
        return [not call.is_alive() for call in calls]


with description("a cdd server restarted with a story map change its drawing has not written, loaded for a chat's UX call while a story is renamed") as self:
    with before.all:
        self.project = _RestartedProject()
        self.answered = self.project.loaded_and_edited_at_once()

    with after.all:
        self.project.leave()

    with it("should answer both calls"):
        expect(self.answered).to(equal([True, True]))

    with it("should read no file while the replay runs"):
        expect([refresh for refresh in self.project.refreshes if refresh[0]]).to(be_empty)

    with it("should read the story map changed since the save before the replay"):
        expect([inside for inside, _apart in self.project.refreshes[:1]]).to(equal([False]))

    with it("should write the replayed change in the drawing"):
        expect((self.project.root / _DRAWING).read_text(encoding="utf-8")).to(contain("Pay For Books"))

    with it("should keep the rename in the change log"):
        expect(ToolCall({}, self.project.root).session.graph.changes.last_position).to(equal(6))
