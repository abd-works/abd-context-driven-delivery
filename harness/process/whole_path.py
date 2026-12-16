"""The whole path of a file others may be saving at that moment, which names the file and never what a save takes away."""

from __future__ import annotations

import os
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Iterator

from harness.process.file_calls import final_path

# How Windows begins a path in its extended-length form, the only form it answers a file's name in itself.
_EXTENDED_LENGTH_PREFIX = "\\\\?\\"
# From how many characters on a path may have that form alone, on a Windows that does not open long ones.
_LONG_PATH = 260
# Where Windows puts a file a save takes away.
_TAKEN_AWAY = "\\$Extend\\"
_TRIES = 5

# The whole paths found so far while one answer keeps them (``whole_paths_kept``), by the path as given; none outside one.
_KEPT: ContextVar[dict[str, Path] | None] = ContextVar("whole paths kept", default=None)


@contextmanager
def whole_paths_kept(known: dict[str, Path] | None = None) -> Iterator[None]:
    """Ask the disk for each file's whole path once inside: for an answer that writes nothing and names the same few files
    for thousands of nodes, or one node edit, whose files keep their paths while it writes them, since each ask takes
    Windows over a tenth of a millisecond, seconds in all. known holds the
    whole paths its caller has found already, by the path as it names the file, which are not asked for at all."""
    if _KEPT.get() is not None:
        yield
        return
    kept = _KEPT.set({**(known or {})})
    try:
        yield
    finally:
        _KEPT.reset(kept)


def whole_path(path: Path | str) -> Path:
    """path from the drive, its links followed, as ``Path.resolve`` gives it. Use it for every file that edits write: at
    the moment a save puts a new file in path's place (*FileSwap*), Windows gives ``resolve`` the name of the file taken
    away, ``\\\\?\\C:\\$Extend\\$Deleted\\...``, or leaves ``resolve`` the extended form of the right one. A graph that
    looks a file up by such a name reads the old text of one that waits to be written, or takes the file for gone, so
    path is asked for again, and named below its folder when each try met a save. A file that is there is named in one
    call that keeps the interpreter (``final_path``), as a graph asks for thousands."""
    kept = _KEPT.get()
    if kept is None:
        return _asked_of_disk(path)
    named = str(path)
    found = kept.get(named)
    if found is None:
        found = kept[named] = _asked_of_disk(path)
    return found


def _asked_of_disk(path: Path | str) -> Path:
    named = (final_path(path) or "").removeprefix(_EXTENDED_LENGTH_PREFIX)
    if named[1:3] == ":\\" and _TAKEN_AWAY not in named and len(named) < _LONG_PATH:
        return Path(named)
    for _ in range(_TRIES):
        found = str(Path(path).resolve())
        if not found.startswith(_EXTENDED_LENGTH_PREFIX) or len(found) >= _LONG_PATH:
            return Path(found)
    given = os.path.abspath(path)
    return Path(os.path.dirname(given)).resolve() / os.path.basename(given)
