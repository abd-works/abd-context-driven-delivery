"""The whole path of a file others may be saving at that moment, which names the file and never what a save takes away."""

from __future__ import annotations

import os
from pathlib import Path

# How Windows begins a path in its extended-length form, the only form it answers a file's name in itself.
_EXTENDED_LENGTH_PREFIX = "\\\\?\\"
# From how many characters on a path may have that form alone, on a Windows that does not open long ones.
_LONG_PATH = 260
_TRIES = 5


def whole_path(path: Path | str) -> Path:
    """path from the drive, its links followed, as ``Path.resolve`` gives it. Use it for every file that edits write: at
    the moment a save puts a new file in path's place (*FileSwap*), Windows gives ``resolve`` the name of the file taken
    away, ``\\\\?\\C:\\$Extend\\$Deleted\\...``, or leaves ``resolve`` the extended form of the right one. A graph that
    looks a file up by such a name reads the old text of one that waits to be written, or takes the file for gone, so
    path is asked for again, and named below its folder when each try met a save."""
    for _ in range(_TRIES):
        found = str(Path(path).resolve())
        if not found.startswith(_EXTENDED_LENGTH_PREFIX) or len(found) >= _LONG_PATH:
            return Path(found)
    given = os.path.abspath(path)
    return Path(os.path.dirname(given)).resolve() / os.path.basename(given)
