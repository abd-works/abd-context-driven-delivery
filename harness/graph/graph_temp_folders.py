"""GraphTempFolders - the temp folders a graph's worker builds write in, each named for the process that made it, so a
later process removes the ones a process left behind when it ended without removing them (card 4f5abe036fca).

A graph keeps its workers' answers in a folder of its own, removed when the graph goes, and each worker build writes
its order in a folder of its own, removed when the build ends. A cdd server is stopped from outside on every restart,
so neither removal runs for the folders it held then: %TEMP% held 357 answers folders (17.4 GB) and 100 build folders
(7.7 GB), and a worker failed for want of disk space. Each folder's name now carries its process's id; the first folder
a process makes removes every folder whose process has ended, and every folder from before names were given that way
that nothing has written in for hours."""

from __future__ import annotations

import os
import shutil
import tempfile
import threading
import time
from pathlib import Path

from harness.process.left_behind_clearing import LEFT_BEHIND_CLEARING, RemovedFolder
from harness.process.process import RunningProcess

ANSWERS_PREFIX = "cdd-graph-answers-"
BUILD_PREFIX = "cdd-graph-build-"
_PREFIXES = (ANSWERS_PREFIX, BUILD_PREFIX)
# How long a folder that names no process must go unwritten before it counts as left behind: a server keeps writing
# answers in its folder while it builds, and one idle that long builds its next order from its graph again if the
# folder has gone.
_UNOWNED_UNTOUCHED_SECONDS = 6 * 60 * 60
# What joins the process's id to the random part of a folder's name; mkdtemp's random part never holds it.
_OWNER_MARK = "-"


class GraphTempFolders:
    """The temp folders of this process's graph builds, under root (the system's temp folder unless given), named for
    the process with pid (this one unless given)."""

    def __init__(self, root: Path | None = None, pid: int | None = None) -> None:
        self._root = Path(root) if root is not None else Path(tempfile.gettempdir())
        self._pid = pid if pid is not None else os.getpid()
        self._swept = False
        self._sweeping = threading.Lock()

    def made(self, prefix: str) -> Path:
        """A new folder named prefix, this process's id, then a random part, the folders left behind removed first."""
        self._swept_once()
        return Path(tempfile.mkdtemp(prefix=self._named(prefix), dir=self._root))

    def build_folder(self) -> tempfile.TemporaryDirectory:
        """A build's own folder, removed when the build ends, named for this process, the folders left behind removed
        first."""
        self._swept_once()
        return tempfile.TemporaryDirectory(prefix=self._named(BUILD_PREFIX), dir=self._root)

    def sweep(self) -> list[RemovedFolder]:
        """Remove each answers or build folder under root that a process left behind: one whose process has ended, or
        one that names no process and that nothing has written in for hours; answer the folders removed, each with the
        bytes it held, which a cdd server's start logs (*LeftBehindClearing*)."""
        with os.scandir(self._root) as entries:
            left = [Path(entry.path) for entry in entries
                    if entry.name.startswith(_PREFIXES) and entry.is_dir(follow_symlinks=False) and self._left_behind(entry)]
        return [removed for removed in (RemovedFolder.removed(folder, _removed) for folder in left) if removed is not None]

    def _swept_once(self) -> None:
        with self._sweeping:
            if self._swept:
                return
            self._swept = True
        self.sweep()

    def _named(self, prefix: str) -> str:
        return f"{prefix}{self._pid}{_OWNER_MARK}"

    def _left_behind(self, entry: os.DirEntry) -> bool:
        owner = self._owner(entry.name)
        if owner == self._pid:
            return False
        if owner is not None:
            return not RunningProcess(owner).alive
        try:
            return time.time() - entry.stat().st_mtime > _UNOWNED_UNTOUCHED_SECONDS
        except OSError:
            return False

    def _owner(self, name: str) -> int | None:
        """The id of the process a folder's name names; none for a name from before names carried one."""
        rest = next(name[len(prefix):] for prefix in _PREFIXES if name.startswith(prefix))
        pid, mark, _ = rest.partition(_OWNER_MARK)
        return int(pid) if mark and pid.isdigit() else None


def _removed(folder: Path) -> bool:
    shutil.rmtree(folder, ignore_errors=True)
    return not folder.exists()


GRAPH_TEMP_FOLDERS = GraphTempFolders()
# A cdd server's start sweeps again what processes left since this one's first folder, such as the server it replaced,
# which was still finishing its calls then (card eb3ecfb2cd64).
LEFT_BEHIND_CLEARING.clear_with(GRAPH_TEMP_FOLDERS.sweep)
