"""Tell Chat About Failed Write Or Hand Edit, at the cdd server: an edit on a file changed by hand reads the file again,
keeps the hand edit and saves, whether a chat's agent sends it or the Story editor does through the board server; a hand
edit that removed the node the edit names is told to the chat and the edit waits in the change log. Each edit is answered
as the cdd server answers a call (``McpHost.answer_for_chat``) for a chat, on a throwaway project whose story map's
markdown is chosen, and checked by the story map's text and the change log file's lines. The chat is faked where the
session reaches it (``Chat.load``), so what it is sent is read back."""

import json
import sys
from pathlib import Path
from unittest.mock import patch

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(_REPO).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.agent_tools.agent_tools import ToolsetReference  # noqa: E402
from harness.agent_tools.chat_pointer import ChatPointer  # noqa: E402
from harness.agent_tools.tool_call import ToolCall, ToolRequest  # noqa: E402
from harness.graph.change_log import FidelityFormat  # noqa: E402
from harness.graph.write_failures import EditWaitsInChangeLog  # noqa: E402
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER  # noqa: E402
from harness.mcp.mcp_server import McpHost, ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402

_SESSION = "hand"
_SESSION_FILE = f".sessions/{_SESSION}/session.json"
_STORY_MAP = ".context/story-map.md"
_MARKDOWN = FidelityFormat("stories", "story_map", "markdown")
_CHAT = "chat-hand-edit"
# Seed: the story map, one epic of one sub-epic holding Add Book.
_MAP_TEXT = "# (E) Sell Books\n\n## (E) Fill Cart\n\n### (S) Shopper --> Add Book\n\n### (S) Shopper --> Remove Book\n"
_ADD_BOOK = "sell-books/fill-cart/add-book"
_TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
)


class _ChatSentTo:
    """The chat the session tells, faked where the session reaches it: each message it is sent, kept."""

    def __init__(self) -> None:
        self.sent: list[dict] = []

    def send(self, kind: str, text: str) -> None:
        self.sent.append({"kind": kind, **json.loads(text)})


class _MapProject:
    """A throwaway project holding the story map, its markdown chosen, served by the cdd server's toolsets through an
    MCP host, with the map shown once, as the Story editor shows it before an edit."""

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
        self.chat = _ChatSentTo()
        self._chat_reached = patch("space.session.session_graph.Chat.load", return_value=self.chat)
        self._chat_reached.start()
        try:
            self.answered("sessions.switch", name=_SESSION, create=True)
            self.answered("fidelity-session-output.choose_format", session=_SESSION_FILE, practice="stories", fidelity="story_map", format="markdown", is_chosen=True)
            self.answered("story-map.show", from_a_view=True, file=_STORY_MAP)
        except BaseException:
            # A project that never opened is left before its failure is raised, so the faked chat does not stay faked for
            # the examples after it.
            self.leave()
            raise

    def leave(self) -> None:
        self._chat_reached.stop()

    def answered(self, tool: str, from_a_view: bool = False, **arguments: object) -> object:
        """What the cdd server answers tool called with arguments for the chat, by its agent or by a view, its writes
        after the answer made."""
        request = ToolRequest(ChatPointer(_CHAT), tool, self._host, answers_a_chat=True, from_a_view=from_a_view)
        answer = self._host.answer_for_chat(ToolCall(arguments, self.root, request), None)
        WRITES_AFTER_ANSWER.of(self.log).write_waiting()
        return answer

    def _call(self) -> ToolCall:
        return ToolCall({}, self.root, ToolRequest(ChatPointer(_CHAT), "", self._host, answers_a_chat=True))

    def renamed(self, name: str, from_a_view: bool = False) -> object:
        return self.answered("story.rename", from_a_view, file=_STORY_MAP, read_path=_ADD_BOOK, name=name)

    def edited_by_hand(self, old: str, new: str) -> None:
        """The story map with old replaced by new, as another editor saves it."""
        text = (self.root / _STORY_MAP).read_text(encoding="utf-8")
        (self.root / _STORY_MAP).write_text(text.replace(old, new), encoding="utf-8")

    @property
    def log(self):
        """The change log of the session the chat works in."""
        return self._call().session.graph.changes

    def state_of(self, format: str):
        """Where format stands for the story map against the change log of the session the chat works in."""
        return self.log.state_of(FidelityFormat("stories", "story_map", format), True)

    @property
    def story_map(self) -> str:
        return (self.root / _STORY_MAP).read_text(encoding="utf-8")


with description("Tell Chat About Failed Write Or Hand Edit") as self:
    with before.each:
        self.project = _MapProject()

    with after.each:
        # A before.each that failed made no project: the example then fails with that failure, not with this hook's.
        if hasattr(self, "project"):
            self.project.leave()

    with context("An edit on a file changed by hand reads the file again and keeps the hand edit"):
        with before.each:
            self.project.edited_by_hand("### (S) Shopper --> Remove Book\n", "### (S) Shopper --> Remove Book\n\nNote: check prices\n")

        with context("that the Person renames from the Story editor"):
            with before.each:
                self.project.renamed("Add One Book", from_a_view=True)

            with it("holds Add One Book in the story map"):
                expect(self.project.story_map).to(contain("### (S) Shopper --> Add One Book\n"))

            with it("still holds Note: check prices in the story map"):
                expect(self.project.story_map).to(contain("Note: check prices\n"))

            with it("has the markdown format pass the rename in the change log"):
                expect(self.project.log.behind(_MARKDOWN)).to(equal(0))

            with it("sends the chat nothing"):
                expect(self.project.chat.sent).to(equal([]))

        with context("that a chat's agent renames"):
            with before.each:
                self.project.renamed("Add One Book")

            with it("holds Add One Book in the story map"):
                expect(self.project.story_map).to(contain("### (S) Shopper --> Add One Book\n"))

            with it("still holds Note: check prices in the story map"):
                expect(self.project.story_map).to(contain("Note: check prices\n"))

            with it("sends the chat nothing"):
                expect(self.project.chat.sent).to(equal([]))

    with context("A hand edit that removed the node is told to the chat and the edit waits"):
        with before.each:
            self.project.edited_by_hand("Add Book", "Add A Book")

        with context("that the Person renames from the Story editor"):
            with before.each:
                self.project.renamed("Add One Book", from_a_view=True)

            with it("sends the chat a hand edit of the story map holding Add A Book as the difference"):
                expect([(each["kind"], "+### (S) Shopper --> Add A Book" in each["context"]) for each in self.project.chat.sent]).to(equal([("failure", True)]))

            with it("still holds Add A Book in the story map"):
                expect(self.project.story_map).to(contain("### (S) Shopper --> Add A Book\n"))

            with it("keeps the markdown format before the rename in the change log"):
                expect(self.project.log.behind(_MARKDOWN)).to(equal(1))

            with it("keeps the drawio format before the rename too, with no failed write"):
                expect((self.project.state_of("drawio").behind, self.project.state_of("drawio").failure)).to(equal((1, "")))

        with context("that a chat's agent renames"):
            with it("refuses the rename for the chat, saying it waits in the change log"):
                expect(lambda: self.project.renamed("Add One Book")).to(raise_error(EditWaitsInChangeLog))
