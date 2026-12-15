"""WatchClock: the time a watch counts by, and the one thread that looks when something comes due."""
from __future__ import annotations

import threading
import time
from collections.abc import Callable


class WatchClock:
    """Looks at what is due on a thread of its own, started the first time something is, so a product that watches
    nothing runs no thread, and one that does is woken once for all that comes due together. A spec hands a watch a
    fake one, whose seconds pass only when the spec says so."""

    def __init__(self) -> None:
        self._changed = threading.Condition()
        self._due: float | None = None
        self._look: Callable[[], float | None] | None = None
        self._thread: threading.Thread | None = None

    def now(self) -> float:
        """The seconds so far, from no start in particular."""
        return time.perf_counter()

    def calls(self, look: Callable[[], float | None]) -> None:
        """Call look when something is due; it answers when the next thing is, or none."""
        self._look = look

    def look_by(self, due: float) -> None:
        """Look no later than due, as ``now`` counts."""
        with self._changed:
            if self._due is not None and self._due <= due:
                return
            self._due = due
            if self._thread is None:
                self._thread = threading.Thread(target=self._run, name="metrics-watch", daemon=True)
                self._thread.start()
            self._changed.notify()

    def _run(self) -> None:
        while True:
            self._wait_until_due()
            due = self._look()
            if due is not None:
                self.look_by(due)

    def _wait_until_due(self) -> None:
        with self._changed:
            while self._due is None or self._due > self.now():
                self._changed.wait(None if self._due is None else self._due - self.now())
            self._due = None
