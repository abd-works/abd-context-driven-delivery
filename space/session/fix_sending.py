"""How a repository's apps hand a fix or a comment to a chat: straight to the chat as a message, or into the chat's
prompt for a person to edit and send. One setting for the repository, kept in the board's file, so the CDD Kanban's
"Send fixes directly" switch and the Files app's switch are the same switch."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from harness.installation.json_file import JsonFile

# The file in a repository's `.sessions` folder that keeps what its sessions share on the board.
BOARD_FILE = "_board.json"
_SENDS_DIRECTLY = "sends_fixes_directly"

# How a message reaches a chat: "command" is sent as it is; "fill" waits in the chat's prompt for the person to send.
SendingKind = Literal["command", "fill"]


class FixSending:
    """Whether a fix or a comment sent to a chat goes straight to it, or into its prompt to edit first; off, into the
    prompt, until a person turns it on. Read from the board's file each time, so a switch turned in one app holds in
    every other at once."""

    def __init__(self, board_file: Path) -> None:
        self._file = JsonFile(board_file)

    @property
    def sends_directly(self) -> bool:
        return bool(self._file.read().get(_SENDS_DIRECTLY, False))

    def set_sends_directly(self, sends: bool) -> None:
        """Keep the setting beside whatever else the board's file holds."""
        held = self._file.read()
        held[_SENDS_DIRECTLY] = sends
        self._file.write(held)

    @property
    def kind(self) -> SendingKind:
        """The kind of chat message a fix or a comment is sent as."""
        return "command" if self.sends_directly else "fill"
