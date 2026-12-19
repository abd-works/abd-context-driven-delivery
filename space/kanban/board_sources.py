"""What a board is read from, as a page waiting on the board compares it: each file's modification time and size, never
its text, so a look each second reads no file whole and builds no board."""

from __future__ import annotations

import os
import zlib
from pathlib import Path
from typing import TYPE_CHECKING

from space.session.session_log import LOG_FILE
from space.session.session_record import SESSION_FILE

if TYPE_CHECKING:
    from space.kanban.board import Board

# One file as a look finds it: its path from the sessions' folder, its modification time and its size.
Stamp = tuple[str, int, int]


class BoardSources:
    """The files a board is read from: each session's record and log, open and closed, the board's file, and every file
    in the Backlog's folder and the folders inside it; with the chats connected and the session the board's chat has open,
    which a board shows too. A ticket's progress comes from its log, its place from its record, a card's order and a
    stage's limit from the board's file, and an idea from its file, so whatever changes the board changes one of them."""

    def __init__(self, board: Board) -> None:
        self._board = board

    def version(self) -> int:
        """What the board reads as now, as one number that changes whenever one of its sources does."""
        chats = [(chat.id, chat.name, chat.is_busy, chat.folder) for chat in self._board.sessions.fix_sending.chats]
        active = self._board.sessions.opened.name_for(self._board.chat)
        return zlib.crc32(repr((self.stamps(), chats, active)).encode("utf-8"))

    def stamps(self) -> list[Stamp]:
        """Every file the board is read from that is there now, in a steady order."""
        sessions = self._board.sessions
        root = sessions.folder
        return [
            *self._files_in(root),
            *self._records_in(root),
            *self._records_in(sessions.closed_folder),
            *self._files_in(sessions.backlog_folder),
            *(stamp for folder in self._folders_in(sessions.backlog_folder) for stamp in self._files_in(folder)),
        ]

    def _records_in(self, folder: Path) -> list[Stamp]:
        """The record and log of each session kept in a folder of its own under folder."""
        return [stamp for session in self._folders_in(folder) for name in (SESSION_FILE, LOG_FILE) if (stamp := self._stamp(session / name)) is not None]

    def _files_in(self, folder: Path) -> list[Stamp]:
        return [stamp for entry in self._entries(folder) if entry.is_file() and (stamp := self._stamp(Path(entry.path))) is not None]

    def _folders_in(self, folder: Path) -> list[Path]:
        return [Path(entry.path) for entry in self._entries(folder) if entry.is_dir()]

    def _entries(self, folder: Path) -> list[os.DirEntry]:
        """What folder holds, by name; nothing while it is not there."""
        try:
            with os.scandir(folder) as entries:
                return sorted(entries, key=lambda entry: entry.name)
        except (FileNotFoundError, NotADirectoryError):
            return []

    def _stamp(self, path: Path) -> Stamp | None:
        """The file's place, modification time and size; none for a file that is not there, or went since it was listed."""
        try:
            stat = path.stat()
        except FileNotFoundError:
            return None
        return (path.relative_to(self._board.sessions.folder).as_posix(), stat.st_mtime_ns, stat.st_size)
