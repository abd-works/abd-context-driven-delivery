"""ChangeLog. Every edit made on a persistent node of the knowledge graph, kept the moment it is made, one line of JSON
for each, with the place in the log each format has written up to."""

from __future__ import annotations

import json
import os
import threading
import time
from bisect import bisect_right
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from enum import Enum
from pathlib import Path
from typing import BinaryIO, TextIO

from harness.agent_tools.thread_waits import THREAD_WAITS, WaitedLock
from harness.graph.edit_in_log import EditInLog, EditProcess, FileWrite, text_mark, undone_said
from harness.graph.file_lines import long_path
from harness.graph.lines_of_edits import LinesOfEdit, LinesOfEdits
from harness.graph.removal_places import NAMED_BEFORE_CLAUDE_ARTIFACT, RemovalPlaces, format_named_now
from harness.annotations.name import Name
from harness.installation.data_class import data_field
from harness.markdown.format import Format
from harness.process.file_swap import FileSwap
from harness.process.lock_file import LockFile

# The file in the graph's folder that keeps its change log; it belongs to the session, never to the project's history.
CHANGE_LOG_FILE_NAME = "change-log.jsonl"
# How often a call waiting past a position looks at the log's file, for a change another process appended to it.
_WAIT_CHECK_SECONDS = 1.0
# How long a write of the log waits for another process writing it, as a cdd server ending does while the one started in
# its place opens the log.
_LOCK_SECONDS = 10.0
# How much the lines of answered edits may hold, which nothing reads again, before the log is written without them.
_SPENT_BYTES = 5_000_000
# How much of an argument of a change is said to a person, such as a description it wrote.
_ARGUMENT_SAID = 120
# How much of the log's end is read at a time to find where its last whole line ends.
_LOOKED_BACK = 65536


class ChangeSource(str, Enum):
    """Who made a change: the person through a page, an agent through a chat, or the chat applying a hand edit."""

    UI = "ui"
    CHAT = "chat"
    HAND_EDIT = "hand_edit"


class HandEditsMaking:
    """Whether this thread makes the node edits a person made by hand in a file (*HandEdits*), so each change it keeps
    is said to be made by a hand edit, whichever call reads the file."""

    def __init__(self) -> None:
        self._making = threading.local()

    @property
    def is_on(self) -> bool:
        return getattr(self._making, "on", False)

    @contextmanager
    def making(self) -> Iterator[None]:
        before = self.is_on
        self._making.on = True
        try:
            yield
        finally:
            self._making.on = before


HAND_EDITS_MAKING = HandEditsMaking()


class ChangeLogUnreadable(Exception):
    """A line of the change log that does not read as a change or a format's place, named by its file and line and the
    position of the last change read before it, so the log is never read as holding fewer changes than it does."""

    def __init__(self, file: Path, line: int, after: int, reason: str) -> None:
        self.file = file
        self.line = line
        self.after = after
        super().__init__(f"{file} line {line}, after position {after}, is not a change the log can read: {reason}")


def _practice_kept_in(node_type: str) -> str:
    """The practice of a change logged before changes named their practice: the folder its node's class is kept in
    under the practices, as ``cdd_guidance.practices.stories.model.story_map.Story`` is kept in ``stories``; empty for
    a class kept elsewhere."""
    parts = node_type.split(".")
    return parts[parts.index("practices") + 1] if "practices" in parts[:-2] else ""


def _position_line(key: str, at: int, follows_after: int | None = None) -> str:
    """The line of the log that keeps the position at of the fidelity's format key names, or of a format alone; with
    follows_after, the position after which the format's files follow every change (``ChangeLog.follows_after``)."""
    parts = key.split("/")
    if len(parts) != 3:
        return json.dumps({"format": key, "passed": at})
    followed = {} if follows_after is None else {"follows_after": follows_after}
    return json.dumps({"practice": parts[0], "fidelity": parts[1], "format": parts[2], "passed": at, **followed})


# The fidelities, by practice, whose Claude artifact is the design canvas: a whiteboard a log kept for one stood for a
# board the fidelity no longer draws, so its place is not the design canvas's (as SessionRecord reads a session's choice).
_DESIGN_CANVAS_FIDELITIES = frozenset({("ux", "mockup")})


def _fidelity_format_kept(said: dict) -> FidelityFormat | None:
    """The fidelity's format a position or taken line of the log names, its format by its name now
    (``format_named_now``); none for a whiteboard kept for a fidelity whose Claude artifact is the design canvas."""
    practice, fidelity, format = str(said["practice"]), str(said["fidelity"]), str(said["format"])
    if format in NAMED_BEFORE_CLAUDE_ARTIFACT and (practice, fidelity) in _DESIGN_CANVAS_FIDELITIES:
        return None
    return FidelityFormat(practice, fidelity, format_named_now(format))


# The edits that move a node out of the file that held it into another, with what was made on it (issue 289).
_MOVES_OUT_OF_FILE = frozenset({"move_to", "move_member_to", "move_scenarios_to", "move_story_tests", "move_shown_to"})


def _changes_of(file: str, changes: list[NodeChange]) -> list[NodeChange]:
    """Each of changes made on a node of file: the file its tools named it by, or one that wrote the node's own lines
    in another format as it was made (``NodeChange.held_in``); every one of them when none names file, as for a file
    that imports the node. One batch wrote member_lines.py's two members as gone from class_move.py (issue 289)."""
    named = [change for change in changes if change.file == file or file in change.held_in.values()]
    return named or changes


def _taken_line(key: str, at: int) -> str:
    """The line of the log that keeps a change at, which the fidelity's format key names took while it waited."""
    practice, fidelity, format = key.split("/")
    return json.dumps({"practice": practice, "fidelity": fidelity, "format": format, "took": at})


@dataclass(frozen=True)
class NodeChange:
    """*NodeChange* is one edit made on a node: the node's type and path, the file its model was opened from, the
    operation and the arguments it was made with, each a string as a tool is called with it, and who made it. Its
    position is its place in the log, given when the log appends it. It keeps the node's name as it was before the
    edit, which a format that writes the name inside more, such as a class card's label in a drawing, finds it by. A
    removal keeps where each format other than the node's own drew, declared or carded it (written_at, *RemovalPlaces*),
    read while the node was still on the graph, so a format that writes the removal later, such as through
    ``graph.synch``, finds what to take out without the node (*RemovalWritten*). An edit whose argument names another node by its path, such as a class's
    member, keeps that node's name as it was before the edit (named_before, by the argument), so a format written after
    the graph took the edit, when the path leads nowhere, finds it on the node's own lines. A rename keeps the path the
    graph gives the node under its new name (new_path, ``Node.path_named``), worked out when it is logged, which the
    paths after it follow (``path_after``), so the log and the graph join a node by one path however the graph names
    it (card 4d716955f33b); so does a move whose node the graph names otherwise than by its parent's path and its own
    name, as a module under a folder that gives no level of the path (card 92a30153e17a). A change keeps the file that
    wrote the node's own lines in each other format when it was made (held_in, by format), so a format that finds
    the node in no file of its own later tells one lost from its file, by a hand edit, from one it never held (card
    5ae6eb761302)."""

    node_type: str
    node_path: str
    file: str
    operation: str
    arguments: dict[str, str] = field(default_factory=dict)
    source: ChangeSource = ChangeSource.CHAT
    position: int = 0
    node_name: str = ""
    practice: str = ""
    written_at: RemovalPlaces = field(default_factory=RemovalPlaces)
    named_before: dict[str, str] = field(default_factory=dict)
    new_path: str = ""
    held_in: dict[str, str] = field(default_factory=dict)

    @property
    def line(self) -> str:
        """The change as one line of the log."""
        said = {"position": self.position, "node_type": self.node_type, "node_path": self.node_path, "file": self.file, "operation": self.operation, "arguments": self.arguments, "source": self.source.value, "node_name": self.node_name, "practice": self.practice}
        kept = {name: value for name, value in (("written_at", self.written_at.said()), ("named_before", self.named_before), ("new_path", self.new_path), ("held_in", self.held_in)) if value}
        return json.dumps({**said, **kept}, ensure_ascii=False)

    @property
    def said(self) -> str:
        """The change as a person is told it: its position, and the tool call that makes it again."""
        arguments = "".join(f", {name}={value if len(value) <= _ARGUMENT_SAID else f'{value[:_ARGUMENT_SAID]}...'!r}" for name, value in self.arguments.items())
        return f"change {self.position} ({self.operation} on {self.node_path}{arguments})"

    @classmethod
    def from_line(cls, said: dict) -> "NodeChange":
        """The change one line of the log says."""
        return cls(said["node_type"], said["node_path"], said["file"], said["operation"], {str(name): str(value) for name, value in said.get("arguments", {}).items()}, ChangeSource(said.get("source", ChangeSource.CHAT.value)), int(said["position"]), str(said.get("node_name", "")), str(said.get("practice", "")) or _practice_kept_in(said["node_type"]), RemovalPlaces.from_said(said.get("written_at", {})), {str(name): str(value) for name, value in said.get("named_before", {}).items()}, str(said.get("new_path", "")), {str(format): str(file) for format, file in said.get("held_in", {}).items()})


    def at(self, position: int) -> "NodeChange":
        """The change at its place in the log."""
        return replace(self, position=position)

    def path_after(self, path: str) -> str | None:
        """path as this change leaves it: under the path it moved or renamed, the head it gives that node
        (``_head``) and the rest as it was; None when it removed the node at path or above it; path as it was for any
        other change, or a change of a node elsewhere."""
        changed = self.node_path
        if path != changed and not path.startswith(f"{changed}/"):
            return path
        if self.operation == "remove":
            return None
        head = self._head()
        return path if head is None else head + path[len(changed):]

    def _head(self) -> str | None:
        """The path this change gives the node it renamed or moved: a rename, or a move under another parent, the path it
        recorded (new_path), else, for a rename logged before renames recorded one, its own name under the same parent
        (``Name.kebab``), and for a move that records none the parent it names; a move before another node that node's
        parent; None for any other change, and for a node whose path its place gives, as a step's ``step-2``
        (``PersistentNode.path_names_it``), which a rename or a move leaves as it was."""
        # The persistent node is a model node, whose module imports this one.
        from harness.graph.persistent_node import PersistentNode

        if self.operation in ("rename", "move_under") and self.new_path:
            return self.new_path
        kind = PersistentNode.kinds.get(self.node_type)
        if kind is not None and not kind.path_names_it:
            return None
        parent, _, leaf = self.node_path.rpartition("/")
        name, under, other = (self.arguments.get(each) for each in ("name", "parent", "other"))
        if self.operation == "rename" and isinstance(name, str):
            return "/".join(level for level in (parent, Name(name).kebab) if level)
        if self.operation == "move_under" and isinstance(under, str) and under:
            return f"{under}/{leaf}"
        if self.operation == "move_before" and isinstance(other, str) and other:
            return "/".join(level for level in (other.rpartition("/")[0], leaf) if level)
        return None


@dataclass(frozen=True)
class FidelityFormat:
    """*FidelityFormat* is one format as one fidelity of a practice writes it, such as drawio for the Stories story map:
    the change log keeps a position for each, so a format off for one fidelity falls behind on that fidelity's changes,
    and catches up when it is switched on, while another fidelity that writes the format goes on writing it."""

    practice: str
    fidelity: str
    format: str

    @classmethod
    def of(cls, fidelity: object, format: str) -> "FidelityFormat":
        """format as fidelity, a fidelity of a practice's guidance, writes it."""
        return cls(fidelity.practice_guidance.key, fidelity.name, format)

    @property
    def key(self) -> str:
        """How the log names it: practice, fidelity and format, such as ``stories/story_map/drawio``."""
        return f"{self.practice}/{self.fidelity}/{self.format}"

    def writes(self, change: NodeChange) -> bool:
        """Whether change is one of its practice's, which it writes; a change logged before changes named their
        practice is every practice's."""
        return not change.practice or change.practice == self.practice


@dataclass(frozen=True)
class DrawingUndone:
    """*DrawingUndone* is one drawing that still shows an edit ``graph.discard`` undid, until it is drawn from the graph
    again (*DrawingsCaughtUp*): the fidelity's format that draws it (written), the first change of the edit, by which a
    draw that fails is told, and what the drawing drew while the graph held the edit, as *DrawnBefore* says it, each
    cell keyed by the paths its nodes have without the edit. The undone edit is in the log no more, so the log keeps
    this in its place: a discard whose drawing was held open, or whose server ended before it was drawn, left the undone
    class on the drawing for good (card 9e638dacde0f)."""

    written: FidelityFormat
    change: NodeChange
    before: dict

    @property
    def drawing(self) -> str:
        """The drawing, by its path from the project's root."""
        return str(self.before["drawing"])

    @property
    def said(self) -> str:
        return f"{self.drawing} still shows {self.change.said}, which was discarded"

    @property
    def line(self) -> str:
        """The line of the log that keeps it."""
        return json.dumps({"undone_on": self.written.key, "change": json.loads(self.change.line), "before": self.before}, ensure_ascii=False)

    @classmethod
    def from_line(cls, said: dict) -> DrawingUndone:
        return cls(FidelityFormat(*str(said["undone_on"]).split("/")), NodeChange.from_line(said["change"]), dict(said["before"]))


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

    @property
    @data_field
    def standing(self) -> str:
        """Where its badge shows it: failed when its last write failed, off when it is not active, behind when it has
        changes it has not written, else caught-up."""
        if self._failure:
            return "failed"
        if not self._active:
            return "off"
        return "behind" if self._behind else "caught-up"

    @property
    @data_field
    def said(self) -> str:
        """What its badge says of where it stands and of what a press on it does: a press writes what it failed at or
        is behind, turns it on when it is off, and turns it off when it holds every change."""
        if self._failure:
            return f"{self._failure.removesuffix('.')}. Click to write it again."
        if not self._active:
            behind = f" and {self._behind} changes behind" if self._behind else ""
            return f"{self._format} is off{behind}. Click to turn it on and write every change."
        if self._behind:
            return f"{self._format} is {self._behind} changes behind. Click to write them."
        return f"{self._format} holds every change. Click to turn it off."


@dataclass(frozen=True)
class _Failure:
    """A format's failed write: what failed, on which file, and the first and last position of the changes it was told
    for, the change it failed at or the changes of the batch it failed through; and the key of each fidelity's format
    that held the change already, whose later passes make nothing of it good."""

    said: str
    file: Path
    first: int
    last: int
    held_by: frozenset[str] = frozenset()

    def covers(self, position: int) -> bool:
        return self.first <= position <= self.last


class HeldPasses:
    """The passes a *ChangeLog* holds while a block runs: where each fidelity's format stood before its first, the
    position it keeps when the block ends, its last pass unless one was put back, and the changes it took while an
    earlier one waited for another file."""

    def __init__(self, passed: Callable[[FidelityFormat, int], None]) -> None:
        self.before: dict[str, int] = {}
        self.kept: dict[FidelityFormat, int] = {}
        self.taken: dict[str, set[int]] = {}
        self._passed = passed

    def passing(self, written: FidelityFormat, position: int, standing: int) -> None:
        """Hold the pass of written to position, from where it was standing."""
        self.before.setdefault(written.key, standing)
        self.kept[written] = position
        self._passed(written, position)

    def taking(self, written: FidelityFormat, position: int) -> None:
        """Hold that written took the change at position while an earlier one waits (``ChangeLog.wrote``)."""
        self.taken.setdefault(written.key, set()).add(position)
        self._passed(written, position)

    def put_back(self, written: FidelityFormat, missed: list[int]) -> None:
        """Leave written waiting, when the block ends, for the changes at missed, which its file did not take: it keeps
        the position before the first of them, so it waits for every change after, and took none of them. A format
        already back there stays, and so does one that passed nothing, waiting for an earlier change."""
        if written in self.kept:
            self.kept[written] = min(self.kept[written], missed[0] - 1)
        self.taken.get(written.key, set()).difference_update(missed)


class ChangesSince:
    """The changes a change log kept after one position, read from it once (``ChangeLog.changes_since``), which give
    the path each node held then where it stands now."""

    def __init__(self, changes: list[NodeChange]) -> None:
        self._changes = changes
        # The path each path asked for stands at now, kept, since many cells of a drawing name one node.
        self._now: dict[str, str | None] = {}

    def path_of(self, path: str) -> str | None:
        """The path the node at path stands at now: each change, a rename or a move of it or of a node above it, gives
        it in turn (*NodeChange* ``path_after``); None once a change removed it or a node above it."""
        if path not in self._now:
            self._now[path] = self._path_through(path)
        return self._now[path]

    def _path_through(self, path: str) -> str | None:
        now: str | None = path
        for later in self._changes:
            now = later.path_after(now)
            if now is None:
                return None
        return now


class FormerPaths:
    """The paths the nodes of one practice held before the renames and moves a change log keeps (``ChangeLog.former_paths``).
    A folder keeps the name its node had until the edit that renames it is written there, so a node's files are looked for
    under each path it held, whichever edit gave it another: a class renamed on its card, whose aggregate was then
    renamed, was looked for under the aggregate's new name alone, where no folder was yet, and its rename passed as
    written with its code as it was (card d8a4494eed73)."""

    def __init__(self, changes: list[NodeChange], practice: str) -> None:
        # Each path a change gave a node, with the place of the change among changes and the path it took the node from.
        self._taken_from: dict[str, list[tuple[int, str]]] = {}
        for at, change in enumerate(changes):
            after = change.path_after(change.node_path) if change.practice == practice else None
            if after is not None and after != change.node_path:
                self._taken_from.setdefault(after, []).append((at, change.node_path))
        # Each change in the log's order: its place, the path it took a node from and the path it gave it.
        self._in_order = sorted((at, source, after) for after, steps in self._taken_from.items() for at, source in steps)
        # Each path a change took a node away from.
        self._left = {source for _, source, _ in self._in_order}

    def left_behind(self, path: str) -> bool:
        """Whether a rename or a move the log keeps took the node at path away from there, path naming the nodes above it
        by the names they hold now or held before: a file that still names a node at path names it as it was before that
        change. The node's earliest path, carried through every change in the log's order, ends elsewhere; the path a
        node holds now ends at itself, even when the log took a node above it away from an earlier name."""
        earliest = ([path, *self.of(path)])[-1]
        return self._carried(earliest) != path

    def left_at_or_under(self, path: str) -> bool:
        """Whether a node at path, below it or above it is one a rename or a move the log keeps took away from there,
        path naming the nodes by the names they hold now or held before."""
        held = [path, *self.of(path)]
        return self.left_behind(path) or any(left.startswith(f"{each}/") for each in held for left in self._left)

    def _carried(self, path: str) -> str:
        """path carried through every change of the log in order: where the node at path, or under it, stands now."""
        for _, source, after in self._in_order:
            if path == source or path.startswith(f"{source}/"):
                path = after + path[len(source):]
        return path

    def of(self, path: str) -> list[str]:
        """Each path the node at path now held before, the latest first; none when nothing renamed or moved it, or a
        node above it."""
        found: list[str] = []
        before = None
        while (step := self._step_to(path, before)) is not None:
            before, path = step
            found.append(path)
        return found

    def _step_to(self, path: str, before: int | None) -> tuple[int, str] | None:
        """The place of the last change, among those before the place before when given, that gave path or a path above it,
        and the path the node held until then; none when no change gave any."""
        parts = path.split("/")
        heads = ["/".join(parts[:end]) for end in range(1, len(parts) + 1)]
        steps = [(at, source + path[len(head):]) for head in heads for at, source in self._taken_from.get(head, []) if before is None or at < before]
        return max(steps, default=None)


class EditTurn:
    """The turn the edits of one change log take (``ChangeLog.taking_turns``): a lock one thread holds at a time, as
    many times as it takes it, that knows which thread holds it, so a caller asks whether it holds the turn
    (``is_held_here``) without reaching into the lock: ``RLock._is_owned`` is CPython's own, kept by no promise (card
    5503fe95fede). Its wait counts as the thread waiting, and a call that waits for it tells its caller which call has it
    (*WaitedLock*): an edit waiting for a long synch was told to the person as holding a thread of the cdd server for
    over ten seconds (issue #232)."""

    def __init__(self) -> None:
        self._lock = WaitedLock()

    def acquire(self, blocking: bool = True, timeout: float = -1) -> bool:
        """Take the turn, waiting for another holder unless blocking is false, and no longer than timeout seconds when
        one is given; whether it was taken."""
        if not blocking:
            return self._lock.take_if_free()
        if timeout >= 0:
            return self._lock.take_within(timeout)
        self._lock.take()
        return True

    def release(self) -> None:
        """Let go of the turn this thread took once. A thread that does not hold it fails as the lock does, and the
        count and the holder stay as they were (card f2a3244065d2)."""
        self._lock.release()

    def __enter__(self) -> EditTurn:
        self.acquire()
        return self

    def __exit__(self, *_exc: object) -> None:
        self.release()

    @property
    def is_held_here(self) -> bool:
        """Whether this thread holds the turn now."""
        return self._lock.is_held_here

    @property
    def held_by(self) -> str:
        """What holds the turn: the tool whose call holds it, else the run in the background or the thread that does;
        empty when none does (*WaitedLock* ``held_by``)."""
        return self._lock.held_by

    def give_way(self) -> None:
        """Wait until each edit waiting now for the turn has taken it, as a synch does between its turns
        (*GraphSynch*)."""
        self._lock.give_way()


class _AppendsTold:
    """A listener of the changes a thread appends (``ChangeLog.appends_told``), taking each as ``appended_here``'s list
    does."""

    def __init__(self, told: Callable[[NodeChange], None]) -> None:
        self._told = told

    def append(self, change: NodeChange) -> None:
        self._told(change)


class ChangeLog:
    """*ChangeLog* keeps every change made on the graph's persistent nodes in one file of JSON lines in the graph's
    folder: a change is appended, flushed and synced to disk before it is answered, and each format records the last
    position it has written (``passed``). It answers the changes after a position, a format's position, and the last
    position given; it is trimmed to a position every format and the saved graph hold. It is read the first time it is
    asked for, and appends take turns. A graph kept in no folder keeps its log in memory alone (file none)."""

    def __init__(self, file: Path | None) -> None:
        self._file = Path(file) if file is not None else None
        self._lock = threading.RLock()
        # The lock the processes that write the log's file take turns by, used while this one's own lock is held.
        self._file_lock = LockFile(long_path(self._file.with_name(f"{self._file.name}.lock")), _LOCK_SECONDS) if self._file is not None else None
        # The lock edits take turns by, apart from the lock that keeps the log's lines whole, so the log is read while
        # an edit is being made.
        self._turns = EditTurn()
        self._changes: list[NodeChange] | None = None
        # The former paths of each practice's nodes, with how many changes the log held and its last position as made.
        self._former: dict[str, tuple[tuple[int, int], FormerPaths]] = {}
        # The last position each fidelity's format has written, by its key; a format alone, as a log written before
        # positions were kept for each fidelity names it, is where each of its fidelities without a position of its own
        # stands.
        self._positions: dict[str, int] = {}
        # The position after which each fidelity's format is owed every change, by its key (``follows_after``).
        self._follows_after: dict[str, int] = {}
        # The changes that gave a node another path or removed it, with how many changes the log held and its last
        # position as they were found.
        self._moving: tuple[tuple[int, int], list[NodeChange]] | None = None
        # Each format's failed writes, by the change each failed at first, until the format writes or passes that
        # change: one for each file, since a change that waits holds back only the changes of its own file.
        self._failed: dict[str, dict[int, _Failure]] = {}
        # The last position given, which a trim keeps, so a position is never given twice.
        self._last = 0
        # Whether this thread is making a change now, so an edit an edit calls, such as a story's rename calling the
        # rename every node shares, is part of that change and not a change of its own.
        self._making = threading.local()
        # How many changes this process has appended, told to each call waiting past a position (``wait_past``) under a
        # lock of its own, so a call that waits never holds the log's lock. A count, never a position: a log replaced by
        # one at a lower position counts its positions from the start again, and a position kept from the old log made
        # every wait answer at once, so the call spun for its whole time (card 3f0cc373d03d).
        self._appended = threading.Condition()
        self._appends = 0
        # The changes each fidelity's format took while it waited for an earlier one, by its key (``took``).
        self._taken: dict[str, set[int]] = {}
        # The passes held (``passes_held``) while they are; none while they are not.
        self._held: HeldPasses | None = None
        # The changes taken out of the log, by their positions (``withdraw``), as the log now on disk says: one that
        # replaced it counts its positions from the start again.
        self._withdrawn: set[int] = set()
        # Those withdrawn through this log, each itself: a drawing may still wait for one once a trimmed log, read again,
        # no longer says it was withdrawn.
        self._withdrawn_here: list[NodeChange] = []
        # Each edit the log holds the files of, by its id, in the order begun: one no line says was answered or taken
        # back, which a thread makes now, another process makes, or whose process ended halfway (``left_halfway``); and
        # an answered one that waits for a file (``files_waiting``) or for a format (``edit_held``).
        self._edits: dict[str, EditInLog] = {}
        # The lines each edit of the last day changed in each file, whose texts the log has let go of.
        self._lines_of_edits = LinesOfEdits()
        # The drawings that still show an edit undone, the first undone first, and why each that could not be drawn
        # without it was not, by the drawing.
        self._undone_drawings: list[DrawingUndone] = []
        self._undone_failures: dict[str, str] = {}
        # How much the lines of the edits answered since the last trim hold.
        self._spent = 0
        # The size and modification time of the file as this log last read or wrote it, so a file deleted or replaced
        # since, as a session's folder taken away between two runs is, is read again; none for a file not there.
        self._seen: tuple[int, int] | None = None

    @property
    def file(self) -> Path | None:
        return self._file

    @contextmanager
    def passes_held(self, passed: Callable[[FidelityFormat, int], None]) -> Iterator[HeldPasses]:
        """Hold every pass recorded while the block runs, each told to passed: a format's position moves at once, so
        the next change is written after it, but only its last position is kept on disk, when the block ends, one line
        for each format written together with one flush, even when the block ends by a failure, so the passes made
        before it are kept. A pass put back (``HeldPasses.put_back``) leaves its format at that position instead, so it
        waits for the changes after it. A block run while passes are held already, such as a synch a batch's edit sets
        off, joins the passes held: the outer block keeps them when it ends."""
        if self._held is not None:
            yield self._held
            return
        held = self._held = HeldPasses(passed)
        try:
            yield held
        finally:
            self._held = None
            with self._lock:
                self._places_kept([_position_line(written.key, position) for written, position in held.kept.items()
                                   if position > held.before.get(written.key, 0)])
                for written, position in held.kept.items():
                    self._positions[written.key] = position
                self._places_kept([_taken_line(key, at) for key, taken in held.taken.items() for at in sorted(taken)])

    ## the files of each edit, kept before they are written

    @contextmanager
    def edit_whole(self, chat: str = "", branch: str = "") -> Iterator[EditInLog]:
        """Keep each write of a file this thread makes while the block runs as one edit's, asked for by chat on branch, until it is
        answered as the block ends: an edit the log says nothing more of was cut off halfway, and the next server takes it
        back (``left_halfway``). The places the formats move to meanwhile are kept on disk with that last line, in one
        write, so no format has passed a change that is taken back. A block inside another's is part of that edit."""
        outer = self.edit_made_here
        if outer is not None:
            yield outer
            return
        edit = self._making.edit = EditInLog(EditProcess.current(), chat, branch=branch)
        try:
            yield edit
        finally:
            self._making.edit = None
            with self._lock:
                self._answered(edit)

    @property
    def edit_made_here(self) -> EditInLog | None:
        """The edit this thread makes now (``edit_whole``); none outside one."""
        return getattr(self._making, "edit", None)

    def write_kept(self, write: FileWrite) -> None:
        """Keep write, which the edit made on this thread is about to make, on disk before the file is written; nothing
        outside an edit, as for a drawing, which is drawn from the graph again."""
        edit = self.edit_made_here
        if edit is None:
            return
        write = replace(write, at=getattr(self._making, "at", 0))
        with self._lock:
            self._read()
            self._edits[edit.id] = edit
            self._taken_write(edit, write)
            line = edit.line_of(write)
            self._spent += len(line)
            self._written_line(line)

    @contextmanager
    def writing(self, position: int) -> Iterator[None]:
        """Keep each write this thread makes while the block runs as one for the change at position, which an earlier
        edit made and a format had not written: once answered, it is counted to that edit (``_settled``), so undoing that
        edit puts back the files a later synch wrote for it too."""
        before = getattr(self._making, "at", 0)
        self._making.at = position
        try:
            yield
        finally:
            self._making.at = before

    def edit_held(self, position: int) -> EditInLog | None:
        """The answered edit that made the change at position, while it waits somewhere with its files' texts; none for
        one every file and format holds, and for one logged before the log kept texts."""
        with self._lock:
            self._read()
            self._held_let_go()
            return next((edit for edit in self._edits.values() if edit.is_answered and position in edit.positions), None)

    @property
    def edits_held(self) -> list[EditInLog]:
        """Each answered edit that waits somewhere (``edit_held``), the first made first."""
        with self._lock:
            self._read()
            self._held_let_go()
            return [edit for edit in self._edits.values() if edit.is_answered and edit.changes]

    @property
    def left_halfway(self) -> list[EditInLog]:
        """Each edit the log never says was answered, whose process is gone, the last begun first."""
        with self._lock:
            self._read()
            return [edit for edit in reversed(list(self._edits.values())) if not edit.is_answered and edit.process.is_gone]

    def kept_to_finish(self, edit: EditInLog, reached: list[str]) -> None:
        """Answer that edit, left halfway, keeping its changes in the log: no format has passed them, so the replay as
        the graph is read writes each in every format that has not taken it (*EditsLeftHalfway*). Only reached, the files
        that hold it, keep the lines it changed: the replay writes every other one as an edit of its own, so a file the
        edit never reached is not told as saved outside, the edit taken out of it."""
        with self._lock:
            edit.writes = [write for write in edit.writes if write.file in reached]
            self._answered(edit)

    def taken_back(self, edit: EditInLog) -> None:
        """Keep that edit, left halfway, was taken back: the changes it appended leave the log with it, in one line."""
        with self._lock:
            self._written_line(json.dumps({"edit": edit.id, "taken_back": edit.positions}))
            self._let_go_of(edit.id, edit.positions)

    def _taken_write(self, edit: EditInLog, write: FileWrite) -> None:
        """Take write as one of edit's, and as what a later edit wrote in a file of each edit held before it."""
        edit.writes.append(write)
        for held in self._edits.values():
            if held is not edit and held.is_answered and any(each.file == write.file for each in held.writes):
                held.later[write.file] = text_mark(write.after)

    ## the edits a file saved outside the session took out

    @property
    def is_editing(self) -> bool:
        """Whether an edit the log holds a change or a write of is not answered yet."""
        return any(not edit.is_answered for edit in list(self._edits.values()))

    @property
    def files_with_lines(self) -> list[str]:
        """Each file an edit of the last day changed lines of. What the log held as it was last read or written."""
        return self._lines_of_edits.files

    def taken_out_of(self, file: str, now: str, branch: str) -> list[LinesOfEdit]:
        """Each edit of the last day that now, what somebody saved as file while branch was checked out, took out."""
        with self._lock:
            return self._lines_of_edits.taken_out(file, now, branch)

    def told_taken_out(self, edits: list[LinesOfEdit]) -> None:
        """Keep that edits are told as taken out, so none is told again."""
        with self._lock:
            files = {each.file: [one for one in edits if one.file == each.file] for each in edits}
            self._written_lines([self._lines_of_edits.let_go(file, gone) for file, gone in files.items()])

    def _lines_kept(self, edit: EditInLog, only: str = "") -> None:
        """Keep the lines edit changed in each text file it has written, or in only: one that waits has them kept as it is
        written, named by the changes of it made on a node of that file (``_changes_of``). Nothing of an edit taken
        back, whose changes left the log. An edit that moves a node out of a file lets go there each earlier edit whose
        lines it took out (``LinesOfEdits.wrote``)."""
        made_for = {write.at for write in edit.writes if write.at}
        changes = [*edit.changes, *(change for change in (self._changes or []) if change.position in made_for)]
        if not changes and edit.undoes is None:
            return
        lines, moves = [], any(change.operation in _MOVES_OUT_OF_FILE for change in changes)
        for file, writes in edit.files:
            written = Format.from_extension(Path(file).suffix)
            if (file == only if only else file not in edit.waits) and (written.is_code or written == "markdown"):
                said = "; ".join(change.said for change in _changes_of(file, changes))
                lines.append(self._lines_of_edits.wrote(edit.id, file, said, edit.branch, writes[0].before, writes[-1].after, moves))
        lines = [line for line in lines if line is not None]
        self._spent += sum(map(len, lines))
        self._written_lines(lines)

    ## the drawings that still show an edit undone

    def drawings_show_undone(self, drawings: list[DrawingUndone]) -> None:
        """Keep that each of drawings shows the edit being undone, with the line that answers the discard, so the two
        are on disk together."""
        with self._lock:
            self._read()
            self._undone_drawings.extend(drawings)
            lines = [each.line for each in drawings]
            self._spent += sum(map(len, lines))
            self._places_kept(lines)

    def undone_drawings(self, written: FidelityFormat) -> list[DrawingUndone]:
        """Each drawing of a fidelity's format (written) that still shows an edit undone, the first undone first."""
        with self._lock:
            self._read()
            return [each for each in self._undone_drawings if each.written == written]

    def undone_not_drawn(self, undone: DrawingUndone, why: str) -> None:
        """Remember why the drawing could not be drawn without the edit undone, until it is."""
        self._undone_failures[undone.drawing] = why

    def why_not_drawn(self, undone: DrawingUndone) -> str:
        """Why the drawing could not be drawn without the edit undone; empty while that was not tried."""
        return self._undone_failures.get(undone.drawing, "")

    def drawn_without(self, undone: list[DrawingUndone]) -> None:
        """Keep that the drawing of each of undone shows its edit no more."""
        with self._lock:
            self._read()
            for drawing in dict.fromkeys(each.drawing for each in undone):
                self._written_line(json.dumps({"drawn_without_undone": drawing}))
                self._taken_drawn(drawing)

    def _taken_drawn(self, drawing: str) -> None:
        self._undone_drawings = [each for each in self._undone_drawings if each.drawing != drawing]
        self._undone_failures.pop(drawing, None)

    ## the files that wait to be written

    @property
    def files_waiting(self) -> dict[str, list[EditInLog]]:
        """Each file the log holds a text of that could not be written there yet, with the edits that wait for it, the
        last made last. What the log held as it was last read or written: a log not read yet holds none."""
        waiting: dict[str, list[EditInLog]] = {}
        with self._lock:
            for edit in self._edits.values():
                for file in (*edit.waits, *(edit.held - set(edit.waits))):
                    waiting.setdefault(file, []).append(edit)
        return waiting

    @contextmanager
    def held_still(self) -> Iterator[None]:
        """No other thread changes what the log holds while the block runs, so a reader that finds an edit a file waits
        for also finds the text the edit left there: between the two, the edit may be answered and let go."""
        with self._lock:
            yield

    @property
    def holds_files_waiting(self) -> bool:
        with self._lock:
            return any(edit.waits or edit.held for edit in self._edits.values())

    def waiting_at(self, file: str) -> list[EditInLog]:
        """The edits file waits for, the last made last (``files_waiting``)."""
        with self._lock:
            return [edit for edit in self._edits.values() if file in edit.waits or file in edit.held]

    def waits(self, edit: EditInLog, file: str, why: str) -> None:
        """Keep that file waits for the text edit wrote there last, and why."""
        with self._lock:
            edit.held.discard(file)
            edit.waits[file] = why
            self._written_line(json.dumps({**edit.named, "waits": file, "why": why}))

    def written(self, file: str, edits: list[EditInLog]) -> None:
        """Keep that file holds the text edits waited to write there, and let go of each that waits for no other."""
        with self._lock:
            for edit in edits:
                edit.held.discard(file)
            edits = [edit for edit in edits if file in edit.waits]
            if not edits:
                return
            self._written_line(json.dumps({"written": file, "edits": [edit.id for edit in edits]}))
            for edit in edits:
                if edit.is_answered:
                    self._lines_kept(edit, only=file)
            self._taken_written(file, [edit.id for edit in edits])

    def stops_waiting(self, file: str, edit: EditInLog) -> None:
        """Keep that file waits no more for edit, its text as it is: somebody else's words there, which hold the edit
        already or are to keep it out, as graph.discard with a format has it (card 1b8045e1e563). Kept as a write of it,
        so the log read again lets go of the wait too, but with no lines of the edit kept for it, since it holds none."""
        with self._lock:
            if file not in edit.waits:
                return
            self._written_line(json.dumps({"written": file, "edits": [edit.id]}))
            self._taken_written(file, [edit.id])

    def _taken_written(self, file: str, edits: list[str]) -> None:
        for edit in (self._edits.get(id) for id in edits):
            if edit is not None:
                edit.waits.pop(file, None)
                self._let_go_unless_held(edit)

    def _let_go_unless_held(self, edit: EditInLog) -> None:
        if edit.is_answered and not edit.waits and not any(self._is_behind(key, at) for key in edit.left for at in edit.positions):
            self._edits.pop(edit.id, None)

    def _held_let_go(self) -> None:
        for edit in list(self._edits.values()):
            self._let_go_unless_held(edit)

    def _is_behind(self, key: str, position: int) -> bool:
        """Whether the fidelity's format key names has neither passed nor taken the change at position, from what is held
        in memory, as while the log is being read."""
        return position > self._positions.get(key, self._positions.get(key.rpartition("/")[2], 0)) and position not in self._taken.get(key, ())

    def _answered(self, edit: EditInLog) -> None:
        counted = self._counted_to_others(edit)
        if edit.places or edit.id in self._edits:
            said = {"left": edit.left, "counted": counted, "undoes": edit.undoes}
            self._written_line(json.dumps({"edit": edit.id, "answered": [json.loads(place) for place in edit.places], **{name: each for name, each in said.items() if each}}))
        edit.places = []
        self._lines_kept(edit)
        self._settled(edit, counted)
        self._held_let_go()
        if self._spent > _SPENT_BYTES:
            # No change is at the position before the first: the trim drops the answered edits' lines alone.
            self.trim_to(0)

    def _counted_to_others(self, edit: EditInLog) -> list[list]:
        """Each write of edit made for a change of another edit held (``writing``), by its place among edit's writes,
        with that edit's id."""
        makers = {at: held.id for held in self._edits.values() if held is not edit and held.is_answered for at in held.positions}
        return [[place, makers[write.at]] for place, write in enumerate(edit.writes) if write.at in makers]

    def _settled(self, edit: EditInLog, counted: list[list]) -> None:
        """Take edit as answered: each of its writes counted to another edit is that one's from now on, with the wait
        for its file, and the edit it undoes leaves the log with its changes."""
        edit.is_answered = True
        writes, places = edit.writes, {place for place, _ in counted}
        edit.writes = [write for place, write in enumerate(writes) if place not in places]
        for place, id in counted:
            maker, write = self._edits[id], writes[place]
            maker.writes.append(write)
            if write.file in edit.waits:
                maker.waits[write.file] = edit.waits[write.file]
        edit.waits = {file: why for file, why in edit.waits.items() if any(write.file == file for write in edit.writes)}
        last = {write.file: text_mark(write.after) for write in writes}
        for file in {writes[place].file for place in places}:
            for held in self._edits.values():
                if held.is_answered and any(write.file == file for write in held.writes):
                    held.later[file] = last[file]
        if edit.undoes is not None:
            self._words_undone(edit.undoes[0])
            self._let_go_of(*edit.undoes)

    def _words_undone(self, id: str) -> None:
        """Have each edit held that the one undone (id) wrote a file after find its own text there again, also where the
        file waited for both and nothing was written to undo it."""
        undone = self._edits.get(id)
        for file, writes in undone.files if undone is not None else ():
            for held in self._edits.values():
                if held is not undone and held.later.get(file) == text_mark(writes[-1].after):
                    held.later[file] = text_mark(writes[0].before)

    def _let_go_of(self, id: str, positions: list[int]) -> None:
        self._edits.pop(id, None)
        gone = set(positions)
        self._changes = [each for each in self._changes if each.position not in gone]
        self._withdrawn |= gone
        for failures in self._failed.values():
            for position in gone:
                failures.pop(position, None)

    def _places_kept(self, lines: list[str]) -> None:
        """Keep lines, each a format's place in the log: with the line that answers the edit made on this thread, else
        at once."""
        edit = self.edit_made_here
        if edit is None:
            self._written_lines(lines)
        else:
            edit.places.extend(lines)

    @property
    def taking_turns(self) -> EditTurn:
        """The lock an edit holds from appending its change to writing it in every format, so edits take turns."""
        return self._turns

    @property
    def holds_turn(self) -> bool:
        """Whether this thread holds the turn edits take now."""
        return self._turns.is_held_here

    @contextmanager
    def turn_let_go(self) -> Iterator[None]:
        """Let go of the turn wholly while the block runs, however many times this thread took it, then take it back
        as many times; nothing for a thread that does not hold it. A drawing's write after an edit's answer lets it go
        while it renders a model drawn apart from the graph, so the next edit is made meanwhile (*WritesAfterAnswer*)."""
        depth = 0
        while self.holds_turn:
            self._turns.release()
            depth += 1
        try:
            yield
        finally:
            for _ in range(depth):
                self._turns.acquire()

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

    def wait_past(self, position: int, seconds: float) -> None:
        """Return once the log's last position is past position: at once when it already is, as soon as this process
        appends a change, within a second when another process appends one to the file, else after seconds with none. A
        change this process appends answers it though the log, replaced by one at a lower position, is not past position,
        so the caller sees the log went back. A page holds one such call open, so an edit a chat makes shows in its
        Knowledge Graph at once (card ba34e08d0c61).
        The thread holds no lock and no interpreter while it waits, so the time counts as waiting (*ThreadWaits*)."""
        deadline = time.monotonic() + seconds
        while (left := deadline - time.monotonic()) > 0:
            with self._appended:
                appends = self._appends
            if self.last_position > position:
                return
            with THREAD_WAITS.waiting(), self._appended:
                if self._appends == appends:
                    self._appended.wait(min(_WAIT_CHECK_SECONDS, left))
                if self._appends != appends:
                    return

    def append(self, change: NodeChange) -> NodeChange:
        """Append change at the next position and keep it on disk before answering it at its position."""
        with self._lock:
            self._read()
            logged = change.at(self._last + 1)
            edit = self.edit_made_here
            if edit is None:
                self._written_line(logged.line)
            else:
                edit.changes.append(logged)
                self._edits[edit.id] = edit
                self._written_line(json.dumps({**json.loads(logged.line), **edit.named}, ensure_ascii=False))
            self._changes.append(logged)
            self._last = logged.position
            for appended in getattr(self._making, "appended", ()):
                appended.append(logged)
            with self._appended:
                self._appends += 1
                self._appended.notify_all()
            return logged

    @contextmanager
    def appended_here(self) -> Iterator[list[NodeChange]]:
        """The changes this thread appends while the block runs, for an edit of several changes, such as a member's
        rename and that of each override, to withdraw its own alone when a later one fails."""
        appended: list[NodeChange] = []
        before = getattr(self._making, "appended", ())
        self._making.appended = (*before, appended)
        try:
            yield appended
        finally:
            self._making.appended = before

    @contextmanager
    def appends_told(self, told: Callable[[NodeChange], None]) -> Iterator[None]:
        """Tell told each change this thread appends while the block runs, as it is appended, such as a batch that
        counts the nodes its edit makes from its first change on (``NodeBatch``)."""
        before = getattr(self._making, "appended", ())
        self._making.appended = (*before, _AppendsTold(told))
        try:
            yield
        finally:
            self._making.appended = before

    def withdraw(self, change: NodeChange) -> None:
        """Take change out of the log, which its edit refused, so no format waits on it and no synch replays it."""
        with self._lock:
            self._read()
            self._written_line(json.dumps({"withdrawn": change.position}))
            self._taken_out(change.position)
            self._withdrawn_here.append(change)
            for failures in self._failed.values():
                failures.pop(change.position, None)

    def _taken_out(self, position: int) -> None:
        self._changes = [each for each in self._changes if each.position != position]
        for edit in self._edits.values():
            edit.changes = [each for each in edit.changes if each.position != position]
        self._withdrawn.add(position)

    def is_withdrawn(self, change: NodeChange) -> bool:
        """Whether change was taken out of the log since, so no write still waiting for it is made."""
        return change.position in self._withdrawn or any(each is change for each in self._withdrawn_here)

    def after(self, position: int) -> list[NodeChange]:
        """Each change after position, in the order made."""
        with self._lock:
            self._read()
            return [change for change in self._changes if change.position > position]

    def path_since(self, path: str, position: int) -> str | None:
        """The path the node at path held when the log stood at position holds now (*ChangesSince* ``path_of``), asked
        of the changes that move a path alone, found once until the log changes: a synch asks it for every change
        waiting, and going over every change of the log for each took minutes over a few thousand (GitHub #249)."""
        with self._lock:
            self._read()
            kept = (len(self._changes), self._last)
            if self._moving is None or self._moving[0] != kept:
                self._moving = (kept, [change for change in self._changes if change.path_after(change.node_path) != change.node_path])
            moving = self._moving[1]
        return ChangesSince(moving[bisect_right(moving, position, key=lambda change: change.position):]).path_of(path)

    def former_paths(self, practice: str, path: str) -> list[str]:
        """Each path the node of practice at path now held before a rename or a move the log keeps, of it or of a node
        above it, the latest first (*FormerPaths*, read from the log once until it changes)."""
        return self.former_paths_now(practice).of(path)

    def former_paths_now(self, practice: str) -> FormerPaths:
        """The paths the nodes of practice held before the renames and moves the log keeps now, for a caller that asks
        them of many nodes at once, such as a drawing of the story map: each ask of ``former_paths`` looks at the log's
        file on disk, 3,706 looks and 6.9 s in one render of this repository's story map (card c03d9fe96bb4)."""
        with self._lock:
            self._read()
            kept = (len(self._changes), self._last)
            if self._former.get(practice, (None, None))[0] != kept:
                self._former[practice] = (kept, FormerPaths(self._changes, practice))
            return self._former[practice][1]

    def changes_since(self, position: int) -> ChangesSince:
        """The changes kept after position, read once, that bring each of many paths to where it stands: a drawing's
        cells read the log once, where each path part of each cell's key read it again, hundreds of reads for a 44-arrow
        class diagram (card 3ef1344c8d83)."""
        return ChangesSince(self.after(position))

    def wrote(self, written: FidelityFormat, position: int) -> None:
        """Record that a fidelity's format (written) has written the change at position: passed, or taken while an
        earlier change waits for another file, so neither is written twice and the earlier one still waits."""
        with self._lock:
            if not any(each.position < position for each in self.waiting_for(written)):
                self.passed(written, position)
                return
            self._cleared(written, lambda first: first == position)
            if self._held is not None:
                self._held.taking(written, position)
            else:
                self._places_kept([_taken_line(written.key, position)])
            self._taken.setdefault(written.key, set()).add(position)

    def left_waiting(self, written: FidelityFormat, missed: list[int]) -> None:
        """Leave a fidelity's format (written) waiting for the changes at missed, which a batch whose passes are held
        made and its file did not take (``HeldPasses.put_back``)."""
        with self._lock:
            self._held.put_back(written, missed)
            self._taken.get(written.key, set()).difference_update(missed)

    def holds(self, written: FidelityFormat, position: int) -> bool:
        """Whether a fidelity's format (written) holds the change at position, passed or taken."""
        return self.position_of(written) >= position or self.has_taken(written, position)

    def _cleared(self, written: FidelityFormat, is_over: Callable[[int], bool]) -> None:
        """Forget each failed write of written's format at a change of its practice that is over (is_over), but one written
        held already when another fidelity's write failed."""
        kept = {change.position: change for change in self._changes or []}
        failures = self._failed.get(written.format, {})
        for first in [first for first, each in failures.items() if is_over(first) and written.key not in each.held_by and (first not in kept or written.writes(kept[first]))]:
            del failures[first]

    def passed(self, written: FidelityFormat, position: int) -> None:
        """Record that a fidelity's format (written) has written every change up to position; one already past it, as
        one a synch replays an earlier change for, keeps its place."""
        with self._lock:
            self._read()
            self._cleared(written, lambda first: first <= position)
            self.passed_over(written, position)

    def passed_over(self, written: FidelityFormat, position: int) -> None:
        """Move a fidelity's format (written) to position, as ``passed`` does, for a fidelity that has the format
        switched off and wrote nothing, so each failed write of the format is still told."""
        with self._lock:
            self._read()
            if position <= self._positions.get(written.key, 0):
                return
            if self._held is not None:
                self._held.passing(written, position, self._positions.get(written.key, 0))
            else:
                self._places_kept([_position_line(written.key, position)])
            self._positions[written.key] = position

    def follows_after(self, written: FidelityFormat) -> int | None:
        """The position after which a fidelity's format (written) is owed every change: where the log stood as it was
        chosen with its files there already, or the log's start for one chosen before its files were; none for one the
        log never kept it for, which was not switched off since it kept up."""
        with self._lock:
            self._read()
            return self._follows_after.get(written.key)

    def follow_from_now(self, written: FidelityFormat) -> None:
        """Have a fidelity's format (written), chosen while its files are there already, start where the log stands now:
        its files are today's and need no earlier change. Every earlier change is passed with none written, and what
        failed there is told no more, unless another fidelity's format still waits for it. A format chosen on a log of
        4,184 changes was written every one from the first, into files that had long moved on (GitHub #249)."""
        with self._lock:
            self._read()
            self._taken.pop(written.key, None)
            self._positions[written.key] = self._follows_after[written.key] = self._last
            others = [key for key in self._positions if key != written.key and key.endswith(f"/{written.format}")]
            self._cleared(written, lambda first: all(self._holds_at(key, first) for key in others))
            self._places_kept([_position_line(written.key, self._last, self._last)])

    def keep_following(self, written: FidelityFormat) -> None:
        """Keep the place of a fidelity's format (written) as it is switched off: switched on again, it is owed each
        change made meanwhile."""
        with self._lock:
            at = self.position_of(written)
            self._positions[written.key] = at
            self._follows_after.setdefault(written.key, 0)
            self._places_kept([_position_line(written.key, at, self._follows_after[written.key])])

    def _holds_at(self, key: str, position: int) -> bool:
        """Whether the fidelity's format key names holds the change at position, passed or taken."""
        return self._positions.get(key, 0) >= position or position in self._taken.get(key, ())

    def took(self, written: FidelityFormat, position: int) -> None:
        """Record that a fidelity's format (written) holds the change at position already, though it waits for an
        earlier one: a batch wrote it in every file of that format's fidelity it writes, while another of those files
        refused an earlier change. A synch passes it rather than writing it twice."""
        with self._lock:
            self._read()
            self._places_kept([_taken_line(written.key, position)])
            self._taken.setdefault(written.key, set()).add(position)

    def has_taken(self, written: FidelityFormat, position: int) -> bool:
        """Whether a fidelity's format (written) holds the change at position already (``took``)."""
        with self._lock:
            self._read()
            return position in self._taken.get(written.key, set())

    def position_of(self, written: FidelityFormat) -> int:
        """The last position a fidelity's format (written) has written; one that wrote none since the log began is
        where its format stood in a log that kept one position for each format, else at the start of what the log
        holds."""
        with self._lock:
            self._read()
            return self._positions.get(written.key, self._positions.get(written.format, self._first_held - 1))

    def held_by(self, written: FidelityFormat) -> int:
        """How far a trim may drop changes for a fidelity's format (written): to the change before the first of its
        practice's it has not written; to the last position when it waits for none, so a format never holds another
        practice's changes in the log, which it never writes."""
        waiting = self.waiting_for(written)
        return waiting[0].position - 1 if waiting else self.last_position

    def waiting_for(self, written: FidelityFormat) -> list[NodeChange]:
        """Each change of its practice a fidelity's format (written) has neither passed nor taken, in the order made. The
        log's file is looked at once for all of them."""
        with self._lock:
            after = self.after(self.position_of(written))
            taken = self._taken.get(written.key, set())
            return [change for change in after if written.writes(change) and change.position not in taken]

    def behind(self, written: FidelityFormat) -> int:
        """How many changes of its practice a fidelity's format (written) has not written, with the drawings of it that
        still show an edit undone."""
        return len(self.waiting_for(written)) + len(self.undone_drawings(written))

    def state_of(self, written: FidelityFormat, active: bool) -> FormatState:
        """Where a fidelity's format (written) stands against the log, active for the fidelity or not."""
        return FormatState(written.format, active, self.behind(written), self.failure_of(written.format))

    def lowest_position_of(self, format: str) -> int:
        """The lowest position held by the fidelities that have written format: how far format has written the changes
        of every fidelity that has written it; the start of what the log holds when none has."""
        with self._lock:
            self._read()
            held = [at for key, at in self._positions.items() if key == format or key.endswith(f"/{format}")]
            return min(held, default=self._first_held - 1)

    @property
    def held_positions(self) -> list[int]:
        """Each position the log holds for a fidelity's format, which a trim keeps every change after, so a format a
        fidelity switched off catches up on every change it missed once it is switched on again; and the last one given
        when each drawing that still shows an edit undone was read, whose cells the changes after it move."""
        with self._lock:
            self._read()
            return [*self._positions.values(), *(int(each.before.get("at", 0)) for each in self._undone_drawings)]

    def failed(self, format: str, failure: str, file: Path, position: int, through: int | None = None) -> None:
        """Remember that a write of format failed on file, at the change at position, with what failed, until the format
        writes that change. A batch's failure covers each change of the batch, from position through `through`. A failure
        recorded again at a change one of the format's failures already covers, such as the first change of a batch,
        keeps the range it covered, so the batch's later changes are not told again."""
        with self._lock:
            failures = self._failed.setdefault(format, {})
            kept = next((each for each in failures.values() if each.covers(position)), None) if through is None else None
            held_by = frozenset(key for key in self._positions if key.endswith(f"/{format}") and self._holds_at(key, position))
            told = _Failure(failure, Path(file), position, position if through is None else through, held_by) if kept is None else replace(kept, said=failure, file=Path(file))
            failures[told.first] = told

    def failures_at(self, format: str) -> dict[int, Path]:
        """The file of each failed write of format not yet made good, by the first change it was told for."""
        with self._lock:
            return {first: each.file for first, each in sorted(self._failed.get(format, {}).items())}

    def failure_at(self, format: str, position: int) -> str:
        """What failed on format's failed write told for the change at position; empty when none was told there."""
        with self._lock:
            failed = self._failed.get(format, {}).get(position)
            return failed.said if failed is not None else ""

    def failure_of(self, format: str) -> str:
        """What failed on the earliest of format's failed writes; empty when none failed."""
        with self._lock:
            failures = self._failed.get(format)
            return failures[min(failures)].said if failures else ""

    def is_left_untold(self, written: FidelityFormat, change: NodeChange) -> bool:
        """Whether a fidelity's format (written) waits for change while no failed write of the format was told for it."""
        with self._lock:
            return any(each.position == change.position for each in self.waiting_for(written)) and not self.failure_covers(written.format, change.position)

    def failure_covers(self, format: str, position: int) -> bool:
        """Whether a failed write of format was told for the change at position: the change it failed at, or one of the
        changes of the batch it failed through."""
        with self._lock:
            return any(each.covers(position) for each in self._failed.get(format, {}).values())

    def trim_to(self, position: int) -> None:
        """Drop each change up to position, which every format and the saved graph hold, and keep the rest: the file
        read again first, since another cdd server may have appended to it, as one started in this one's place does
        while this one saves on its way out. A log kept in memory has no file to read again, and keeps what it holds.
        The lines of an edit not answered stay, whoever makes it, and those of one a file of which waits to be written, or a
        change of which a format has not written, with the changes it made; those of every other answered one go. The log is written
        beside itself and swapped in (*FileSwap*): emptied first, a server stopped meanwhile lost every change it held."""
        with self._lock, self._locked():
            if self._file is not None:
                self._changes, self._positions, self._follows_after, self._taken, self._last = None, {}, {}, {}, 0
            self._read()
            self._held_let_go()
            self._spent = 0
            kept = [change for change in self._changes if change.position > position]
            self._changes = kept
            if self._file is None:
                return
            made_by = {at: edit for edit in self._edits.values() for at in edit.positions}
            passed = [json.dumps({**json.loads(change.line), **edit.named, "passed_everywhere": True}, ensure_ascii=False) for edit in self._edits.values() for change in edit.changes if change.position <= position]
            lines = [json.dumps({"last": self._last}), *passed, *(self._line_of(change, made_by.get(change.position)) for change in kept), *(edit.line_of(write) for edit in self._edits.values() for write in edit.writes), *(line for edit in self._edits.values() for line in edit.lines_of_state), *self._lines_of_edits.lines, *(each.line for each in self._undone_drawings), *(_position_line(name, at, self._follows_after.get(name)) for name, at in self._positions.items()), *(_taken_line(name, at) for name, taken in self._taken.items() for at in sorted(taken) if at > position)]
            FileSwap(long_path(self._file)).write_through(lambda written: _on_disk_whole(written, "".join(f"{line}\n" for line in lines)))
            self._seen = self._on_disk()

    @staticmethod
    def _line_of(change: NodeChange, made_by: EditInLog | None) -> str:
        """The line of the log that keeps change, naming the edit that made it until it is answered."""
        return change.line if made_by is None else json.dumps({**json.loads(change.line), **made_by.named}, ensure_ascii=False)

    @property
    def _first_held(self) -> int:
        return self._changes[0].position if self._changes else self._last + 1

    def _written_line(self, line: str) -> None:
        self._written_lines([line])

    def _written_lines(self, lines: list[str]) -> None:
        """Append lines to the file, flushed and synced to disk once; nothing for no lines, or a log kept in memory. What a
        server stopped in the middle of a line left of it is cut off first: the next line joined it, and every read of the
        log then failed (*ChangeLogUnreadable*)."""
        if self._file is None or not lines:
            return
        with self._locked(), open(long_path(self._file), "a+b") as log:
            log.truncate(_end_of_last_line(log))
            log.write("".join(f"{line}\n" for line in lines).encode("utf-8"))
            log.flush()
            os.fsync(log.fileno())
        self._seen = self._on_disk()

    @contextmanager
    def _locked(self) -> Iterator[None]:
        """Hold the log's file for one write of it, waiting for another process that writes it; nothing for a log kept in
        memory."""
        if self._file is None:
            yield
            return
        with self._file_lock.held():
            yield

    def _read(self) -> None:
        """Read the file once, and again when it was deleted or replaced since this log last read or wrote it: what the
        log held then is gone with the file, failed writes and all, so no format is held behind on changes the file no
        longer keeps. A last line with no end is one a server was stopped in the middle of, whose edit was never answered,
        so it is left out. What an edit made on a thread of this process has done so far stays, though its formats' places
        are on disk only once it is answered."""
        on_disk = self._on_disk()
        if self._changes is not None:
            if on_disk == self._seen:
                return
            self._positions, self._follows_after, self._taken, self._last, self._failed = {}, {}, {}, 0, {}
        self._changes, self._withdrawn, self._seen, self._lines_of_edits = [], set(), on_disk, LinesOfEdits()
        self._undone_drawings = []
        here = {id: edit for id, edit in self._edits.items() if not edit.is_answered and edit.process == EditProcess.current()}
        self._edits = {}
        if self._seen is not None:
            self._lines_read()
            self._held_let_go()
        self._edits.update(here)
        for edit in here.values():
            for place in edit.places:
                self._take_said(json.loads(place))

    def _lines_read(self) -> None:
        """Take what each line of the log's file says."""
        try:
            with open(long_path(self._file), encoding="utf-8") as log:
                for number, line in enumerate(log, start=1):
                    if line.strip() and line.endswith("\n"):
                        self._take(line, number)
        except ChangeLogUnreadable:
            # Read again from the start next time, so the log is never held as the changes before the line it refused.
            self._changes, self._positions, self._follows_after, self._taken, self._last = None, {}, {}, {}, 0
            raise

    def _on_disk(self) -> tuple[int, int] | None:
        """The size and modification time of the log's file; none when the log keeps no file or its file is not there."""
        if self._file is None:
            return None
        try:
            found = os.stat(long_path(self._file))
        except FileNotFoundError:
            return None
        return found.st_size, found.st_mtime_ns

    def _take(self, line: str, number: int) -> None:
        try:
            self._take_said(json.loads(line))
        except (ValueError, KeyError, TypeError) as unreadable:
            read = max([self._last, *(change.position for change in self._changes or [])])
            raise ChangeLogUnreadable(self._file, number, read, str(unreadable)) from unreadable

    def _take_said(self, said: dict) -> None:
        if "lines_of" in said:
            self._lines_of_edits.take(said)
        elif "undone_on" in said:
            self._undone_drawings.append(DrawingUndone.from_line(said))
        elif "drawn_without_undone" in said:
            self._taken_drawn(str(said["drawn_without_undone"]))
        elif "edit" in said and "position" not in said:
            self._take_of_edit(said)
        elif "written" in said:
            self._taken_written(str(said["written"]), [str(edit) for edit in said["edits"]])
        elif "withdrawn" in said:
            self._taken_out(int(said["withdrawn"]))
        elif "last" in said:
            self._last = max(self._last, int(said["last"]))
        elif "took" in said:
            written = _fidelity_format_kept(said)
            if written is not None:
                self._taken.setdefault(written.key, set()).add(int(said["took"]))
        elif "fidelity" in said:
            written = _fidelity_format_kept(said)
            if written is not None:
                # A fidelity's format kept under its name before CDR 0006 and under its name now stands at the further.
                self._positions[written.key] = max(int(said["passed"]), self._positions.get(written.key, 0))
                if "follows_after" in said:
                    self._follows_after[written.key] = int(said["follows_after"])
        elif "format" in said:
            self._positions[str(said["format"])] = int(said["passed"])
        else:
            change = NodeChange.from_line(said)
            if "edit" in said:
                self._edits.setdefault(str(said["edit"]), EditInLog.from_named(said)).changes.append(change)
            if "passed_everywhere" not in said:
                self._changes.append(change)
            self._last = max(self._last, change.position)

    def _take_of_edit(self, said: dict) -> None:
        """Take a line about one edit: a write of a file it is about to make, a file of it that waits, what a later edit
        wrote in one, or that it was answered or taken back."""
        id = str(said["edit"])
        edit = self._edits.get(id)
        if "answered" in said:
            for place in said["answered"]:
                self._take_said(place)
            if edit is not None:
                edit.left = [str(key) for key in said.get("left", ())]
                edit.undoes = undone_said(said)
                self._settled(edit, said.get("counted", []))
                self._let_go_unless_held(edit)
        elif "taken_back" in said:
            self._let_go_of(id, [int(at) for at in said["taken_back"]])
        else:
            edit = self._edits.setdefault(id, EditInLog.from_named(said))
            if "waits" in said:
                edit.waits[str(said["waits"])] = str(said["why"])
            elif "later" in said:
                edit.later[str(said["later"])] = str(said["mark"])
            else:
                self._taken_write(edit, FileWrite.from_said(said))


def _on_disk_whole(written: TextIO, text: str) -> None:
    written.write(text)
    written.flush()
    os.fsync(written.fileno())


def _end_of_last_line(log: BinaryIO) -> int:
    """Where the last line of log that has an end ends: its length, but for one a server was stopped in the middle of."""
    end = log.seek(0, os.SEEK_END)
    while end:
        start = max(0, end - _LOOKED_BACK)
        log.seek(start)
        found = log.read(end - start).rfind(b"\n")
        if found >= 0:
            return start + found + 1
        end = start
    return 0
