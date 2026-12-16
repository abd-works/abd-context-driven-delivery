"""ViolationIdentity - what tells one violation from another, whichever folder its file is named from."""

from __future__ import annotations

import os
from pathlib import Path

from harness.graph.violation import UNKNOWN_LOCATION, Violation


class ViolationIdentity:
    """What tells one violation from another: its rule, the whole path of its file, the node it was found on named
    without its file, else its lines, and its message. A session working in a folder of its project reads one file two
    ways, the session's graph naming it from that folder (``kanban/ticket.py#Ticket.activate``) and a file read on its
    own from the project's root (``work/kanban/ticket.py#Ticket.activate``), so the node is compared without the file it
    names and the file by its whole path, or the panel, the file viewer and the report each count the same violation
    differently."""

    def __init__(self, violation: Violation, file: Path | None) -> None:
        self._violation = violation
        self._file = file

    @property
    def key(self) -> tuple:
        violation = self._violation
        if violation.node_id:
            return (violation.rule, self._file, node_within_file(violation.node_id, violation.location), violation.message)
        return (violation.rule, self._file, violation.line, violation.end_line, violation.message)


def node_within_file(node_id: str, file: str) -> str:
    """node_id, the id of a node that names file, without file: the part two reads naming the file from two folders
    agree on."""
    return node_id.replace(file, "") if file else node_id


class FileNamedFrom:
    """A file as a violation or an acceptance names it, from one of folders, the folders a session names files from
    (its own folder, then its project's root): two names are the same file when one folder joined to the first is
    another folder joined to the second. Asked of the names alone, never of the disk, so a file deleted since is still
    told apart."""

    def __init__(self, folders: list[Path]) -> None:
        self._folders = [Path(folder) for folder in folders]

    def same_file(self, named: str, other: str) -> bool:
        if named == other:
            return True
        if not named or not other or UNKNOWN_LOCATION in (named, other):
            return False
        return bool(self._whole(named) & self._whole(other))

    def _whole(self, named: str) -> set[str]:
        return {os.path.normcase(os.path.normpath(folder / named)) for folder in self._folders}
