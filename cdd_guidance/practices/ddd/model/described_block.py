"""A building block as one document that describes the domain writes it: on its card, on each card whose members name it,
and, for a domain service, in the event map among those that react to an event (card 73f62b9364a9)."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from cdd_guidance.practices.ddd.model.stereotypes import kind_named_by
from harness.annotations.name import Name

if TYPE_CHECKING:
    from cdd_guidance.practices.ddd.model.building_blocks import DomainClass, DomainEvent
    from cdd_guidance.practices.ddd.reading.graph_reading import DescribedSections


class DescribedBlock:
    """*DescribedBlock* is the block whose card's heading is on line of the document sections hold, with every place the
    document names it. Another block of its name, in another aggregate, keeps every place that may mean either."""

    def __init__(self, sections: DescribedSections, line: int) -> None:
        self._sections = sections
        self._card = sections.card(line)
        self._is_only_one = sum(card.name == self._card.name for _path, card in self._cards) == 1

    @property
    def _cards(self) -> list[tuple[str, DomainClass]]:
        """Each card of the document, by the path its block stands at."""
        return [(f"{self._sections.path_of(each)}/{Name(card.name).kebab}", card) for each in self._sections.map.every_aggregate for card in each.classes]

    @property
    def _events(self) -> list[DomainEvent]:
        """Each event the event map has the block react to: it names a domain service by its name alone."""
        if not self._is_only_one or kind_named_by(self._card.stereotypes) != "DomainService":
            return []
        return [each for aggregate in self._sections.map.every_aggregate for each in aggregate.events if any(consumer.name == self._card.name for consumer in each.consumers)]

    @property
    def reactions(self) -> list[str]:
        """Each event it reacts to, by its path."""
        return [f"{self._sections.path_of(each.producer)}/{Name(each.name).kebab}" for each in self._events]

    def renamed(self, name: str, naming: set[str]) -> None:
        """Call it name on its card, in the event map and on each card that names it: any card while no other block has
        its name, else those at a path of naming, whose members the graph links to it."""
        old = self._card.name
        for path, card in self._cards:
            if self._is_only_one or path in naming:
                card.reference_renamed(old, name)
        for event in self._events:
            for consumer in event.consumers:
                consumer.name = name if consumer.name == old else consumer.name
        self._card.called(name)

    def removed(self) -> None:
        """Take its card out, and it out of the event map."""
        for event in self._events:
            event.consumers = [each for each in event.consumers if each.name != self._card.name]
        self._sections.holder_of(self._card).classes.remove(self._card)

    @property
    def cards_naming(self) -> list[str]:
        """Each member line of another card that names it, as the document keeps a type that names a block taken out:
        `ordering/basket/basket: + pay(till: Checkout): void`."""
        if not self._is_only_one:
            return []
        word = re.compile(rf"(?<!\w){re.escape(self._card.name)}(?!\w)")
        return [f"{path}: {line.strip()}" for path, card in self._cards if card is not self._card for line in self._sections.map.card_rendered(card)[1:] if line.lstrip()[:1] in "+-#~" and word.search(line)]
