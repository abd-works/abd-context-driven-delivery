"""Where a repository's apps send their messages: the chat chosen for them, and whether each goes straight to it as a
message or into its prompt for a person to edit and send. Both are kept in the board's file, so the guidance panel, the
CDD Kanban and every pane read and turn the same choice."""

from __future__ import annotations

import json
import threading
import time
import zlib
from pathlib import Path
from typing import Literal

from harness.agent_tools import agent_toolset
from harness.agent_tools.thread_waits import THREAD_WAITS
from harness.agent_tools.agent_tools import agent_tool, noSessionLog, tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.chat.chat import Chat, ChatMessage, Chats, FileToOpen
from harness.installation.data_class import data_field, language_adapter
from harness.installation.json_file import JsonFile
from harness.mcp.mcp_annotations import idempotent, long_call, mcp, waits_for_news

# The file in a repository's `.sessions` folder that keeps what its sessions share on the board.
BOARD_FILE = "_board.json"
_SENDS_DIRECTLY = "sends_fixes_directly"
_CHAT_CHOSEN = "chat_for_messages"
# How long a page's waiting read of where messages go waits for a change before answering it unchanged, and how often it
# looks again for a change another process makes, such as a chat checking in, starting or ending a turn, or going silent.
FIX_SENDING_WAIT_SECONDS = 25.0
FIX_SENDING_CHECK_SECONDS = 1.0
# Wakes every waiting read when this server changes where messages go, so a choice made in one window reaches the others
# at once rather than at the next look.
_FIX_SENDING_CHANGED = threading.Condition()

# How a message reaches a chat: "command" is sent as it is; "fill" waits in the chat's prompt for the person to send.
SendingKind = Literal["command", "fill"]


class ChatNotChosenRefused(LookupError):
    """A message sent while no chat is chosen for messages, or while the chat chosen has stopped checking in: nothing
    is sent, and the person is asked to pick one. Its kind ends in Refused, so a page's server answers it as a refusal
    the page shows where the call was made (HTTP 400, cdd-connection's TOOL_REFUSAL), never as a server failure."""

    def __init__(self, chat: str = "") -> None:
        super().__init__("Pick the chat to send to in the chat list first.")
        self.chat = chat


@language_adapter(language="typescript")
@agent_toolset
class FixSending:
    """Where every window's messages go: the chat chosen for them, the chat that opened the page until a person chooses
    another, and whether a fix, a comment or any other message is sent straight to it or put in its prompt to edit
    first, off until a person turns it on. Read from the board's file each time, so a choice made in one window holds in
    every other at once."""

    def __init__(self, board_file: Path, chats: Chats) -> None:
        self._file = JsonFile(board_file)
        self._chats = chats

    @classmethod
    @tool_subject
    def load(cls, project: Path | str, call: ToolCall | None = None) -> FixSending:
        """Where the messages of project's repository go, as its board's file keeps it."""
        from space.session.sessions import Sessions

        return Sessions.of_project(Path(project)).fix_sending

    @property
    @data_field
    def chat(self) -> Chat | None:
        """The chat chosen for messages while it checks in; none while no chat is chosen or the one chosen has stopped
        checking in, which is chosen again as soon as it checks in, since the choice is kept."""
        chosen = self._chosen
        return next((chat for chat in self.chats if chat.id == chosen), None) if chosen else None

    @property
    @data_field
    def chats(self) -> list[Chat]:
        """The chats a person can choose, those checking in now, each saying whether it runs a turn."""
        return self._chats.list()

    @property
    @data_field
    def sends_directly(self) -> bool:
        """Whether a message goes straight to the chat rather than into its prompt for a person to edit and send."""
        return bool(self._file.read().get(_SENDS_DIRECTLY, False))

    @property
    @data_field
    def version(self) -> int:
        """What where messages go reads as now, as one number that changes whenever it does: the chat chosen, Send
        directly, and each chat a person can choose, with its title, its folder and whether it runs a turn."""
        held = self._file.read()
        chats = [(chat.id, chat.name, chat.is_busy, chat.folder) for chat in self.chats]
        return zlib.crc32(repr((held.get(_CHAT_CHOSEN, ""), bool(held.get(_SENDS_DIRECTLY, False)), chats)).encode("utf-8"))

    @property
    def kind(self) -> SendingKind:
        """The kind of chat message a fix or a comment is sent as."""
        return "command" if self.sends_directly else "fill"

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def show(self) -> FixSending:
        """Answer the chat chosen for messages, the chats a person can choose, and whether messages go straight to the chat."""
        return self

    @idempotent
    @waits_for_news
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def show_after(self, version: int, wait_seconds: float = FIX_SENDING_WAIT_SECONDS) -> FixSending:
        """Answer where messages go once it reads other than at version, as the page last read it: at once when it already does, else as soon as a chat is chosen or Send directly is turned in this server, else when a look each FIX_SENDING_CHECK_SECONDS finds a chat checked in, started or ended a turn, or went silent, else after wait_seconds with it unchanged. A page holds one such call open in place of reading where messages go on a timer. The thread holds no interpreter while it waits."""
        deadline = time.monotonic() + wait_seconds
        while self.version == version and time.monotonic() < deadline:
            with THREAD_WAITS.waiting(), _FIX_SENDING_CHANGED:
                _FIX_SENDING_CHANGED.wait(min(FIX_SENDING_CHECK_SECONDS, max(0.0, deadline - time.monotonic())))
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def choose_chat(self, chat: str) -> FixSending:
        """Choose chat, a chat's id, for every window's messages, kept for the repository in the board's file."""
        self._keep(_CHAT_CHOSEN, chat)
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def open_from(self, chat: str) -> FixSending:
        """A page was opened from chat, a chat's id: it is chosen for messages while no chat is chosen yet, so a choice a
        person made, of a chat connected or not, holds."""
        if chat and not self._chosen:
            self._keep(_CHAT_CHOSEN, chat)
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def send_directly(self, is_on: bool) -> FixSending:
        """Turn on or off whether messages go straight to the chat, or into its prompt for a person to edit and send."""
        self._keep(_SENDS_DIRECTLY, is_on)
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def send(self, text: str) -> ChatMessage:
        """Send text to the chat chosen for messages: straight to it while Send directly is on, else into its prompt
        for the person to edit and send. Refused, sending nothing, while no chat is chosen or the one chosen has stopped
        checking in. Answers the message it waits in."""
        return self.chosen_chat.mailbox.put(self.kind, text)

    @mcp
    @agent_tool
    @noSessionLog
    def tell_failure(self, failure: str, context: str, opened_from: str) -> ChatMessage:
        """Show failure, which a page met while doing what context says, on the chat bar of the chat chosen for
        messages, which offers to fix it as it does its own. opened_from is the chat whose ?chat= link opened the page,
        none for a page opened otherwise: it is chosen while no chat is (open_from), so the chat that opened the page
        hears of it until a person chooses another. Refused while no chat is chosen or the one chosen is not checking in.
        Answers the message it waits in."""
        message = json.dumps({"failure": failure, "context": context})
        return self.open_from(opened_from).chosen_chat.mailbox.put("failure", message)

    @mcp
    @agent_tool
    @noSessionLog
    def show_file(self, path: str, opened_from: str, call: ToolCall) -> ChatMessage:
        """Show the file at path, from the project, in the file viewer of the chat chosen for messages, the chat whose
        link opened the page chosen first while none is (open_from), naming the checkout and the session the page's call
        works in: the chat chosen may work in another checkout of the repository, whose session would not hold the file.
        Refused while no chat is chosen or the one chosen is not checking in. Answers the message it waits in."""
        return self.open_from(opened_from).chosen_chat.mailbox.put("open_file", FileToOpen.in_session(path, call.session).text)

    @property
    def chosen_chat(self) -> Chat:
        """The chat chosen for messages, refused while none is chosen or the one chosen is not checking in."""
        chat = self.chat
        if chat is None:
            raise ChatNotChosenRefused(self._chosen)
        return chat

    @property
    def _chosen(self) -> str:
        return str(self._file.read().get(_CHAT_CHOSEN, ""))

    def _keep(self, field: str, value: object) -> None:
        """Keep one choice beside whatever else the board's file holds."""
        held = self._file.read()
        held[field] = value
        self._file.write(held)
        with _FIX_SENDING_CHANGED:
            _FIX_SENDING_CHANGED.notify_all()
