"""KeptScans. The files a scan of a graph's working copy found, kept from one refresh to the next while each refresh names
only files the scan already holds or never held."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING
from weakref import WeakKeyDictionary

from harness.graph.skipped_folders import scanned_files, skips_folder

if TYPE_CHECKING:
    from harness.graph.graph import Graph
    from harness.graph.load_scope import LoadScope


class _Scan:
    """One scan's files under one folder, with the suffixes it kept, and each file by its path from the folder, in the
    case and with the separators the system compares paths by."""

    def __init__(self, root: Path, suffixes: frozenset[str] | None, files: tuple[Path, ...]) -> None:
        self.root = root
        self.suffixes = suffixes
        self.files = files
        start = len(str(root))
        self._held = {os.path.normcase(str(file)[start:].lstrip("\\/")) for file in files}
        self._top = root.resolve()

    def holds_as_named(self, scope: LoadScope) -> bool:
        """Whether each path scope names that a scan of this folder would list is listed here when it is a file and not
        listed when it is gone, and scope names no folder under this one: then a scan again lists what this one did,
        as far as the refresh knows of the working copy. Never for a whole read, which names no path."""
        if scope.named is None:
            return False
        for path in scope.named:
            if self._top != path and self._top not in path.parents:
                continue
            relative = path.relative_to(self._top)
            if path.is_dir():
                return False
            if any(skips_folder(part) for part in relative.parts[:-1]):
                continue
            if self.suffixes is not None and path.suffix.lower() not in self.suffixes:
                continue
            if path.is_file() != (os.path.normcase(str(relative)) in self._held):
                return False
        return True


class KeptScans:
    """The files each scan of a graph's working copy found, by its folder and the suffixes it keeps, as scanned_files
    lists them. A refresh names the files it changed, so the files a scan lists stay as they were while each refresh names
    only files the scan already lists that are still there, files it does not list that are still not there, and no
    folder: the TDD overlay and the project's ways of reaching code each walked the repository's folders again on every
    refresh, about a tenth of a second of a one-file refresh (card 2f5349326f11). A file made or deleted that no refresh
    names is not seen until a refresh names it or the graph is read whole, as no practice reads it either."""

    _BY_GRAPH: WeakKeyDictionary[Graph, KeptScans] = WeakKeyDictionary()

    def __init__(self) -> None:
        self._scans: dict[tuple[str, frozenset[str] | None], _Scan] = {}

    @classmethod
    def of(cls, graph: Graph) -> KeptScans:
        kept = cls._BY_GRAPH.get(graph)
        if kept is None:
            kept = cls._BY_GRAPH[graph] = cls()
        return kept

    def files(self, scope: LoadScope, root: Path, suffixes: set[str] | None = None) -> tuple[Path, ...]:
        """Every file under root outside skipped folders, sorted, only suffixes when given, as scanned_files lists them:
        the files the last scan of root listed when scope, the read under way, names only files that scan holds as they
        are (``_Scan.holds_as_named``); else a scan made again. The same tuple while the files stay as they were, so a
        caller may keep what it works out from it."""
        key = (os.path.normcase(str(root)), None if suffixes is None else frozenset(suffix.lower() for suffix in suffixes))
        kept = self._scans.get(key)
        if kept is not None and kept.holds_as_named(scope):
            return kept.files
        scan = self._scans[key] = _Scan(root, key[1], tuple(scanned_files(root, suffixes)))
        return scan.files
