"""The lines each aggregate and each card of one domain document is written on."""

from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.markdown.class_card import REPOSITORY_IN_ROOT
from cdd_guidance.practices.clean_engineering.reading.card_lines import CardLines
from cdd_guidance.practices.ddd.model.card_node_lines import ends_card

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model import OoadClass
    from cdd_guidance.practices.ddd.model.nodes import Aggregate, BoundedContext, BoundedContextMap


class SectionLines:
    """*SectionLines* finds the lines of each bounded context, aggregate and card described, the map read from text, a
    document that describes the domain, draws. Two contexts may each have a Basket, and two aggregates an Address, so
    a name several sections share is looked for inside the section that holds it: an aggregate's within its context's,
    a card's within its aggregate's. Found in the whole document, each took the lines of the first."""

    def __init__(self, text: str, described: BoundedContextMap) -> None:
        self._lines = text.splitlines()
        self._cards = CardLines(text)
        self._holders = {id(card): aggregate for aggregate in described.every_aggregate for card in aggregate.classes}
        self._aggregates_called = Counter(aggregate.name for aggregate in described.every_aggregate)
        self._cards_called = Counter(card.name for aggregate in described.every_aggregate for card in aggregate.classes)
        # The lines of the part of the document from one line to another, read once when a name in it is shared.
        self._parts: dict[tuple[int, int], CardLines] = {}

    def of_context(self, context: BoundedContext) -> tuple[int, int]:
        """The first and last line of context: its `## Name | owner` heading, the one it was read from, so two contexts
        of one name each have their own, through the line before the next `## ` heading; the document's first line when
        no heading names it."""
        headings = [number for number, line in enumerate(self._lines, start=1) if line.startswith("## ")]
        start = context.heading_line if context.heading_line in headings else next((number for number in headings if self._lines[number - 1][3:].split("|", 1)[0].strip() == context.name), None)
        if start is None:
            return (1, 1)
        return (start, next((number - 1 for number in headings if number > start), len(self._lines)))

    def of_aggregate(self, aggregate: Aggregate) -> tuple[int, int]:
        """The first and last line of aggregate's section; the document's first line when no heading names it."""
        shared = self._aggregates_called[aggregate.name] > 1 and aggregate.parent is not None
        cards = self._within(self.of_context(aggregate.parent)) if shared else self._cards
        return cards.section_of(aggregate.name) or (1, 1)

    def place(self, card: OoadClass) -> None:
        """Put card, one of the map's, at its lines, and each of its members at the line that declares it
        (``CardLines.place``); a repository written inside its root's card at the lines of its own there."""
        holder = self._holders.get(id(card))
        if holder is not None and card.written_in_root:
            lines = self._in_root(card.name, self.of_aggregate(holder))
            if lines is not None:
                self._cards.place_at(card, lines)
            return
        shared = self._cards_called[card.name] > 1 and holder is not None
        (self._within(self.of_aggregate(holder)) if shared else self._cards).place(card)

    def _in_root(self, name: str, section: tuple[int, int]) -> tuple[int, int] | None:
        """The first and last line of the repository called name inside its root's card, in section, its aggregate's
        lines: from its `**Name** «Repository»` line through the last line with text before what ends it
        (``ends_card``); none when no line opens it."""
        first, last = section
        start = next((number for number in range(first, last + 1) if (opens := REPOSITORY_IN_ROOT.match(self._lines[number - 1].strip())) and opens.group(1) == name), None)
        if start is None:
            return None
        end = next((number - 1 for number in range(start + 1, last + 1) if ends_card(self._lines[number - 1])), last)
        while end > start and not self._lines[end - 1].strip():
            end -= 1
        return start, end

    def _within(self, lines: tuple[int, int]) -> CardLines:
        """The document from the first of lines to the last, each line numbered as the whole document numbers it."""
        if lines not in self._parts:
            first, last = lines
            self._parts[lines] = CardLines("\n" * (first - 1) + "\n".join(self._lines[first - 1:last]))
        return self._parts[lines]
