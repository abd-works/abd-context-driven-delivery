"""FakeWatchClock: the clock a spec hands a watch, whose seconds pass only when the spec says so."""
from __future__ import annotations

from collections.abc import Callable

from harness.metrics.watch_clock import WatchClock


class FakeWatchClock(WatchClock):
    """Looks at what is due as its seconds pass, in the order it comes due, on the spec's own thread."""

    def __init__(self) -> None:
        self._now = 0.0
        self._due: float | None = None
        self._look: Callable[[], float | None] | None = None

    def now(self) -> float:
        return self._now

    def calls(self, look: Callable[[], float | None]) -> None:
        self._look = look

    def look_by(self, due: float) -> None:
        self._due = due if self._due is None else min(self._due, due)

    def pass_seconds(self, seconds: float) -> None:
        """Let seconds pass, looking each time something comes due on the way."""
        until = self._now + seconds
        while self._due is not None and self._due <= until:
            self._now = max(self._now, self._due)
            self._due = None
            due = self._look()
            if due is not None:
                self.look_by(due)
        self._now = until
