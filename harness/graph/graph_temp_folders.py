"""GraphTempFolders - the temp folders a graph's worker builds write in, each named for the process that made it, so a
later process removes the ones a process left behind when it ended without removing them (card 4f5abe036fca).

A graph keeps its workers' answers in a folder of its own, removed when the graph goes, and each worker build writes
its order in a folder of its own, removed when the build ends. A cdd server is stopped from outside on every restart,
so neither removal runs for the folders it held then: %TEMP% held 357 answers folders (17.4 GB) and 100 build folders
(7.7 GB), and a worker failed for want of disk space. Each folder's name now carries its process's id; the first folder
a process makes removes every folder whose process has ended, and every folder from before names were given that way
that nothing has written in for hours.

A cdd server's start sweeps a minute after it starts, while the server it replaced may still be ending: it stopped at
once, but its folders stayed until the next restart, 840 MB of answers on a disk nearly full (card e16432afb63d). A
sweep that finds folders of other processes still running looks again a minute later, asking only whether those
processes still run, and sweeps once one has ended."""

from __future__ import annotations

import os
import shutil
import tempfile
import threading
import time
from collections.abc import Callable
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
# How long a sweep waits before it asks again whether the processes whose folders it kept still run: a cdd server a
# restart replaced ends within seconds of the new one's sweep, and asking costs one look at each of those processes.
LOOK_AGAIN_SECONDS = 60


def _running(pid: int) -> bool:
    return RunningProcess(pid).alive


def _after(seconds: float, look: Callable[[], None]) -> None:
    waiting = threading.Timer(seconds, look)
    waiting.daemon = True
    waiting.name = "cdd-graph-temp-folders-look-again"
    waiting.start()


class GraphTempFolders:
    """The temp folders of this process's graph builds, under root (the system's temp folder unless given), named for
    the process with pid (this one unless given). processes answers whether a process runs, by its id (the system's
    process table unless given), and later carries out a look after a wait (a timer thread unless given), so a spec
    gives its own of each."""

    def __init__(self, root: Path | None = None, pid: int | None = None, processes: Callable[[int], bool] = _running, later: Callable[[float, Callable[[], None]], None] = _after) -> None:
        self._root = Path(root) if root is not None else Path(tempfile.gettempdir())
        self._pid = pid if pid is not None else os.getpid()
        self._processes = processes
        self._later = later
        self._swept = False
        self._sweeping = threading.Lock()
        # The other processes whose folders the last sweep kept, since they still ran, and whether a look at them waits.
        self._still_running: set[int] = set()
        self._looking = False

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
        bytes it held, which a cdd server's start logs (*LeftBehindClearing*). When it kept the folders of other processes
        still running, it looks again later (``LOOK_AGAIN_SECONDS``) and sweeps once one of them has ended."""
        with os.scandir(self._root) as entries:
            ours = [entry for entry in entries if entry.name.startswith(_PREFIXES) and entry.is_dir(follow_symlinks=False)]
        left = [Path(entry.path) for entry in ours if self._left_behind(entry)]
        running = {owner for owner in (self._owner(entry.name) for entry in ours) if owner is not None and owner != self._pid and self._processes(owner)}
        removed = [removed for removed in (RemovedFolder.removed(folder, _removed) for folder in left) if removed is not None]
        with self._sweeping:
            self._still_running = running
        self._look_again_later()
        return removed

    def _look_again_later(self) -> None:
        """Have the processes whose folders the last sweep kept looked at again later, once however often it is asked."""
        with self._sweeping:
            if self._looking or not self._still_running:
                return
            self._looking = True
        self._later(LOOK_AGAIN_SECONDS, self._looked_again)

    def _looked_again(self) -> None:
        """Sweep when a process whose folders the last sweep kept has ended since, else look again later."""
        with self._sweeping:
            self._looking = False
            waited_for = set(self._still_running)
        if any(not self._processes(owner) for owner in waited_for):
            self.sweep()
            return
        self._look_again_later()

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
            return not self._processes(owner)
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
