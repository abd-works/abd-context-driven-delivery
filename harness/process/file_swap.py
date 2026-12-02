"""Putting a whole file in another's place at once, as a writer does that must never leave a reader half a file."""
from __future__ import annotations

import os
import time
from pathlib import Path

# How long a swap keeps trying while Windows refuses it, and how long apart its tries are.
SWAP_SECONDS = 5.0
SWAP_RETRY_SECONDS = 0.05


class FileSwap:
    """The swap of a file written beside target into target's place: a reader at that moment reads the file before or
    the file after, never part of one. Windows refuses the rename while another process has target open, as a reader or
    a watcher does for a moment, so a refusal is tried again until seconds pass, then raised."""

    def __init__(self, target: Path, seconds: float = SWAP_SECONDS, retry_seconds: float = SWAP_RETRY_SECONDS) -> None:
        self._target = target
        self._seconds = seconds
        self._retry_seconds = retry_seconds

    def swap_in(self, staged: Path) -> None:
        """Rename staged over the target."""
        deadline = time.monotonic() + self._seconds
        while True:
            try:
                os.replace(staged, self._target)
                return
            except PermissionError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(self._retry_seconds)
