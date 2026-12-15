"""Which of the files a validation report names are gone, looked for by their folders (#206, #222)."""
from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Callable, Protocol

from space.session.settled_stamps import RACY_NANOSECONDS



class Disk(Protocol):
    """What the folder stamps ask of the disk: a folder's modification time, and whether a file is there."""

    def stamp(self, folder: Path) -> int | None: ...

    def has(self, path: Path) -> bool: ...


class RealDisk:
    """The disk as the operating system answers: each question is one system call."""

    def stamp(self, folder: Path) -> int | None:
        """The folder's modification time in nanoseconds; none when it is not there."""
        try:
            return folder.stat().st_mtime_ns
        except (FileNotFoundError, NotADirectoryError):
            return None

    def has(self, path: Path) -> bool:
        return path.exists()


class SeenFolder:
    """What was seen in one folder at one stamp: each file looked for, and whether it was there."""

    def __init__(self, stamp: int, trusted: bool) -> None:
        self.stamp = stamp
        # Whether the folder had settled when it was looked into, so its stamp moves with the next deletion in it.
        self.trusted = trusted
        self.there: dict[str, bool] = {}


class FolderStamps:
    """*FolderStamps* answers which of the files a validation report names are gone, asking the disk once for each of
    their folders and looking for a file only in a folder whose modification time changed since it last looked, as a
    file deleted from a folder or added to it changes the folder's. Every system call a board read makes lets another
    thread take the cdd server's one interpreter, and on Windows the read waits a clock tick to take it back, so a read
    that looked for each of the 400 files a report names took ten seconds beside a graph read (#222). The process keeps
    one (``FOLDER_STAMPS``), since what it saw of a folder holds for every session that names a file there."""

    # How many folders are kept before all are let go of: folders of removed worktrees and closed sessions are freed so.
    _KEPT_FOLDERS = 4096

    def __init__(self, disk: Disk | None = None, clock: Callable[[], int] = time.time_ns) -> None:
        self._disk = disk or RealDisk()
        self._clock = clock
        self._seen: dict[Path, SeenFolder] = {}
        # Board reads run on several threads at once.
        self._lock = threading.Lock()

    def gone(self, root: Path, files: list[str]) -> list[str]:
        """The files of files, each a path from root, that are no longer there, in the order given."""
        by_folder: dict[Path, list[str]] = {}
        for file in files:
            by_folder.setdefault((root / file).parent, []).append(file)
        gone = {file for folder, named in by_folder.items() for file in self._gone_in(folder, root, named)}
        return [file for file in files if file in gone]

    def _gone_in(self, folder: Path, root: Path, named: list[str]) -> list[str]:
        """Those of named, files in folder, that are gone: each looked for again only when folder changed."""
        stamp = self._disk.stamp(folder)
        if stamp is None:
            with self._lock:
                self._seen.pop(folder, None)
            return named
        seen = self._seen_at(folder, stamp)
        with self._lock:
            unseen = [file for file in named if file not in seen.there]
        looked = {file: self._disk.has(root / file) for file in unseen}
        with self._lock:
            seen.there.update(looked)
            return [file for file in named if not seen.there[file]]

    def _seen_at(self, folder: Path, stamp: int) -> SeenFolder:
        """What was seen in folder while its stamp is still stamp and it had settled; else a new look at it."""
        with self._lock:
            seen = self._seen.get(folder)
            if seen is None or seen.stamp != stamp or not seen.trusted:
                if seen is None and len(self._seen) >= self._KEPT_FOLDERS:
                    self._seen = {}
                seen = self._seen[folder] = SeenFolder(stamp, self._clock() - stamp > RACY_NANOSECONDS)
            return seen


# What the board has seen of the folders of the files its reports name, in this process.
FOLDER_STAMPS = FolderStamps()
