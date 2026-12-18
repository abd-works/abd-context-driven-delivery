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
# The longest a poll waits for other calls to let go of the graph once its nodes changed, and how often it tries.
WAITED_AT_MOST_SECONDS = 30.0
TRIED_EVERY_SECONDS = 0.05
# How many tries a poll makes for the graph alone before each try waits briefly in line for the turn, and how long.
TRIED_ALONE = 5
WAITED_IN_LINE_SECONDS = 0.5


class _Shown:
    """One map shown, with the graph's count of node and path changes and the change log's last position it was made
    at."""

    def __init__(self, shown: StoryMap, revision: int, position: int) -> None:
        self.shown = shown
        self.revision = revision
        self.position = position
        self.at = time.monotonic()

    def holds(self, revision: int, position: int) -> bool:
        """Whether it is answered again as it is: the graph counted no change and the change log told no edit since it
        was made, within CHECKED_EVERY_SECONDS. An edit is in the log before its nodes are counted changed, so a page
        the log told of it reads a map holding it, never the one made before it (2026-12-18: a chat's rename showed 83 s
        late)."""
        return self.revision == revision and self.position == position and time.monotonic() - self.at < CHECKED_EVERY_SECONDS


class StoryMapCatchingUp(RuntimeError):
    """The Story UI's poll, after the graph's nodes changed, found the graph held by other calls for the whole of the
    longest wait: the map shown before the change is wrong, so none is answered, and the page says the map is catching
    up until a later poll brings it."""

    def __init__(self, session: str, waited: float) -> None:
        super().__init__(
            f"The story map of {session} is catching up with edits made to its graph: other calls held the graph for "
            f"{waited:.0f} s, so the map made before those edits is not shown; the next read shows the map once they finish."
        )


class PollClock:
    """The time a poll waits by: how long it has waited, and a short sleep between its tries for the graph."""

    def now(self) -> float:
        return time.monotonic()

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)


class ShownMaps:
    """*ShownMaps* holds, for each session, the story map ``StoryMap.open_in_session`` last answered. The Story UI asks
    for its map every two seconds, and making the map from the graph walks every story's files, so a map is answered
    again while the graph holds the same nodes and it was made within CHECKED_EVERY_SECONDS, and, while the graph holds
    the same nodes, during an edit of the session's graph or a read of files into it, so the poll never waits on one.

    A map made before the graph's nodes last changed is never answered again: the poll waits for the edit or the read
    holding the graph, then makes the map holding the graph's turn and its reads, so an epic removed is not shown again
    while another robot's edit or read runs (the person, 2026-12-16: "I deleted Start Session; it reloaded and Start
    Session is still there"). It tries for them every TRIED_EVERY_SECONDS and holds neither between tries, as
    ``GraphReads.unchanging_after_answer`` waits for the reads with the turn let go, so the edits behind it take the
    turn meanwhile. After TRIED_ALONE tries, each try waits up to WAITED_IN_LINE_SECONDS in line for the turn, so a steady
    stream of edits, which leaves the turn free at no moment a try alone comes, lets it in between two of them. While it
    tries it is named as waiting for the reads (``WaitedLock.waiting_in_line``), so a read in the background, such as the
    read of every file (*EveryFileRead*), which lets the reads go only to a call waiting for them, lets it in: before, it
    held them from the poll for minutes (card 9b39e3b56078). After WAITED_AT_MOST_SECONDS it answers
    *StoryMapCatchingUp*, never the old map (cards 15cabd7b3499, d2da51596261)."""

    def __init__(self, clock: PollClock | None = None) -> None:
        self._held: WeakKeyDictionary[object, _Shown] = WeakKeyDictionary()
        self._lock = threading.Lock()
        self._clock = clock or PollClock()

    def shown_for(self, session: Session, made: Callable[[], StoryMap]) -> StoryMap:
        """The map held for session while it still holds, the one made otherwise, or, once the nodes changed and other
        calls held the graph for WAITED_AT_MOST_SECONDS, *StoryMapCatchingUp*."""
        revision, position = session.graph.paths.revision, session.graph.changes.last_position
        with self._lock:
            held = self._held.get(session.session_graph)
        if held is not None and held.holds(revision, position):
            return held.shown
        # A map of the nodes the graph holds now is answered at once during an edit or a read, saying the older position
        # it was made at (``StoryMap.position``) when the log told an edit since, which the page reads again past; any
        # other waits for them.
        unchanged = held is not None and held.revision == revision
        # Named as waiting for the reads while it tries, so a read in the background gives way to it.
        with session.graph.reads.changing.waiting_in_line():
            shown = self._made_once_free(session, made, held if unchanged else None)
        if shown is held:
            return held.shown
        with self._lock:
            self._held[session.session_graph] = shown
        return shown.shown

    def _made_once_free(self, session: Session, made: Callable[[], StoryMap], unchanged: _Shown | None) -> _Shown:
        """The map made once the graph's turn and reads are free; unchanged, the map shown of the nodes the graph holds
        now, at once when they are not; *StoryMapCatchingUp* after WAITED_AT_MOST_SECONDS."""
        started = self._clock.now()
        tries = 0
        while True:
            waited = self._clock.now() - started
            in_line = 0.0 if tries < TRIED_ALONE else min(WAITED_IN_LINE_SECONDS, WAITED_AT_MOST_SECONDS - waited)
            shown = self._made_if_free(session, made, in_line)
            if shown is not None:
                return shown
            tries += 1
            waited = self._clock.now() - started
            if unchanged is not None:
                return unchanged
            if waited >= WAITED_AT_MOST_SECONDS:
                raise StoryMapCatchingUp(session.name, waited)
            self._clock.sleep(min(TRIED_EVERY_SECONDS, WAITED_AT_MOST_SECONDS - waited))

    @staticmethod
    def _made_if_free(session: Session, made: Callable[[], StoryMap], in_line: float) -> _Shown | None:
        """The map made holding the graph's turn and then its reads, the order every call takes them in, stamped with the
        nodes the graph held as it was made: read with the turn held, so an edit that lands while it is made is seen by
        the next poll. None, holding neither, when another call holds either; the turn is waited for in line for in_line
        seconds, when given, and the reads never, so no edit waits behind a poll that waits for a read."""
        turns, reads = session.graph.changes.taking_turns, session.graph.reads.changing
        if not (turns.acquire(timeout=in_line) if in_line > 0 else turns.acquire(blocking=False)):
            return None
        try:
            if not reads.take_if_free():
                return None
            try:
                revision, position = session.graph.paths.revision, session.graph.changes.last_position
                return _Shown(made(), revision, position)
            finally:
                reads.release()
        finally:
            turns.release()


SHOWN_MAPS = ShownMaps()
