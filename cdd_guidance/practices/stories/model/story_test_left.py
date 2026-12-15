"""StoryTestLeft. An edit a story test could not take without losing what a person wrote there, so it was left as it was."""

from __future__ import annotations

from harness.graph.persistent_node import OwnLinesNotWritten


class StoryTestLeft(OwnLinesNotWritten):
    """A story test was left as it was, for a reason the chat can act on: what its lines say, and what to write there
    before graph.synch is called. It carries the line it is about, counted from 1, 0 when it is about no one line, and
    the code on it."""

    def __init__(self, reason: str, line: int = 0, call: str = "") -> None:
        Exception.__init__(self, f"line {line}, `{call}`, {reason}" if line else reason)
        self.reason = reason
        self.line = line
        self.call = call

    def counted_from(self, first: int) -> "StoryTestLeft":
        """The same, its line counted in a file whose line first is the first of the lines it was counted in."""
        return StoryTestLeft(self.reason, first + self.line - 1, self.call) if self.line else self
