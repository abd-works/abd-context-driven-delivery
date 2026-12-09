"""A node edit made on a file changed by hand saves: the file is read into the graph again, taking the hand edit, and
the edit is made on top of it, whether a chat's agent sends it or the Story editor does through the board server; only a
hand edit that conflicts with the edit, the node renamed or removed by hand, is told to the chat and waits in the change
log. Each edit is answered as the cdd server answers a call (``McpHost.answer_for_chat``), on a throwaway project whose
story map's markdown and drawio are chosen, and checked by the story map's text and the change log file's lines."""

import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import contain, equal, expect, raise_error
from mamba import before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(_REPO).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.agent_tools.agent_tools import ToolsetReference  # noqa: E402
from harness.agent_tools.tool_call import ToolCall, ToolRequest  # noqa: E402
from harness.graph.write_failures import EditWaitsInChangeLog  # noqa: E402
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER  # noqa: E402
from harness.mcp.mcp_server import McpHost, ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402

_SESSION = "hand"
_SESSION_FILE = f".sessions/{_SESSION}/session.json"
_CHANGE_LOG = f".sessions/{_SESSION}/change-log.jsonl"
_STORY_MAP = ".context/story-map.md"
_MAP_TEXT = "# (E) Sell Books\n\n## (E) Fill Cart\n\n### (S) Shopper --> Add Book\n\n### (S) Shopper --> Remove Book\n\n## (E) Pay\n\n### (S) Shopper --> Pay Order\n"
_TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
)


class _MapProject:
    """A throwaway project holding a small story map, its markdown and drawio chosen, served by the cdd server's
    toolsets through an MCP host, with the map shown once, as the Story editor shows it before an edit."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        (self.root / _SESSION_FILE).parent.mkdir(parents=True)
        (self.root / _SESSION_FILE).write_text(json.dumps({"name": _SESSION}), encoding="utf-8")
        (self.root / _STORY_MAP).parent.mkdir(parents=True)
        (self.root / _STORY_MAP).write_text(_MAP_TEXT, encoding="utf-8")
        self._server = ProjectToolsets(project=self.root)
        self._server.start([ToolsetReference.parsed(reference) for reference in _TOOLSETS])
        self._host = McpHost(self._server)
        self._server.invoke("sessions.switch", {"name": _SESSION, "create": True})
        for format in ("markdown", "drawio"):
            self._server.invoke("fidelity-session-output.choose_format", {"session": _SESSION_FILE, "practice": "stories", "fidelity": "story_map", "format": format, "is_chosen": True})
        self.answered("story-map.show", from_a_view=True, file=_STORY_MAP)

    def answered(self, tool: str, from_a_view: bool = False, **arguments: str) -> object:
        """What the cdd server answers tool called with arguments, by a chat's agent or by a view, its writes after the
        answer made."""
        request = ToolRequest(tool=tool, mcp_host=self._host, answers_a_chat=True, from_a_view=from_a_view)
        answer = self._host.answer_for_chat(ToolCall(arguments, self.root, request), None)
        WRITES_AFTER_ANSWER.of(ToolCall({}, self.root).session.graph.changes).write_waiting()
        return answer

    def renamed(self, path: str, name: str, from_a_view: bool = False) -> object:
        return self.answered("story.rename", from_a_view, file=_STORY_MAP, read_path=path, name=name)

    def edited_by_hand(self, old: str, new: str) -> None:
        """The story map with old replaced by new, as another editor saves it."""
        text = (self.root / _STORY_MAP).read_text(encoding="utf-8")
        (self.root / _STORY_MAP).write_text(text.replace(old, new), encoding="utf-8")

    @property
    def story_map(self) -> str:
        return (self.root / _STORY_MAP).read_text(encoding="utf-8")

    @property
    def logged(self) -> list[tuple[str, str]]:
        """The operation and source of each change the change log file holds."""
        lines = (json.loads(line) for line in (self.root / _CHANGE_LOG).read_text(encoding="utf-8").splitlines() if line.strip())
        return [(line["operation"], line["source"]) for line in lines if "operation" in line]


with description("a story rename made on a story map changed by hand since the graph read it") as self:
    with before.each:
        self.project = _MapProject()
        self.project.edited_by_hand("## (E) Pay\n", "## (E) Pay\n\n### (S) Shopper --> Pay By Card\n")

    with context("that a chat's agent sends"):
        with before.each:
            self.project.renamed("sell-books/fill-cart/add-book", "Add One Book")

        with it("saves the rename"):
            expect(self.project.story_map).to(contain("### (S) Shopper --> Add One Book\n"))

        with it("keeps the hand edit"):
            expect(self.project.story_map).to(contain("### (S) Shopper --> Pay By Card\n"))

        with it("keeps the rename in the change log as the chat's"):
            expect(self.project.logged).to(equal([("rename", "chat")]))

    with context("that the Story editor sends through the board server"):
        with before.each:
            self.project.renamed("sell-books/fill-cart/remove-book", "Remove One Book", from_a_view=True)

        with it("saves the rename"):
            expect(self.project.story_map).to(contain("### (S) Shopper --> Remove One Book\n"))

        with it("keeps the hand edit"):
            expect(self.project.story_map).to(contain("### (S) Shopper --> Pay By Card\n"))

        with it("keeps the rename in the change log as the view's"):
            expect(self.project.logged).to(equal([("rename", "ui")]))

    with context("whose hand edit renamed the story a chat's agent then renames"):
        with before.each:
            self.project.edited_by_hand("Pay Order", "Settle Order")

        with it("refuses the rename for the chat, saying it waits in the change log"):
            expect(lambda: self.project.renamed("sell-books/pay/pay-order", "Pay The Order")).to(raise_error(EditWaitsInChangeLog))

        with it("keeps the hand edit"):
            try:
                self.project.renamed("sell-books/pay/pay-order", "Pay The Order")
            except EditWaitsInChangeLog:
                pass
            expect(self.project.story_map).to(contain("### (S) Shopper --> Settle Order\n"))
