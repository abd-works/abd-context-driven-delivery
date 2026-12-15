"""FilesSinceCheck. The files of a working copy that changed since a whole check read it, so a result that depends on
another file than its node's own is never shown as current once one changed."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.graph_manifest import content_hash
from harness.graph.graph_sources import GraphSources

if TYPE_CHECKING:
    from harness.graph.graph import Graph
    from harness.graph.graph_manifest import FileKey
    from harness.guidance.guidance import PracticeGuidance

# A changed file by its path from the project, with what it holds now; nothing for one that is gone.
FileNow = tuple[str, str]


class FilesSinceCheck:
    """The files that changed, came or went since the check whose file key the last look compared them with. A look lists
    every file the graph reads and takes one stat of each, and hashes only one whose size or time is another than the
    key keeps, once for each time it is written: a checkout of a branch gives a thousand files a new time and the same
    content."""

    def __init__(self, names: Graph) -> None:
        self._names = names
        self._found: frozenset[FileNow] = frozenset()
        # Those of them each practice's rules read, by its key, worked out once a look.
        self._read_by: dict[str, frozenset[FileNow]] = {}
        # The hash of a file as a size and time had it.
        self._hashes: dict[tuple[str, int, int], str] = {}

    def look(self, key: FileKey | None) -> None:
        """Compare the working copy with key; no file changed while no check keeps one."""
        found = frozenset() if key is None else frozenset(self._changed(key))
        if found != self._found:
            self._found, self._read_by = found, {}

    def of(self, practice: PracticeGuidance) -> frozenset[FileNow]:
        """Those a rule of practice that looks at the whole working copy reads: the files of each practice its nodes are
        linked with (``PracticeReading.linked_with``)."""
        if not self._found:
            return self._found
        if practice.key not in self._read_by:
            opened, reads = self._names.practices.opened, self._names.reads
            linked = [opened[key] for key in practice.reading.linked_with if key in opened]
            folder = Path(self._names.folder)
            self._read_by[practice.key] = frozenset(each for each in self._found if any(reads.files_not_read.is_read_by(one, folder / each[0]) for one in linked))
        return self._read_by[practice.key]

    def _changed(self, key: FileKey) -> list[FileNow]:
        """Each file the graph lists, and each the check read, that holds another content than the check read, or none.
        A file the check read that the graph does not list is gone only when it is gone from disk: the check makes its
        practices anew, without the session, so it reads folders the session leaves out, such as each module's drawings
        beside the story map's folder (card b87917ef2e1a)."""
        folder = Path(self._names.folder)
        prefix = f"{folder.as_posix()}/"
        listed = {file.as_posix().removeprefix(prefix): file for file in GraphSources(self._names).files}
        unlisted = {name: folder / name for name in key.names if name not in listed}
        found = []
        for name, file in {**listed, **unlisted}.items():
            kept = key.state_of(name)
            try:
                stat = os.stat(file)
                if kept is not None and (stat.st_size, stat.st_mtime_ns) == (kept.size, kept.mtime_ns):
                    continue
                now = self._hash_of(name, file, stat)
            except OSError:
                # Gone, or held by another program, since it was listed.
                now = ""
            if kept is None or kept.content_hash != now:
                found.append((name, now))
        return found

    def _hash_of(self, name: str, file: Path, stat: os.stat_result) -> str:
        as_written = (name, stat.st_size, stat.st_mtime_ns)
        if as_written not in self._hashes:
            self._hashes[as_written] = content_hash(file)
        return self._hashes[as_written]
