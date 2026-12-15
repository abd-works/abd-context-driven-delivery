"""Removes the temporary folders a spec process made once that process ends, however it ends.

A spec process removes its throwaway projects as it closes them, and the cdd home of its run at exit, but a process
killed early runs none of that, and a project a spec never closed stays until the process is gone: about 1,500 cdd-p-*
folders were left in %TEMP% in one day (card 495ea92c53cf). So the first folder a process holds starts a reaper, a
process of its own that outlives it: it reads each folder's path from a pipe the spec process holds open, and when the
pipe closes, which the system does however the process ended, it removes every folder still there.

This file runs as a script by its path, not as a module of the ``space`` package, so the reaper starts with the
standard library alone and none of the package's imports."""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import IO

# The start of the name of every folder a spec makes for itself through SPEC_FOLDERS (spec_folders.py), before the
# prefix the spec gives it.
SPEC_FOLDER_PREFIX = "cdd-s-"

# The names of the folders a reaper removes: those spec_support makes (throwaway_project.py, spec_folders.py). A path of
# any other name is never removed, so a reaper handed a wrong path cannot touch anything else in the temporary folder.
REAPED_PREFIXES = ("cdd-p-", "cdd-spec-home-", "cdd-example-home-", SPEC_FOLDER_PREFIX)

# How long a reaper keeps trying to remove a folder after its process ended: the ended process's own children, such as
# a kept graph worker reading a pipe of that process, let go of the folder's files only once they end too.
_REMOVAL_SECONDS = 60.0
_RETRY_SECONDS = 0.5

# The argument that tells this script to start the reaper and end at once, so the reaper's parent is gone and a kill of
# the spec process's whole tree (taskkill /T) does not reach it.
_LAUNCH = "--launch"


def remove_folder(folder: Path) -> bool:
    """Remove folder with all it holds, read-only files too, as git keeps its objects, read-only folders, as a copy of
    this repository's folders keeps their mark (``shutil.copytree``), and files past Windows' path limit, as the specs of
    long story test paths make, and answer whether it is gone. A file another process still holds stays, and so do the
    folders above it."""
    path = _past_the_path_limit(folder)
    for parent, _folders, files in os.walk(path):
        # Windows will not remove a folder marked read-only; owner's read, write and look-up clear the mark there and
        # leave the folder walkable elsewhere.
        os.chmod(parent, stat.S_IRWXU)
        for name in files:
            os.chmod(os.path.join(parent, name), stat.S_IWRITE)
    shutil.rmtree(path, ignore_errors=True)
    return not folder.exists()


def _past_the_path_limit(folder: Path) -> str:
    """folder as a path Windows reads past its 260 character limit; rmtree given a plain path leaves every file deeper."""
    if sys.platform != "win32":
        return str(folder)
    return f"\\\\?\\{folder.resolve()}"


class FolderReaper:
    """The process that waits for a spec process to end, reading the folders it made, then removes them."""

    def __init__(self, folders_told: IO[str]) -> None:
        self._folders_told = folders_told
        self._folders: list[Path] = []

    def run(self) -> None:
        """Read the folders until the spec process's pipe closes, then remove each one still there."""
        for line in self._folders_told:
            folder = Path(line.strip())
            if folder.name.startswith(REAPED_PREFIXES):
                self._folders.append(folder)
        self._remove_all()

    def _remove_all(self) -> None:
        left = [folder for folder in self._folders if folder.exists()]
        deadline = time.monotonic() + _REMOVAL_SECONDS
        while left and time.monotonic() < deadline:
            left = [folder for folder in left if not remove_folder(folder)]
            if left:
                time.sleep(_RETRY_SECONDS)


class HeldFolders:
    """The temporary folders this process made for specs, each told to a reaper that removes it once the process ends.
    The reaper starts with the first folder held."""

    def __init__(self) -> None:
        self._pipe: IO[str] | None = None
        # Kept so the launcher is not let go while it may still run.
        self._launcher: subprocess.Popen | None = None
        self._lock = threading.Lock()

    def hold(self, folder: Path) -> None:
        """Have folder removed once this process ends, unless it is gone by then."""
        with self._lock:
            pipe = self._pipe or self._started()
            pipe.write(f"{folder}\n")
            pipe.flush()

    def _started(self) -> IO[str]:
        # The launcher is never waited for: it ends as soon as the reaper has started, and the end of its pipe that the
        # reaper inherits stays open until this process ends.
        launcher = subprocess.Popen(
            [_interpreter(), "-I", __file__, _LAUNCH], stdin=subprocess.PIPE, text=True,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **_apart(),
        )
        assert launcher.stdin is not None
        self._launcher, self._pipe = launcher, launcher.stdin
        return self._pipe


def _interpreter() -> str:
    """The Python the reaper runs on: the installed one, not a virtual environment's python.exe, which on Windows starts
    the interpreter as a second process; the reaper needs only the standard library."""
    return getattr(sys, "_base_executable", "") or sys.executable


def _apart() -> dict:
    """Start a process apart from this one, so ending this one, its console or its process group does not end it."""
    if sys.platform == "win32":
        return {"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


# The folders this process made for specs, removed once it ends.
HELD_FOLDERS = HeldFolders()


if __name__ == "__main__":
    if sys.argv[1:] == [_LAUNCH]:
        subprocess.Popen([sys.executable, "-I", __file__], stdin=sys.stdin, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, **_apart())
    else:
        FolderReaper(sys.stdin).run()
