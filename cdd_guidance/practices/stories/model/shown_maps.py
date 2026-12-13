"""ShownMaps - the story map the Story UI's poll last showed for each session, answered again while the graph holds the
same nodes."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from typing import TYPE_CHECKING
from weakref import WeakKeyDictionary

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_map import StoryMap
    from space.session.session import Session

# How long a map shown is answered again while the graph's nodes are unchanged; a map's format badges read the change
# log as the map is sent, so they need no new map.
CHECKED_EVERY_SECONDS = 10.0


class _Shown:
    """One map shown, with the graph's count of node and path changes it was made at."""

    def __init__(self, shown: StoryMap, revision: int) -> None:
        self.shown = shown
        self.revision = revision
        self.at = time.monotonic()

    def holds(self, revision: int) -> bool:
        return self.revision == revision and time.monotonic() - self.at < CHECKED_EVERY_SECONDS


class ShownMaps:
    """*ShownMaps* holds, for each session, the story map ``StoryMap.open_in_session`` last answered. The Story UI asks
    for its map every two seconds, and making the map from the graph walks every story's files, so a map is answered
    again while the graph holds the same nodes and it was made within CHECKED_EVERY_SECONDS, and while an edit of the
    session's graph, or a read of files into it, is being made, so the poll never waits on one. An edit changes the graph's nodes, so it shows at
    once after."""

    def __init__(self) -> None:
        self._held: WeakKeyDictionary[object, _Shown] = WeakKeyDictionary()
        self._lock = threading.Lock()

    def shown_for(self, session: Session, made: Callable[[], StoryMap]) -> StoryMap:
        """The map held for session while it still holds, or the one made otherwise."""
        revision = session.graph.paths.revision
        with self._lock:
            held = self._held.get(session.session_graph)
        if held is not None and held.holds(revision):
            return held.shown
        turns = session.graph.changes.taking_turns
        if not turns.acquire(blocking=held is None):
            return held.shown
        try:
            if held is not None and session.graph.reads.changing.is_held_elsewhere:
                return held.shown
            shown = made()
        finally:
            turns.release()
        with self._lock:
            self._held[session.session_graph] = _Shown(shown, session.graph.paths.revision)
        return shown


SHOWN_MAPS = ShownMaps()
