"""One request a chat sent the cdd server: the project a tool it calls works on. No Claude Code process is named and no
connection is held, so the project comes from the folder the chat bar names, the project held for the chat, or the
headers."""
import tempfile
from pathlib import Path

from expects import be_none, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.mcp.front_door import CHAT_SESSION_HEADER
from harness.mcp.mcp_address import PROJECT_HEADER, VIEW_HEADER
from harness.mcp.mcp_server import BUILTIN_PING_TOOL, ChatProjects, ChatRequest, ProjectIsClaudeSettings, ProjectNotNamed
from harness.process.claude_chat_process import claude_config_folder
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_SETTINGS = Path(tempfile.gettempdir()) / "claude-settings"
_CHAT = "chat-8cc00724"
_CONNECTION = {CHAT_SESSION_HEADER: "connection-1"}
_OTHER_CHAT = "chat-73d09a40"


with description("a chat's request to the cdd server") as self:
    with context("that names its project"):
        with before.each:
            self.made = SPEC_FOLDERS.since()
            self.project = Path(SPEC_FOLDERS.made(prefix="chat-request-"))
            self.request = ChatRequest({PROJECT_HEADER: str(self.project)}, None, _SETTINGS, ChatProjects())

        with after.each:
            made = getattr(self, "made", None)
            if made is not None:
                made.remove()

        with it("should work on that project"):
            expect(self.request.project_for("session.show")).to(equal(self.project))

        with it("should come from no chat it can name"):
            expect(self.request.chat).to(be_none)

        with it("should make calls a chat's agent sent, not a view's"):
            expect(self.request.tool_request("story.rename", None).from_a_view).to(equal(False))

    with context("that a view sends, such as the Story editor through the board server"):
        with before.each:
            self.made = SPEC_FOLDERS.since()
            self.request = ChatRequest({PROJECT_HEADER: str(Path(SPEC_FOLDERS.made(prefix="chat-request-"))), VIEW_HEADER: "true"}, None, _SETTINGS, ChatProjects())

        with after.each:
            made = getattr(self, "made", None)
            if made is not None:
                made.remove()

        with it("should make calls a view sent, so an edit it makes is a person's on the view"):
            expect(self.request.tool_request("story.rename", None).from_a_view).to(equal(True))

    with context("that names no project"):
        with before.each:
            self.request = ChatRequest({}, None, _SETTINGS, ChatProjects())

        with it("should refuse a tool that needs one, naming the tool"):
            expect(lambda: self.request.project_for("session.show")).to(raise_error(ProjectNotNamed))

        with it("should let the ping through"):
            expect(self.request.project_for(BUILTIN_PING_TOOL)).to(be_none)

    # Card 894aaa51aa95: a desktop chat waiting in one of the app's spare folders polled the server hundreds of times an
    # hour, and the log said nothing of which chat it was.
    with context("whose chat bar names a desktop spare folder as the folder its chat works in"):
        with before.each:
            self.spare = str(claude_config_folder() / "spares" / "spare-AbCdEf")
            self.check_in = lambda: ChatRequest({}, None, _SETTINGS, ChatProjects()).project_for(
                "chat.check_in", {"chat_folder": self.spare, "conversation_id": _CHAT})

        with it("should refuse the call, naming the chat that called"):
            expect(self.check_in).to(raise_error(ProjectNotNamed, contain(f"the chat {_CHAT}")))

        with it("should name the spare folder its chat bar sent as no project"):
            expect(self.check_in).to(raise_error(ProjectNotNamed, contain(f"sent {self.spare}, a spare folder the desktop app keeps a chat in")))

    with context("that names Claude Code's own settings folder as its project"):
        with it("should refuse it"):
            request = ChatRequest({PROJECT_HEADER: str(_SETTINGS)}, None, _SETTINGS.resolve(), ChatProjects())
            expect(lambda: request.project_for("session.show")).to(raise_error(ProjectIsClaudeSettings))

    with context("that names the folder its chat works in, as the chat bar does when its session opens"):
        with before.each:
            self.made = SPEC_FOLDERS.since()
            self.worktree = Path(SPEC_FOLDERS.made(prefix="chat-worktree-"))
            self.held = ChatProjects()
            self.opening = {"chat_folder": str(self.worktree), "conversation_id": _CHAT}

        with after.each:
            made = getattr(self, "made", None)
            if made is not None:
                made.remove()

        with it("should work on that folder though nothing else names the chat's project"):
            request = ChatRequest({}, None, _SETTINGS, self.held)
            expect(request.project_for("chat.check_in", self.opening)).to(equal(self.worktree))

        with context("with a later call from that chat naming no folder"):
            with before.each:
                ChatRequest({}, None, _SETTINGS, self.held).project_for("chat.check_in", self.opening)

            with it("should work on the folder held for the chat"):
                request = ChatRequest({}, None, _SETTINGS, self.held)
                expect(request.project_for("ticket.overlay_choices", {"conversation_id": _CHAT})).to(equal(self.worktree))

            with it("should keep the held folder over a project header naming the main checkout"):
                checkout = Path(SPEC_FOLDERS.made(prefix="chat-checkout-"))
                request = ChatRequest({PROJECT_HEADER: str(checkout)}, None, _SETTINGS, self.held)
                expect(request.project_for("ticket.overlay_choices", {"conversation_id": _CHAT})).to(equal(self.worktree))

            with it("should hold nothing for another chat"):
                request = ChatRequest({}, None, _SETTINGS, self.held)
                expect(lambda: request.project_for("ticket.overlay_choices", {"conversation_id": _OTHER_CHAT})).to(raise_error(ProjectNotNamed))

        with context("with the chat's agent calling over the same connection, naming no chat"):
            with before.each:
                ChatRequest(_CONNECTION, None, _SETTINGS, self.held).project_for("chat.check_in", self.opening)

            with it("should work on the folder held for that connection"):
                request = ChatRequest(_CONNECTION, None, _SETTINGS, self.held)
                expect(request.project_for("generate.generate", {})).to(equal(self.worktree))

            with it("should hold nothing for another connection"):
                request = ChatRequest({CHAT_SESSION_HEADER: "connection-2"}, None, _SETTINGS, self.held)
                expect(lambda: request.project_for("generate.generate", {})).to(raise_error(ProjectNotNamed))

        with context("with the chat moved to another folder"):
            with it("should hold the folder its newest opening names"):
                ChatRequest({}, None, _SETTINGS, self.held).project_for("chat.check_in", self.opening)
                moved = Path(SPEC_FOLDERS.made(prefix="chat-moved-"))
                ChatRequest({}, None, _SETTINGS, self.held).project_for("chat.check_in", {"chat_folder": str(moved), "conversation_id": _CHAT})
                request = ChatRequest({}, None, _SETTINGS, self.held)
                expect(request.project_for("session.show", {"conversation_id": _CHAT})).to(equal(moved))


class _FrontDoorHolding:
    """A lane's front door as it holds values for chats: in memory here, outliving each server that asks it."""

    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        # Each key it was asked for, as often as it was asked.
        self.asked: list[str] = []

    def hold(self, key: str, value: str) -> None:
        self.values[key] = value

    def held(self, key: str) -> str | None:
        self.asked.append(key)
        return self.values.get(key)


# A restart swaps the server behind the lane's front door; the new server starts with nothing held, and reads what the
# old one held back from the front door, so the chat's project is never guessed again (card 4ab1f362931c).
with description("a chat's project held with the lane's front door") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.worktree = Path(SPEC_FOLDERS.made(prefix="chat-worktree-"))
        self.front_door = _FrontDoorHolding()
        ChatRequest(_CONNECTION, None, _SETTINGS, ChatProjects(self.front_door)).project_for(
            "chat.check_in", {"chat_folder": str(self.worktree), "conversation_id": _CHAT}
        )

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("read by the server that replaced the one the chat opened its session with"):
        with it("should work on the folder held for the chat"):
            request = ChatRequest({}, None, _SETTINGS, ChatProjects(self.front_door))
            expect(request.project_for("ticket.overlay_choices", {"conversation_id": _CHAT})).to(equal(self.worktree))

        with it("should work on the folder held for the chat's session"):
            request = ChatRequest(_CONNECTION, None, _SETTINGS, ChatProjects(self.front_door))
            expect(request.project_for("generate.generate", {})).to(equal(self.worktree))

    # Card 94ec19ac1b39: the server asked the front door, over HTTP and on the loop every chat's answer waits for, for the
    # project of each chat that never named one, on every call that chat made: with twenty pages asking twice a second
    # beside six refreshes, a ping waited 2.4 s.
    with context("asked by a chat it holds no folder for, which works where its request names"):
        with before.each:
            self.held = ChatProjects(self.front_door)
            self.unheld = Path(SPEC_FOLDERS.made(prefix="chat-unheld-"))
            for _call in range(3):
                ChatRequest({PROJECT_HEADER: str(self.unheld)}, None, _SETTINGS, self.held).project_for("graph.practice_names", {"conversation_id": "other-chat"})

        with it("should ask the front door for that chat once, however many calls it makes"):
            expect(self.front_door.asked.count("chat:other-chat")).to(equal(1))

        with it("should work on the folder held for it once it names one"):
            moved = Path(SPEC_FOLDERS.made(prefix="chat-named-"))
            ChatRequest({}, None, _SETTINGS, self.held).project_for("chat.check_in", {"chat_folder": str(moved), "conversation_id": "other-chat"})
            expect(ChatRequest({}, None, _SETTINGS, self.held).project_for("session.show", {"conversation_id": "other-chat"})).to(equal(moved))
