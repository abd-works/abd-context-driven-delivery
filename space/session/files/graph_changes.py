"""GraphChanges - what a page following a session's graph is told of the node edits made since it last read it."""

from __future__ import annotations

from dataclasses import dataclass

from harness.graph.change_log import ChangeLog
from harness.installation.data_class import data_fields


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
    log no longer holds those edits, so the page reads its trees whole again."""

    position: int
    changed: list[ChangedNode]

    @classmethod
    def of(cls, changes: ChangeLog, position: int) -> GraphChanges:
        """The changes changes keeps after position; with a position below 0, as a page asks before it waits, the last
        position alone."""
        last = changes.last_position
        if position < 0:
            return cls(last, [])
        return cls(last, [ChangedNode(change.practice, change.node_path, change.path_after(change.node_path), list(dict.fromkeys([change.file, *change.held_in.values()]))) for change in changes.after(position)])
