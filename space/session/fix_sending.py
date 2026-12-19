"""Where a repository's apps send their messages: the chat chosen for them, and whether each goes straight to it as a
message or into its prompt for a person to edit and send. Both are kept in the board's file, so the guidance panel, the
CDD Kanban and every pane read and turn the same choice."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from harness.agent_tools import agent_toolset
from harness.agent_tools.agent_tools import agent_tool, noSessionLog, tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.chat.chat import Chat, ChatMessage, Chats
from harness.installation.data_class import data_field, language_adapter
from harness.installation.json_file import JsonFile
from harness.mcp.mcp_annotations import idempotent, mcp

# The file in a repository's `.sessions` folder that keeps what its sessions share on the board.
BOARD_FILE = "_board.json"
_SENDS_DIRECTLY = "sends_fixes_directly"
_CHAT_CHOSEN = "chat_for_messages"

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
    def show_file(self, path: str, opened_from: str) -> ChatMessage:
        """Show the file at path, from the project, in the file viewer of the chat chosen for messages, the chat whose
        link opened the page chosen first while none is (open_from). Refused while no chat is chosen or the one chosen
        is not checking in. Answers the message it waits in."""
        return self.open_from(opened_from).chosen_chat.mailbox.put("open_file", path)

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
