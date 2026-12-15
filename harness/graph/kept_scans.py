"""KeptScans. The files a scan of a graph's working copy found, kept from one refresh to the next, each file a refresh
names put in or taken out as it is made or gone, until a refresh names a folder."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING
from weakref import WeakKeyDictionary

from harness.graph.skipped_folders import CONTEXT_FOLDER, scanned_files, skips_folder

if TYPE_CHECKING:
    from harness.graph.graph import Graph
    from harness.graph.load_scope import LoadScope


class _Scan:
    """One scan's files under one folder, with the suffixes it kept and whether it entered each folder's ``.context``,
    and each file by its path from the folder, in the case and with the separators the system compares paths by."""

    def __init__(self, root: Path, suffixes: frozenset[str] | None, files: tuple[Path, ...], entering_context: bool = False) -> None:
        self.root = root
        self.suffixes = suffixes
        self.entering_context = entering_context
        self.files = files
        start = len(str(root))
        self._held = {os.path.normcase(str(file)[start:].lstrip("\\/")) for file in files}
        self._top = root.resolve()

    def named_again(self, scope: LoadScope) -> _Scan | None:
        """This scan with each file scope names under this folder that a scan would list put in when it is a file and
        taken out when it is gone, as a scan made again would list them: this scan itself when each is listed as it is.
        None when scope names a folder under this one, or names no path, as a whole read does: only a scan made again
        knows what such a folder holds. A file made in a folder no refresh names is not seen, as before; a file named
        is put in without walking the working copy's folders, a thousand file system calls on this repository, each
        waiting for the interpreter lock behind every busy call, so the first edit of a file just made took over the
        1 s an edit may take (card 9605c9412c55)."""
        if scope.named is None:
            return None
        made: list[Path] = []
        gone: set[str] = set()
        for path in scope.named:
            if self._top != path and self._top not in path.parents:
                continue
            if path.is_dir():
                return None
            relative = path.relative_to(self._top)
            if not self._lists(relative):
                continue
            held = os.path.normcase(str(relative))
            if path.is_file() and held not in self._held:
                made.append(self.root / relative)
            elif not path.is_file() and held in self._held:
                gone.add(held)
        if not made and not gone:
            return self
        return self._changed(made, gone)

    def _lists(self, relative: Path) -> bool:
        """Whether a scan of this folder would list a file at relative from it: in no folder a scan skips, but a
        ``.context`` when the scan enters them, with a suffix the scan keeps."""
        if any(skips_folder(part) and not (self.entering_context and part == CONTEXT_FOLDER) for part in relative.parts[:-1]):
            return False
        return self.suffixes is None or relative.suffix.lower() in self.suffixes

    def _changed(self, made: list[Path], gone: set[str]) -> _Scan:
        """This scan with the files made put in and those gone, by their paths from this folder, taken out, sorted as a
        scan sorts them."""
        start = len(str(self.root))
        kept = [file for file in self.files if os.path.normcase(str(file)[start:].lstrip("\\/")) not in gone]
        return _Scan(self.root, self.suffixes, tuple(sorted(kept + made)), self.entering_context)


class KeptScans:
    """The files each scan of a graph's working copy found, by its folder and the suffixes it keeps, as scanned_files
    lists them. A refresh names the files it changed, so the files a scan lists stay as they were but for the files each
    refresh names, put in when made and taken out when gone, until a refresh names a folder or the graph is read whole:
    the TDD overlay and the project's ways of reaching code each walked the repository's folders again on every refresh,
    about a tenth of a second of a one-file refresh (card 2f5349326f11), and again for each file just made, over a second
    on a busy server (card 9605c9412c55). A file made or deleted that no refresh names is not seen until a refresh names
    it or the graph is read whole, as no practice reads it either."""

    _BY_GRAPH: WeakKeyDictionary[Graph, KeptScans] = WeakKeyDictionary()

    def __init__(self) -> None:
        self._scans: dict[tuple[str, frozenset[str] | None, bool], _Scan] = {}

    @classmethod
    def of(cls, graph: Graph) -> KeptScans:
        kept = cls._BY_GRAPH.get(graph)
        if kept is None:
            kept = cls._BY_GRAPH[graph] = cls()
        return kept

    def files(self, scope: LoadScope, root: Path, suffixes: set[str] | None = None, entering_context: bool = False) -> tuple[Path, ...]:
        """Every file under root outside skipped folders, sorted, only suffixes when given, those in each folder's
        ``.context`` too with entering_context, as scanned_files lists them: the files the last scan of root listed, with
        each file scope, the read under way, names put in when made and taken out when gone (``_Scan.named_again``); a
        scan made again when scope names a folder or no path. The same tuple while the files stay as they were, so a
        caller may keep what it works out from it."""
        key = (os.path.normcase(str(root)), None if suffixes is None else frozenset(suffix.lower() for suffix in suffixes), entering_context)
        kept = self._scans.get(key)
        named_again = kept.named_again(scope) if kept is not None else None
        if named_again is None:
            named_again = _Scan(root, key[1], tuple(scanned_files(root, suffixes, entering_context)), entering_context)
        self._scans[key] = named_again
        return named_again.files
