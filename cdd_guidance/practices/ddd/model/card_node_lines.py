"""The lines a DDD document writes one building block's card on: a `####` card, or a repository written inside its root's
card under a `**Name** «Repository»` line (card 7451148d4517)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.markdown.class_card import REPOSITORY_IN_ROOT
from harness.graph.heading_node_lines import HeadingNodeLines

if TYPE_CHECKING:
    from harness.graph.graph import Node

# Lines that end a card's section and return to the aggregate's own lines: its arcs and its events.
LEAVES_CARD = ("integrations:", "emits events:", "consumes events:")
# A repository inside its root's card stands one level below the root's `####` heading.
_IN_ROOT_LEVEL = 5


def leaves_card(line: str) -> bool:
    """Whether line, written at the start of a line, ends the card above it and returns to its aggregate's own lines."""
    return not line.startswith((" ", "\t")) and line.strip().lower().startswith(LEAVES_CARD)


def opens_in_root(line: str) -> bool:
    """Whether line opens a repository written inside its root's card."""
    return REPOSITORY_IN_ROOT.match(line.rstrip()) is not None


def ends_card(line: str) -> bool:
    """Whether line ends the card above it: the next card's heading, a repository inside its root's, or its aggregate's
    own arcs and events."""
    return line.startswith("#") or opens_in_root(line) or leaves_card(line)


class CardNodeLines(HeadingNodeLines):
    """*CardNodeLines* are the lines of one building block's card, up to the next card or the aggregate's own arcs and
    events. The `**Name** «Repository»` line that opens a repository inside its root's card is a heading one level
    below the root's: an edit of the root's own lines leaves the repository's, one that moves the root or takes it out
    takes them along, and an edit of the repository writes only its own."""

    def heads_next(self, line: str) -> bool:
        return super().heads_next(line) or opens_in_root(line)

    def level_of(self, line: str) -> int:
        return _IN_ROOT_LEVEL if opens_in_root(line) else super().level_of(line)

    def ends_outline(self, line: str) -> bool:
        return leaves_card(line)

    @property
    def _span(self) -> tuple[int, int]:
        """Its first line through the line before the next card or the aggregate's own lines."""
        start, end = super()._span
        lines = self._stripped
        return start, next((number for number in range(start, end) if self.ends_outline(lines[number])), end)

    def moved_before(self, other: Node) -> bool:
        """Move its card to just before other's, as any heading's; whether it moved, which it does not when either is a
        repository inside its root's card, since a card put in the root's would take the root's repository."""
        lines = self._stripped
        if any(opens_in_root(lines[line - 1]) for line in (self._start, self.start_of(other))):
            return False
        return super().moved_before(other)
