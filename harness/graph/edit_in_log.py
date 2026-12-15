"""FileWrite, EditProcess, EditInLog. What one edit does to the files of a project, as the change log keeps it before any
of them is written: each file's text before and after, and which process makes the edit."""

from __future__ import annotations

import base64
import hashlib
import functools
import json
import os
import uuid
import zlib
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from harness.process.process import RunningProcess

if TYPE_CHECKING:
    from harness.graph.change_log import NodeChange

# How a file's bytes are read as text and written again as they were, also those of a file that is not UTF-8.
LOSSLESS = "surrogateescape"
_BYTE_ORDER_MARK = "﻿"


def same_text(one: str | None, other: str | None) -> bool:
    """Whether two texts of a file are the same but for their line endings and their byte-order mark, which git changes
    as it checks a file out; None, a file that is not there, is the same as None alone."""
    if one is None or other is None:
        return one is other
    return one == other or plain_text(one) == plain_text(other)


def with_endings_of(text: str, held: str) -> str:
    """text with the line endings and the byte-order mark of held, the file's text now."""
    marked = _BYTE_ORDER_MARK if held.startswith(_BYTE_ORDER_MARK) else ""
    return marked + (plain_text(text).replace("\n", "\r\n") if "\r\n" in held else plain_text(text))


def text_mark(text: str | None) -> str:
    """What tells one text of a file from another, the same for two that are the same text (``same_text``); empty for
    None."""
    return "" if text is None else hashlib.blake2b(plain_text(text).encode("utf-8", LOSSLESS), digest_size=16).hexdigest()


def plain_text(text: str) -> str:
    """text without its byte-order mark and with one kind of line ending, as two texts of a file are compared."""
    return text.removeprefix(_BYTE_ORDER_MARK).replace("\r\n", "\n")


@dataclass(frozen=True)
class FileWrite:
    """One write of a file an edit makes: the file as the log names it, its text before and after, None where the file is
    not there, as one the edit makes or takes away; the topmost folder made for it, empty when its folder was there; and
    the position of the change it is written for (at), when ``graph.synch`` writes a change another edit made, else 0."""

    file: str
    before: str | None
    after: str | None
    folder_made: str = ""
    at: int = 0

    @property
    def said(self) -> dict:
        """The write as a line of the log says it: the text before whole, and of the text after only the lines between
        those both texts begin and end with, so a story map of 380 KB with one line changed is kept once, not twice."""
        said: dict = {"file": self.file, "before": packed(self.before)}
        if self.after is None or self.before is None:
            said["after"] = packed(self.after)
        else:
            head, tail, between = _between(self.before, self.after)
            said["after"] = [head, tail, packed(between)]
        if self.folder_made:
            said["folder_made"] = self.folder_made
        if self.at:
            said["at"] = self.at
        return said

    @classmethod
    def from_said(cls, said: dict) -> FileWrite:
        before, after = unpacked(said["before"]), said["after"]
        if isinstance(after, list):
            lines, (head, tail, between) = before.splitlines(keepends=True), after
            after = "".join(lines[:head]) + unpacked(between) + "".join(lines[len(lines) - tail:])
        else:
            after = unpacked(after)
        return cls(str(said["file"]), before, after, str(said.get("folder_made", "")), int(said.get("at", 0)))


def _between(before: str, after: str) -> tuple[int, int, str]:
    """How many lines both texts begin with, how many more they end with, and the lines of after between."""
    was, now = before.splitlines(keepends=True), after.splitlines(keepends=True)
    most, head, tail = min(len(was), len(now)), 0, 0
    while head < most and was[head] == now[head]:
        head += 1
    while tail < most - head and was[-1 - tail] == now[-1 - tail]:
        tail += 1
    return head, tail, "".join(now[head:len(now) - tail])


def packed(text: str | None) -> str | None:
    return None if text is None else base64.b64encode(zlib.compress(text.encode("utf-8", LOSSLESS), 1)).decode("ascii")


def unpacked(packed: str | None) -> str | None:
    return None if packed is None else zlib.decompress(base64.b64decode(packed)).decode("utf-8", LOSSLESS)


@dataclass(frozen=True)
class EditProcess:
    """The process that makes an edit: its id, and when it started, since the system gives the id of a process that ended
    to a later one."""

    pid: int
    started: str

    @classmethod
    def current(cls) -> EditProcess:
        return _this_process()

    @classmethod
    def of(cls, pid: int) -> EditProcess:
        started = RunningProcess(pid).started_at
        return cls(pid, started.isoformat() if started is not None else "")

    @property
    def is_gone(self) -> bool:
        """Whether the process has ended, so nobody goes on with its edits. One that has the id and whose start the system
        does not tell is not taken for another."""
        if self == EditProcess.current():
            return False
        if not RunningProcess(self.pid).alive:
            return True
        now = EditProcess.of(self.pid).started
        return bool(now and self.started) and now != self.started


def undone_said(said: dict) -> tuple[str, list[int]] | None:
    """The edit a line of the log says its own undoes, with its changes' positions; none when it says none."""
    undoes = said.get("undoes")
    return (str(undoes[0]), [int(at) for at in undoes[1]]) if undoes else None


@functools.cache
def _this_process() -> EditProcess:
    return EditProcess.of(os.getpid())


@dataclass
class EditInLog:
    """One edit the log holds the files of until it is answered: the process making it, the chat that asked for it, the
    changes it appended, and each write of a file in the order made. The formats' places it moves are
    kept on disk with the line that says it is answered (places), so no format has passed a change whose files are taken
    back. Once answered it is held while one of its files waits to be written (waits, each with why), or a fidelity's
    format has not written one of its changes (left, by key), so the whole of it can be undone (*ChangeDiscarded*), with
    the branch checked out as it was made and what later edits wrote in its files (later, ``text_mark``). One that undoes
    another names it and its changes' positions from its first write (undoes); they leave the log as this one is
    answered, if it still names them then."""

    process: EditProcess
    chat: str = ""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    branch: str = ""
    changes: list[NodeChange] = field(default_factory=list)
    writes: list[FileWrite] = field(default_factory=list)
    places: list[str] = field(default_factory=list)
    waits: dict[str, str] = field(default_factory=dict)
    # The code files whose new text is in the log alone until the edit is over, when all are written or all wait.
    held: set[str] = field(default_factory=set)
    later: dict[str, str] = field(default_factory=dict)
    left: list[str] = field(default_factory=list)
    undoes: tuple[str, list[int]] | None = None
    is_answered: bool = False

    @property
    def positions(self) -> list[int]:
        """The position of each change the edit appended."""
        return [change.position for change in self.changes]

    @property
    def named(self) -> dict:
        """What each line of the log about the edit says of it: its id, whose it is, the chat that asked, the branch, and
        the edit it undoes."""
        undoes = {"undoes": list(self.undoes)} if self.undoes is not None else {}
        return {"edit": self.id, "process": [self.process.pid, self.process.started], "chat": self.chat, "branch": self.branch, **undoes}

    @classmethod
    def from_named(cls, said: dict) -> EditInLog:
        """The edit a line of the log names, holding none of its changes or writes yet."""
        pid, started = said["process"]
        return cls(EditProcess(int(pid), str(started)), str(said.get("chat", "")), str(said["edit"]), str(said.get("branch", "")), undoes=undone_said(said))

    @property
    def lines_of_state(self) -> Iterator[str]:
        """Each line of the log a trim keeps of the edit, after those of its changes and of its writes (``line_of``)."""
        yield from (json.dumps({**self.named, "waits": file, "why": why}) for file, why in self.waits.items())
        yield from (json.dumps({**self.named, "later": file, "mark": mark}) for file, mark in self.later.items())
        if self.is_answered:
            yield json.dumps({**self.named, "answered": [], "left": self.left})

    def text_left(self, file: str) -> str | None:
        """The text the edit left in file, which it wrote."""
        return next(write.after for write in reversed(self.writes) if write.file == file)

    def leaves(self, file: str, text: str | None) -> bool:
        """Whether text, what file holds, is what the edit left there, or what a later edit wrote in it."""
        mark = text_mark(text)
        return mark in (self.later.get(file), text_mark(self.text_left(file)))

    def line_of(self, write: FileWrite) -> str:
        """The line of the log that keeps write."""
        return json.dumps({**self.named, **write.said})

    @property
    def files(self) -> Iterator[tuple[str, list[FileWrite]]]:
        """Each file the edit wrote, the last written first, with its writes in the order made."""
        by_file: dict[str, list[FileWrite]] = {}
        for write in self.writes:
            by_file.setdefault(write.file, []).append(write)
        return iter(reversed(list(by_file.items())))
