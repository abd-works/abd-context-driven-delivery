"""GraphChanges - what a page following a session's graph is told of the node edits made since it last read it."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from harness.graph.change_log import ChangeLog
from harness.installation.data_class import data_fields
from space.session.files.file_manager import FileText


@data_fields
@dataclass(frozen=True)
class ChangedNode:
    """One node an edit changed: its practice, the path it had before the edit, and the path it has after it, the same
    for an edit that left it where it was, another for a rename or a move, none once the edit removed it; and each file
    the edit wrote it in, one for each format that holds it. A page reads again the entries of its tree those paths sit
    in, and a file it shows whole that the edit wrote (card 17d7688e8ff0)."""

    practice: str
    path: str
    path_after: str | None
    files: list[str]


@data_fields
@dataclass(frozen=True)
class GraphChanges:
    """The change log's last position, which the page waits past next, and each node changed after the position the page
    asked about, in the order the edits were made. A position past the one asked about with no node changed means the
    log no longer holds those edits, so the page reads its trees whole again. files_changed names each file the page
    shows whole whose content is no longer the version it read, such as one a chat's editor or the person's wrote
    outside the node tools, which the change log never names."""

    position: int
    changed: list[ChangedNode]
    files_changed: list[str] = field(default_factory=list)

    @classmethod
    def of(cls, changes: ChangeLog, position: int, files_changed: list[str] | None = None) -> GraphChanges:
        """The changes changes keeps after position, with the files shown whole found changed; with a position below 0,
        as a page asks before it waits, the last position alone."""
        last = changes.last_position
        if position < 0:
            return cls(last, [])
        return cls(last, [ChangedNode(change.practice, change.node_path, change.path_after(change.node_path), list(dict.fromkeys([change.file, *change.held_in.values()]))) for change in changes.after(position)], list(files_changed or []))


class FilesShownWhole:
    """The files a page shows whole, each named from the project with the version of its content the page read
    (``FileText.version``), looked at while the page waits for its graph's edits: a file written outside the node tools,
    by a chat's editor or the person's, never reaches the change log, so the page learns of it only here (card
    b4ff53a63098). A file at another version than the page's that the session's graph holds as it is on disk was
    written by the graph's own tools, or taken in by a read of the graph, and the change log tells the page of those
    edits; so only a file the graph does not hold as it is is named, as a hand edit the graph has not read yet. The Story
    UI draws a node edit without reading its story map's file again, so the version it read goes stale with the first
    edit, and naming every such file had it read its whole map again for each edit (card d0f0765cf550). Nothing is
    named while an edit of the graph is under way, since its write may stand on disk before the graph holds it; the next
    look names it. The first look reads each file whole, to compare its version with the page's; each look after
    compares its modification time and size first, and reads again only a file whose time or size moved, so a page that
    waits on a large file costs a look at the disk a second, not a read and a hash of the whole file."""

    def __init__(self, versions: dict[str, str], read: Callable[[str], FileText], modified: Callable[[str], tuple[int, int] | None],
                 held_as_is: Callable[[str], bool], editing: Callable[[], bool]) -> None:
        self._versions = dict(versions)
        self._read = read
        self._modified = modified
        # Whether the session's graph holds a file as it is on disk, and whether an edit of the graph is under way.
        self._held_as_is = held_as_is
        self._editing = editing
        # Each file's modification time and size when it was last read and found the version the page read, or written
        # by the graph's tools.
        self._unchanged_at: dict[str, tuple[int, int] | None] = {}

    def changed(self) -> list[str]:
        """Each file whose content is not the version the page read and that the graph does not hold as it is, a file
        gone since among them; none while an edit of the graph is under way."""
        if self._editing():
            return []
        return [file for file, version in self._versions.items() if self._is_changed(file, version)]

    def _is_changed(self, file: str, version: str) -> bool:
        # Taken before the read, so a write between the two is read now or seen as a move at the next look.
        modified = self._modified(file)
        if file in self._unchanged_at and self._unchanged_at[file] == modified:
            return False
        read = self._read(file)
        if read.version != version and not (read.exists and self._held_as_is(file)):
            return True
        self._unchanged_at[file] = modified
        return False
