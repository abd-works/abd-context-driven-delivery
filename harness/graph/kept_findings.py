"""KeptFindings. What the whole checks of a working copy found in each file, kept in a small file beside the graph they
read, so a graph opened by names shows it again after a restart of the server."""

from __future__ import annotations

import hashlib
import json
import logging
import os
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterable, NamedTuple

from harness.graph.file_lines import long_path
from harness.graph.graph_manifest import FileKey, FileState, content_hash
from harness.graph.uses_around import FileUses
from harness.graph.violation import Violation
from harness.installation.data_class import data_of
from harness.process.file_swap import FileSwap

if TYPE_CHECKING:
    from harness.graph.graph import Node

_LOG = logging.getLogger(__name__)

FINDINGS_FILE_NAME = "found.jsonl"
# The shape of the file; one of another shape is left unread.
_VERSION = 3


class FileFindings(NamedTuple):
    """What the rules of one practice found in one file, or in a folder a node stands for, such as a module's: the file as
    it was read then, whether the practice read any node from it, whether a rule is broken in one, and, as JSON, the ids
    of the nodes that passed and every violation of the others. The JSON is read only for a file that is opened. An
    older one is of a check before the last, kept since the last left a rule of the file to run again, and read while
    other files held something else. uses says what else the findings stand on (*FileUses*)."""

    state: FileState
    has_nodes: bool
    is_broken: bool
    found: str
    is_older: bool = False
    uses: FileUses = FileUses()

    @classmethod
    def of(cls, state: FileState, nodes: list[Node], has_nodes: bool = True, uses: FileUses = FileUses()) -> FileFindings:
        broken = [node for node in nodes if node.violations]
        found = {"passed": [node.node_id for node in nodes if not node.violations], "violations": [data_of(violation) for node in broken for violation in node.violations]}
        return cls(state, has_nodes, bool(broken), json.dumps(found), uses=uses)

    def line(self, practice: str, file: str, is_older: bool) -> str:
        """The line that keeps it in the file, for practice and file, its path from the project."""
        return json.dumps([practice, file, self.state.record, self.has_nodes, self.is_broken, is_older, self.uses.record]) + "\t" + self.found

    @property
    def by_node(self) -> dict[str, list[Violation]]:
        """The violations of each node the rules ran on, by its id: none for one that passed. No node for findings that
        cannot be read, so each is not checked."""
        try:
            found = json.loads(self.found)
        except ValueError:
            return {}
        by_node: dict[str, list[Violation]] = {node_id: [] for node_id in found["passed"]}
        for sent in found["violations"]:
            violation = Violation.from_data(sent)
            by_node.setdefault(violation.node_id, []).append(violation)
        return by_node

    def stands(self, path: Path) -> bool:
        """Whether the file at path, or the folder, is as the check read it."""
        try:
            if long_path(path).is_dir():
                return folder_state(path).content_hash == self.state.content_hash
            stat = long_path(path).stat()
            return (stat.st_size, stat.st_mtime_ns) == (self.state.size, self.state.mtime_ns) or content_hash(path) == self.state.content_hash
        except OSError:
            return False


def folder_state(folder: Path) -> FileState:
    """A folder as the files directly in it say: the name, size and time of each, since a node standing for a folder is
    judged by them and a folder has no content of its own to hash."""
    with os.scandir(long_path(folder)) as held:
        files = sorted((each.name, each.stat().st_size, each.stat().st_mtime_ns) for each in held if each.is_file())
    return FileState(0, 0, hashlib.blake2b(repr(files).encode("utf-8"), digest_size=16).hexdigest())


class KeptFindings:
    """The findings kept in the file at path, by practice and by the file's path from the project. made_by answers,
    for each practice, what its rules are made by (*RulesOfPractice*) and the overlays applied: findings other rules made are no
    answer, so they are left out, while those of every other practice stand. A file that is gone, of another shape, or
    cut short keeps none, or those before where it was cut, and says why in the log: the files it says nothing of are
    then not checked, as before any check."""

    def __init__(self, path: Path, project: Path, made_by: Callable[[], dict[str, str]]) -> None:
        self._path = path
        self._project = project
        self._made_by = made_by
        # Every file the last check read, as it read it; none when nothing is kept.
        self.files: FileKey | None = None
        self._held = self._read()

    def of(self, practice: str, file: str) -> FileFindings | None:
        return self._held.get(practice, {}).get(file)

    def all_of(self, practice: str) -> dict[str, FileFindings]:
        return dict(self._held.get(practice, {}))

    def clear(self) -> None:
        """Hold nothing any more, as once a check of this process judged every file (``drop``)."""
        self._held.clear()

    def drop(self, practice: str, files: Iterable[str]) -> None:
        """Hold nothing of files any more, which a check of this process judged; the file on disk keeps them until the next
        ``write``."""
        held = self._held.get(practice, {})
        for file in files:
            held.pop(file, None)

    def write(self, judged: dict[str, dict[str, FileFindings]], files: FileKey) -> None:
        """Keep judged, by practice and file, and files, every one the check read, with what is held of every other file,
        for the next server."""
        made_by = self._made_by()
        is_same = self.files is not None and files.holds_same_as(self.files)
        lines = [json.dumps({"version": _VERSION, "rules": made_by, "files": files.record})]
        for practice in made_by:
            held = {file: each._replace(is_older=each.is_older or not is_same) for file, each in self._held.get(practice, {}).items()}
            for file, each in {**held, **judged.get(practice, {})}.items():
                lines.append(each.line(practice, file, each.is_older))
        try:
            FileSwap(self._path).write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
        except OSError as refused:
            _LOG.warning("what the whole check found is kept in this server alone: %s", refused)

    def add(self, judged: dict[str, dict[str, FileFindings]], files: FileKey) -> None:
        """Add judged, what a check that named files found in them, by practice and file, to the end of the file kept,
        so a server killed before it stops keeps it: a read takes the last line of each file. A file not written yet is
        started with the line that says which rules made what it keeps, and files, every one the check has read."""
        lines = [each.line(practice, file, False) for practice, files in judged.items() for file, each in files.items()]
        if not lines:
            return
        if not self._path.is_file():
            self.files = files
            lines.insert(0, json.dumps({"version": _VERSION, "rules": self._made_by(), "files": files.record}))
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._path, "a", encoding="utf-8") as kept:
                kept.write("\n".join(lines) + "\n")
        except OSError as refused:
            _LOG.warning("what a check of named files found is kept in this server alone: %s", refused)

    def _read(self) -> dict[str, dict[str, FileFindings]]:
        held: dict[str, dict[str, FileFindings]] = {}
        try:
            with open(self._path, encoding="utf-8") as kept:
                written = json.loads(next(kept, "{}"))
                if written.get("version") != _VERSION:
                    return held
                self.files = FileKey.from_record(self._project, written["files"])
                stands = {practice for practice, rules in self._made_by().items() if written["rules"].get(practice) == rules}
                # Each file as the last check that judged it read it, since the checks after the first add lines only.
                states = dict(written["files"]["files"])
                for line in kept:
                    said, _, found = line.rstrip("\n").partition("\t")
                    practice, file, state, has_nodes, is_broken, is_older, uses = json.loads(said)
                    if not found.endswith("}"):
                        raise ValueError(f"it is cut short at what was found in {file}")
                    states[file] = state
                    if practice in stands:
                        held.setdefault(practice, {})[file] = FileFindings(FileState.from_record(state), has_nodes, is_broken, found, is_older, FileUses.from_record(uses))
                self.files = FileKey.from_record(self._project, {**written["files"], "files": states})
        except FileNotFoundError:
            return held
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as unreadable:
            _LOG.warning("%s cannot be read whole, so the files it says nothing of are not checked: %s", self._path, unreadable)
        return held
