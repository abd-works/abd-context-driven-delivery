"""ShownMaps - the story map the Story UI's poll last showed for each session, answered again while nothing changed."""

from __future__ import annotations

import os
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING
from weakref import WeakKeyDictionary

from harness.graph.file_lines import long_path

if TYPE_CHECKING:
    from space.session.session import Session

# How long a map shown is answered again before the files the graph read are checked for a change made by hand: an
# edit through the tools or by hand to the map's own file shows at once, a hand edit of another file within this long.
CHECKED_EVERY_SECONDS = 10.0


class _Shown:
    """One map shown, with what it was made from: the graph's count of node and path changes, and the map file's size
    and time of last change."""

    def __init__(self, shown: object, path: Path, revision: int, stamp: tuple[int, int] | None) -> None:
        self.shown = shown
        self.path = path
        self.revision = revision
        self.stamp = stamp
        self.at = time.monotonic()

    def holds(self, revision: int) -> bool:
        return self.revision == revision and self.stamp == _stamp_of(self.path) and time.monotonic() - self.at < CHECKED_EVERY_SECONDS


class ShownMaps:
    """*ShownMaps* holds, for each session, the story map ``StoryMap.open_in_session`` last answered. The Story UI asks
    for its map every two seconds, and making it current checks every file the session's graph read for a change, some
    10,000 on this repository, which held the server a second of every two while a move waited behind it. A map is
    answered again while the graph holds the same nodes, its file is unchanged, and it was made within
    CHECKED_EVERY_SECONDS."""

    def __init__(self) -> None:
        self._held: WeakKeyDictionary[object, _Shown] = WeakKeyDictionary()
        self._lock = threading.Lock()

    def shown_for(self, session: Session, made: Callable[[bool], tuple[object | None, Path]]) -> object:
        """The map held for session while it still holds, or the one made (with the file it was made from) otherwise.
        made is told whether to wait for a call editing the story files: it waits only when no map is held, and answers
        none at once when it does not wait and one is editing, so the map held is answered again."""
        revision = session.graph.paths.revision
        with self._lock:
            held = self._held.get(session.session_graph)
        if held is not None and held.holds(revision):
            return held.shown
        shown, path = made(held is None)
        if shown is None and held is not None:
            return held.shown
        with self._lock:
            self._held[session.session_graph] = _Shown(shown, path, session.graph.paths.revision, _stamp_of(path))
        return shown


def _stamp_of(path: Path) -> tuple[int, int] | None:
    """path's time of last change and size; none for a file not there."""
    try:
        state = os.stat(long_path(path))
    except OSError:
        return None
    return state.st_mtime_ns, state.st_size


SHOWN_MAPS = ShownMaps()
