"""Each folder as it was named, resolved, kept while it still leads to the same folder on disk."""

from __future__ import annotations

import threading
from pathlib import Path


class ResolvedFolders:
    """Each folder as it was named, resolved, as the sessions are held: a board read asks for every session's record
    folder, and resolving a path asks the disk for each of its parts, where telling whether the folder named is still
    the one resolved asks it once. A folder not there yet, removed, or reached through a link turned elsewhere since is
    resolved again, so a name never keeps the folder it led to before."""

    # How many names are kept before all are let go of: a server asked for folders by many names keeps no more.
    _KEPT_NAMES = 4096

    def __init__(self) -> None:
        # Each folder as named: which folder on disk it led to (its device and file number), and that folder resolved.
        self._resolved: dict[Path, tuple[tuple[int, int], Path]] = {}
        self._lock = threading.Lock()

    def of(self, folder: Path) -> Path:
        """folder resolved, the folder it leads to now. A relative name leads somewhere else from another working
        folder, so it is resolved each time and never kept."""
        if not folder.is_absolute():
            return folder.resolve()
        try:
            status = folder.stat()
        except OSError:
            # Not there yet, or gone: its folder resolved, which is kept, with its name, which no link can turn while
            # nothing of that name is there; at the top of the drive, resolved as named.
            if folder.parent == folder:
                return folder.resolve()
            # A ".." named under a folder not there leads to the resolved parent's own parent, as resolving does.
            parent = self.of(folder.parent)
            return parent.parent if folder.name == ".." else parent / folder.name
        if not status.st_ino:
            # A file system that gives no file numbers cannot tell one folder from another: nothing is kept.
            return folder.resolve()
        reached = (status.st_dev, status.st_ino)
        with self._lock:
            kept = self._resolved.get(folder)
        if kept is not None and kept[0] == reached:
            return kept[1]
        resolved = folder.resolve()
        with self._lock:
            if len(self._resolved) >= self._KEPT_NAMES:
                self._resolved = {}
            self._resolved[folder] = (reached, resolved)
        return resolved


# The folders resolved in this process: a folder leads to the same place for every session and checkout that names it.
RESOLVED_FOLDERS = ResolvedFolders()
