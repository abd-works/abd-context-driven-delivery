"""LoadScope. The folder one load or refresh of a graph reads, and the files it is limited to."""

from __future__ import annotations

import os
from collections.abc import Iterable
from functools import cached_property
from pathlib import Path

from harness.graph.skipped_folders import SKIPPED_FOLDERS, scanned_files
from harness.process.whole_path import whole_path

# A refresh reads files a practice keeps in `.context` (model documents, bounded contexts, story maps); every other
# skipped folder, such as a session's reports in `.sessions`, holds nothing a practice reads.
_REFRESH_SKIPPED_FOLDERS = SKIPPED_FOLDERS - {".context"}


def lies_under(path: Path, folders: Iterable[Path]) -> bool:
    """Whether path is one of folders or lies under one; every path does when there are none."""
    return bool(those_under([path], folders))


def those_under(paths: Iterable[Path], folders: Iterable[Path]) -> list[Path]:
    """Those of paths that are one of folders, each absolute, or lie under one; each of them when there are none. Told by
    the names alone: a path's parents are each a path built again at every question, which for a project of 3,000 files,
    asked a dozen times by one edit, took longer than the edit."""
    named = tuple(_as_folder(folder) for folder in folders)
    return [path for path in paths if not named or _as_folder(path).startswith(named)]


def _as_folder(path: Path) -> str:
    """The name of path as a folder, its separator last, so `shop` holds no `shopping`, and in lower case on Windows,
    where two paths that differ only in case are one, as two paths compare."""
    name = str(path).lower() if os.name == "nt" else str(path)
    return name.rstrip(os.sep) + os.sep


class LoadScope:
    """The folder one load or refresh reads, and the files it is limited to: every source file under the folder for a
    load of the whole working copy, or only the files a call names, for a load of the files being edited or a refresh.
    Each call that reads makes its own, and the graph keeps the scope of the read it last made (``graph.scope``), which
    the practices' readers ask while they read: which source files to read, which of them were edited, and the folders
    holding those. A refresh names a file that is gone so that its nodes drop, and a folder so that the nodes of every
    file no longer under it drop; only the files still there are read."""

    def __init__(self, folder: Path | None, named: Iterable[Path] | None = None, over_whole: bool = False, under: Iterable[Path] = ()) -> None:
        self.folder = folder
        # The folders a whole read scans in place of the folder, for a practice its session names folders for; none
        # when it scans the whole folder.
        self.under = list(under)
        # Whether the read stands on a graph of the whole working copy: a load of it, or a refresh of named files in it.
        # A load of named files alone (`graph.load_files`) does not, so links across practices cannot be judged there.
        self.over_whole = named is None or over_whole
        # Every file the call names, gone or not; none when the whole folder is read.
        self.named = None if named is None else sorted(set(named))
        # The named files that are there to read.
        self.edited_files = None if self.named is None else [path for path in self.named if path.is_file()]

    @cached_property
    def whole_folder(self) -> Path | None:
        """The folder from the drive, its links followed (``whole_path``), asked of the disk once for the scope: the
        change log names every file an edit reads or writes from it, and asking for each took 0.1 s of the rename of the
        class with the most arrows, 480 asks (card 80a52d31028f)."""
        return whole_path(self.folder) if self.folder is not None else None

    @classmethod
    def of_paths(cls, folder: Path, paths: Iterable[str], skipped: frozenset[str] = frozenset()) -> LoadScope:
        """The files at paths under folder, each absolute or from folder: a folder stands for the source files under
        it, those in each ``.context`` below it too, where a practice keeps the files the top of its hierarchy is read
        from (story maps, module cards, model documents), and a path outside folder, or inside a folder named in skipped,
        is left out. Named folder itself, the scope stands on the whole working copy (``over_whole``), as a whole read
        did, so links across practices are judged."""
        root = whole_path(folder)
        named: list[Path] = []
        whole = False
        for item in paths or []:
            path = whole_path(Path(item) if Path(item).is_absolute() else folder / item)
            if path != root and root not in path.parents:
                continue
            if skipped.intersection(path.relative_to(root).parts):
                continue
            whole = whole or path == root
            # A folder is named as well as its files, so a refresh drops the nodes of a file no longer under it.
            named.append(path)
            if path.is_dir():
                named.extend(whole_path(file) for file in scanned_files(path, entering_context=True))
        return cls(folder, named, over_whole=whole)

    def refreshing(self, paths: Iterable[str]) -> LoadScope:
        """The scope a refresh of paths reads in this scope's folder: the files at paths, outside the folders no practice
        reads; none of them when no folder is loaded."""
        if self.folder is None:
            return LoadScope(None, [])
        refreshed = self.of_paths(self.folder, paths, _REFRESH_SKIPPED_FOLDERS)
        return LoadScope(refreshed.folder, refreshed.named, over_whole=self.over_whole)

    def also_naming(self, files: Iterable[Path]) -> LoadScope:
        """This scope naming files as well: the files a practice reads together with the ones a refresh names."""
        return LoadScope(self.folder, [*(self.named or []), *files], over_whole=self.over_whole)

    def within(self, folders: list[Path]) -> LoadScope:
        """This scope as a practice that reads only under folders reads it, each absolute: a whole read scans those
        folders in place of the whole folder, and a read of named files takes only those under them. This scope itself
        when folders is empty."""
        if not folders:
            return self
        inside = None if self.named is None else [path for path in self.named if lies_under(path, folders)]
        return LoadScope(self.folder, inside, over_whole=self.over_whole, under=folders)

    def source_files(self, root: Path, suffixes: set[str]) -> list[Path]:
        """The files with these suffixes under root, or under the folders the scope keeps to; only the edited ones when
        the scope names files."""
        if self.edited_files is None:
            return sorted({path for folder in self.roots(root) for path in scanned_files(folder, suffixes)})
        return [path for path in self.edited_files if path.suffix.lower() in suffixes]

    def roots(self, root: Path) -> list[Path]:
        """The folders a whole read under root walks: root itself, when the scope keeps to no folder or to root or a
        folder above it, else each folder the scope keeps to that lies under root, leaving out one inside another, so no
        file is walked twice."""
        top = whole_path(root)
        if lies_under(top, self.under):
            return [root]
        inside = [folder for folder in self.under if lies_under(folder, [top])]
        return [folder for folder in inside if not any(other in folder.parents for other in inside)]

    @property
    def folders(self) -> list[Path] | None:
        """The folders holding the files named, below the loaded folder, that are still there: a folder whose file a
        refresh names gone is read again too, so what it says of its files is what a fresh read says. None when the
        whole folder is read."""
        if self.named is None or self.folder is None:
            return None
        folder = whole_path(self.folder)
        return sorted({parent for path in self.named for parent in path.parents if parent != folder and folder in parent.parents and parent.is_dir()})
