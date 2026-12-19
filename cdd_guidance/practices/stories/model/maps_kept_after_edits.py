"""MapsKeptAfterEdits - the story map each file was shown as once an edit saved it, with where it was opened, kept for
the next call that opens the file while the session's graph changes in nothing."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import TYPE_CHECKING
from weakref import WeakKeyDictionary

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.opened_story_map import OpenedStoryMap
    from space.session.session import Session


class MapsKeptAfterEdits:
    """For each session's graph, the map of each file an edit last saved, as the graph held it once the edit was taken
    (*OpenedStoryMap* with its map shown), so the next call that opens the file answers it rather than make it from the
    graph again: a chat's story rename on this repository made the story map from the graph on its load and again after
    its save, about 120 ms each, and the next rename's load made again the map the save before had just made (card
    2f5349326f11).

    The next call takes the map out, since it may edit the map in place: a call that took it and then had its edit
    refused leaves nothing kept, so no later call is answered a map an edit changed without the graph taking it. A save
    keeps a map, and so does a show (``OpenedStoryMap.shown_with_hand_edits``), which edits nothing, whether a save
    kept the map it shows or the show made it: a story map read by its file made the map from the graph on every read
    (card f630740e1c89). A call that loads the map for a tool of its own never keeps it, since it may still edit it. Whether the graph has
    changed in nothing since is the opened map's own to say (``OpenedStoryMap.shown``)."""

    def __init__(self) -> None:
        self._kept: WeakKeyDictionary[object, dict[Path, OpenedStoryMap]] = WeakKeyDictionary()
        self._lock = threading.Lock()

    def keep(self, opened: OpenedStoryMap, session: Session) -> None:
        """Keep opened, whose map an edit just saved, for the next call in session that opens its file."""
        with self._lock:
            self._kept.setdefault(session.graph, {})[opened.path] = opened

    def taken(self, path: Path, session: Session) -> OpenedStoryMap | None:
        """The opened map kept for the file at path in session, taken out; none when none is kept."""
        with self._lock:
            return self._kept.get(session.graph, {}).pop(Path(path).resolve(), None)


MAPS_KEPT_AFTER_EDITS = MapsKeptAfterEdits()
