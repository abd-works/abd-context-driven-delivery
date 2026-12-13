"""Putting a whole file in another's place at once, as a writer does that must never leave a reader half a file."""
from __future__ import annotations

import os
import stat
import threading
import time
from pathlib import Path

# How long a swap keeps trying while Windows refuses it, and how long apart its tries are.
SWAP_SECONDS = 5.0
SWAP_RETRY_SECONDS = 0.05
# What ends the name of the text a write stages beside the file before renaming it over the file.
STAGED_SUFFIX = ".tmp"


class FileSwap:
    """The swap of a file written beside target into target's place: a reader at that moment reads the file before or
    the file after, never part of one. Windows refuses the rename while another process has target open, as a reader or
    a watcher does for a moment, so a refusal is tried again until seconds pass, then raised."""

    def __init__(self, target: Path, seconds: float = SWAP_SECONDS, retry_seconds: float = SWAP_RETRY_SECONDS) -> None:
        self._target = target
        self._seconds = seconds
        self._retry_seconds = retry_seconds

    def write_text(self, text: str, newline: str | None = None) -> None:
        """Write text, in UTF-8, as the whole target, making its folder when there is none: staged beside it, named for
        this process and thread so two writers never share one, then swapped in. Opening target itself to write it
        fails on Windows while another process maps it into memory, as ``git diff`` does each tracked file it reads,
        with ``OSError [Errno 22] Invalid argument``; the swap is refused then instead, and tried again until it is
        let go. newline, as ``open`` takes it, writes line endings as they are with ``""``."""
        self._staged_and_swapped(lambda staged: open(staged, "w", encoding="utf-8", newline=newline), text)

    def write_bytes(self, data: bytes) -> None:
        """Write data as the whole target, as ``write_text`` writes text: staged beside it, then swapped in."""
        self._staged_and_swapped(lambda staged: open(staged, "wb"), data)

    def _staged_and_swapped(self, opened, content) -> None:
        """Make target's folder, write content into a file staged beside target, named for this process and thread so
        two writers never share one, as opened opens it, and swap it in; a refused swap takes the staged file away."""
        self._target.parent.mkdir(parents=True, exist_ok=True)
        staged = self._target.with_name(f"{self._target.name}.{os.getpid()}.{threading.get_ident()}{STAGED_SUFFIX}")
        with opened(staged) as file:
            file.write(content)
        try:
            self.swap_in(staged)
        except OSError:
            staged.unlink(missing_ok=True)
            raise

    def swap_in(self, staged: Path) -> None:
        """Rename staged over the target. A target marked read-only refuses every try, so its refusal is raised at
        once: waiting out the seconds only keeps the caller, such as a Story UI edit, from showing the failed save."""
        deadline = time.monotonic() + self._seconds
        while True:
            try:
                os.replace(staged, self._target)
                return
            except PermissionError:
                if time.monotonic() >= deadline or self._is_read_only():
                    raise
                time.sleep(self._retry_seconds)

    def _is_read_only(self) -> bool:
        """Whether the target is marked read-only, which no reader letting go of it changes."""
        return self._target.exists() and not self._target.stat().st_mode & stat.S_IWRITE
