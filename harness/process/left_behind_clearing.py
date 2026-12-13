"""LeftBehindClearing - the steps a cdd server's start runs to remove the folders ended processes and older code left
behind, each answering the folders it removed and how much they held, so the start logs the space it freed.

A cdd server is stopped from outside on every restart, so what it removed only as it ended stays: its graph's answers
and build folders under %TEMP%, and the runtime builds its lane no longer serves. Drive C: filled to 594 MB free and a
graph save failed with Errno 28 (card eb3ecfb2cd64)."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

logger = logging.getLogger(__name__)


def _long_path(folder: Path) -> str:
    """Windows refuses paths past 260 characters unless they carry the \\\\?\\ prefix, and a build's retired fixtures
    run past it, so their files would go unmeasured."""
    resolved = str(Path(folder).resolve())
    if os.name != "nt" or resolved.startswith("\\\\?\\"):
        return resolved
    return "\\\\?\\" + resolved


def folder_size(folder: Path) -> int:
    """The bytes the files under folder hold, its long paths included; a file that cannot be read counts as none."""
    total = 0
    pending = [_long_path(folder)]
    while pending:
        try:
            with os.scandir(pending.pop()) as entries:
                for entry in entries:
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            pending.append(entry.path)
                        else:
                            total += entry.stat(follow_symlinks=False).st_size
                    except OSError:
                        continue
        except OSError:
            continue
    return total


class ClearingRefused(Exception):
    """A clearing step could not tell which of its folders are still used, such as runtime builds beside a lane's
    runtime record that does not read, so it removed none of them."""


@dataclass(frozen=True)
class RemovedFolder:
    """One folder a clearing step removed, and the bytes it held."""

    path: Path
    size: int

    @classmethod
    def removed(cls, folder: Path, remove: Callable[[Path], bool]) -> RemovedFolder | None:
        """Measure folder, then remove it with remove, which answers whether it is gone; answer it with its size, or
        none when it stayed, such as a folder a running program still holds."""
        size = folder_size(folder)
        return cls(Path(folder), size) if remove(Path(folder)) else None


@dataclass(frozen=True)
class ClearedSpace:
    """What one clearing removed: each folder with its size, and each step that failed, with its error."""

    removed: tuple[RemovedFolder, ...]
    failures: tuple[str, ...]

    @property
    def freed(self) -> int:
        return sum(folder.size for folder in self.removed)

    def __str__(self) -> str:
        """The line a start logs: how much it freed, and from how many folders, and each step that failed."""
        line = f"freed {_size(self.freed)} by removing {len(self.removed)} folders ended processes and older code left behind"
        return "; ".join([line, *(f"could not clear: {failure}" for failure in self.failures)])


def _size(count: int) -> str:
    for unit in ("bytes", "KB", "MB"):
        if count < 1024:
            return f"{count} {unit}" if unit == "bytes" else f"{count:.1f} {unit}"
        count /= 1024
    return f"{count:.1f} GB"


class LeftBehindClearing:
    """The steps registered to remove what ended processes and older code left behind, each answering the folders it
    removed (*RemovedFolder*): harness/graph registers the sweep of its temp folders, and a cdd server's start adds the
    removal of the runtime builds no lane serves. The process keeps one (``LEFT_BEHIND_CLEARING``), so a module of a
    higher layer registers its step without the server that runs them importing it."""

    def __init__(self) -> None:
        self._steps: list[Callable[[], list[RemovedFolder]]] = []

    def clear_with(self, step: Callable[[], list[RemovedFolder]]) -> None:
        """Run step on every clearing; registering one step again keeps it once."""
        if step not in self._steps:
            self._steps.append(step)

    def clear(self, *more: Callable[[], list[RemovedFolder]]) -> ClearedSpace:
        """Run every registered step, then more, in order; a step that fails is named in the answer and the others
        still run, since one folder that cannot be read must not keep the rest from being freed."""
        removed: list[RemovedFolder] = []
        failures: list[str] = []
        for step in (*self._steps, *more):
            try:
                removed.extend(step())
            except (OSError, ClearingRefused) as failure:
                logger.info("a clearing step failed: %s", failure)
                failures.append(f"{type(failure).__name__}: {failure}")
        return ClearedSpace(tuple(removed), tuple(failures))


LEFT_BEHIND_CLEARING = LeftBehindClearing()
