"""ChangeLog. Every edit made on a persistent node of the knowledge graph, kept the moment it is made, one line of JSON
for each, with the place in the log each format has written up to."""

from __future__ import annotations

import json
import os
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from enum import Enum
from pathlib import Path

from harness.graph.file_lines import long_path
from harness.installation.data_class import data_field

# The file in the graph's folder that keeps its change log; it belongs to the session, never to the project's history.
CHANGE_LOG_FILE_NAME = "change-log.jsonl"


class ChangeSource(str, Enum):
    """Who made a change: the person through a page, an agent through a chat, or the chat applying a hand edit."""

    UI = "ui"
    CHAT = "chat"
    HAND_EDIT = "hand_edit"


class ChangeLogUnreadable(Exception):
    """A line of the change log that does not read as a change or a format's place, named by its file and line and the
    position of the last change read before it, so the log is never read as holding fewer changes than it does."""

    def __init__(self, file: Path, line: int, after: int, reason: str) -> None:
        self.file = file
        self.line = line
        self.after = after
        super().__init__(f"{file} line {line}, after position {after}, is not a change the log can read: {reason}")


@dataclass(frozen=True)
class NodeChange:
    """*NodeChange* is one edit made on a node: the node's type and path, the file its model was opened from, the
    operation and the arguments it was made with, each a string as a tool is called with it, and who made it. Its
    position is its place in the log, given when the log appends it. It keeps the node's name as it was before the
    edit, which a format that writes the name inside more, such as a class card's label in a drawing, finds it by."""

    node_type: str
    node_path: str
    file: str
    operation: str
    arguments: dict[str, str] = field(default_factory=dict)
    source: ChangeSource = ChangeSource.CHAT
    position: int = 0
    node_name: str = ""

    @property
    def line(self) -> str:
        """The change as one line of the log."""
        return json.dumps({"position": self.position, "node_type": self.node_type, "node_path": self.node_path, "file": self.file, "operation": self.operation, "arguments": self.arguments, "source": self.source.value, "node_name": self.node_name}, ensure_ascii=False)

    @classmethod
    def from_line(cls, said: dict) -> "NodeChange":
        """The change one line of the log says."""
        return cls(said["node_type"], said["node_path"], said["file"], said["operation"], {str(name): str(value) for name, value in said.get("arguments", {}).items()}, ChangeSource(said.get("source", ChangeSource.CHAT.value)), int(said["position"]), str(said.get("node_name", "")))

    def at(self, position: int) -> "NodeChange":
        """The change at its place in the log."""
        return replace(self, position=position)


class FormatState:
    """Where one format stands against the change log: whether it is active, how many changes it has not written, and
    what failed on its last write, which a page shows as one badge for the format."""

    def __init__(self, format: str, active: bool, behind: int, failure: str) -> None:
        self._format = format
        self._active = active
        self._behind = behind
        self._failure = failure

    @property
    @data_field
    def format(self) -> str:
        return self._format

    @property
    @data_field
    def active(self) -> bool:
        return self._active

    @property
    @data_field
    def behind(self) -> int:
        """How many changes the format has not written."""
        return self._behind

    @property
    @data_field
    def failure(self) -> str:
        """What failed on the format's last write; empty when it did not fail."""
        return self._failure


class ChangeLog:
    """*ChangeLog* keeps every change made on the graph's persistent nodes in one file of JSON lines in the graph's
    folder: a change is appended, flushed and synced to disk before it is answered, and each format records the last
    position it has written (``passed``). It answers the changes after a position, a format's position, and the last
    position given; it is trimmed to a position every format and the saved graph hold. It is read the first time it is
    asked for, and appends take turns. A graph kept in no folder keeps its log in memory alone (file none)."""

    def __init__(self, file: Path | None) -> None:
        self._file = Path(file) if file is not None else None
        self._lock = threading.RLock()
        # The lock edits take turns by, apart from the lock that keeps the log's lines whole, so the log is read while
        # an edit is being made.
        self._turns = threading.RLock()
        self._changes: list[NodeChange] | None = None
        self._positions: dict[str, int] = {}
        # The formats whose last write failed, with what failed and on which file, until a write of that format passes a
        # change.
        self._failed: dict[str, tuple[str, Path | None]] = {}
        # The last position given, which a trim keeps, so a position is never given twice.
        self._last = 0
        # Whether this thread is making a change now, so an edit an edit calls, such as a story's rename calling the
        # rename every node shares, is part of that change and not a change of its own.
        self._making = threading.local()

    @property
    def file(self) -> Path | None:
        return self._file

    @property
    def taking_turns(self) -> threading.RLock:
        """The lock an edit holds from appending its change to writing it in every format, so edits take turns."""
        return self._turns

    @property
    def is_making(self) -> bool:
        """Whether this thread is making a change of the log now."""
        return getattr(self._making, "change", False)

    @contextmanager
    def making(self) -> Iterator[None]:
        """Mark this thread as making a change while the block runs."""
        before = self.is_making
        self._making.change = True
        try:
            yield
        finally:
            self._making.change = before

    @property
    def last_position(self) -> int:
        """The position of the last change appended; 0 for a log that holds none."""
        with self._lock:
            self._read()
            return self._last

    def append(self, change: NodeChange) -> NodeChange:
        """Append change at the next position and keep it on disk before answering it at its position."""
        with self._lock:
            self._read()
            logged = change.at(self._last + 1)
            self._written_line(logged.line)
            self._changes.append(logged)
            self._last = logged.position
            return logged

    def withdraw(self, change: NodeChange) -> None:
        """Take change out of the log, which its edit refused, so no format waits on it and no synch replays it."""
        with self._lock:
            self._read()
            self._written_line(json.dumps({"withdrawn": change.position}))
            self._changes = [each for each in self._changes if each.position != change.position]

    def after(self, position: int) -> list[NodeChange]:
        """Each change after position, in the order made."""
        with self._lock:
            self._read()
            return [change for change in self._changes if change.position > position]

    def passed(self, format: str, position: int) -> None:
        """Record that format has written every change up to position; a format already past it, as one a synch
        replays an earlier change for, keeps its place."""
        with self._lock:
            self._read()
            self._failed.pop(format, None)
            if position <= self._positions.get(format, 0):
                return
            self._written_line(json.dumps({"format": format, "passed": position}))
            self._positions[format] = position

    def position_of(self, format: str) -> int:
        """The last position format has written; a format that wrote none since the log began is at the start of what
        the log holds."""
        with self._lock:
            self._read()
            return self._positions.get(format, self._first_held - 1)

    def behind(self, format: str) -> int:
        """How many changes format has not written."""
        return len(self.after(self.position_of(format)))

    def state_of(self, format: str, active: bool) -> FormatState:
        """Where format stands against the log, active or not."""
        return FormatState(format, active, self.behind(format), self.failure_of(format))

    def failed(self, format: str, failure: str, file: Path) -> None:
        """Remember that format's last write failed on file, with what failed, until it passes a change."""
        with self._lock:
            self._failed[format] = (failure, Path(file))

    def failure_of(self, format: str) -> str:
        """What failed on format's last write; empty when it did not fail."""
        with self._lock:
            return self._failed.get(format, ("", None))[0]

    def failed_file_of(self, format: str) -> Path | None:
        """The file format's last write failed on; none when it did not fail."""
        with self._lock:
            return self._failed.get(format, ("", None))[1]

    def trim_to(self, position: int) -> None:
        """Drop each change up to position, which every format and the saved graph hold, and keep the rest."""
        with self._lock:
            self._read()
            kept = [change for change in self._changes if change.position > position]
            self._changes = kept
            if self._file is None:
                return
            lines = [json.dumps({"last": self._last}), *(change.line for change in kept), *(json.dumps({"format": name, "passed": at}) for name, at in self._positions.items())]
            long_path(self._file.parent).mkdir(parents=True, exist_ok=True)
            with open(long_path(self._file), "w", encoding="utf-8", newline="\n") as written:
                written.write("".join(f"{line}\n" for line in lines))
                written.flush()
                os.fsync(written.fileno())

    @property
    def _first_held(self) -> int:
        return self._changes[0].position if self._changes else self._last + 1

    def _written_line(self, line: str) -> None:
        if self._file is None:
            return
        long_path(self._file.parent).mkdir(parents=True, exist_ok=True)
        with open(long_path(self._file), "a", encoding="utf-8", newline="\n") as log:
            log.write(f"{line}\n")
            log.flush()
            os.fsync(log.fileno())

    def _read(self) -> None:
        if self._changes is not None:
            return
        self._changes = []
        if self._file is None or not long_path(self._file).is_file():
            return
        try:
            with open(long_path(self._file), encoding="utf-8") as log:
                for number, line in enumerate(log, start=1):
                    if line.strip():
                        self._take(line, number)
        except ChangeLogUnreadable:
            # Read again from the start next time, so the log is never held as the changes before the line it refused.
            self._changes, self._positions, self._last = None, {}, 0
            raise

    def _take(self, line: str, number: int) -> None:
        try:
            self._take_said(json.loads(line))
        except (ValueError, KeyError, TypeError) as unreadable:
            read = max([self._last, *(change.position for change in self._changes or [])])
            raise ChangeLogUnreadable(self._file, number, read, str(unreadable)) from unreadable

    def _take_said(self, said: dict) -> None:
        if "withdrawn" in said:
            self._changes = [each for each in self._changes if each.position != int(said["withdrawn"])]
        elif "last" in said:
            self._last = max(self._last, int(said["last"]))
        elif "format" in said:
            self._positions[str(said["format"])] = int(said["passed"])
        else:
            change = NodeChange.from_line(said)
            self._changes.append(change)
            self._last = max(self._last, change.position)
