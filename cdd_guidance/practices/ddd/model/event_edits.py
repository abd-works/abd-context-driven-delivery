"""The node tools of a domain event. One fact about an event is written in several places of its document: on the
aggregate that publishes it, on each that reacts to it, in the event map and on its card. Each tool changes all of them
in the document's map, which is then written (*PublishedEvent*)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from cdd_guidance.practices.ddd.model.aggregate_parts import AggregateRuleBroken
from cdd_guidance.practices.ddd.model.event_list import CONSUMES, EMITS
from cdd_guidance.practices.ddd.model.one_name import named_twice
from cdd_guidance.practices.ddd.model.stereotypes import kind_named_by

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.ddd.model.building_blocks import DomainEvent
    from cdd_guidance.practices.ddd.model.nodes import Aggregate
    from cdd_guidance.practices.ddd.reading.graph_reading import DescribedSections


def refused_when_twice(edit: str, payload: list[Any]) -> None:
    """Refuse edit when two properties of payload, what an event is to carry, are of one name (*AggregateRuleBroken*)."""
    twice = named_twice(payload)
    if twice is not None:
        raise AggregateRuleBroken(edit, f"the payload names {twice[0].name} twice, `{twice[0].name}: {twice[0].type_hint}` and `{twice[1].name}: {twice[1].type_hint}`; name each property once")


class PublishedEvent:
    """*PublishedEvent* is the event called name that producer, an aggregate of a document's map, publishes, with every
    place the document writes it."""

    def __init__(self, sections: DescribedSections, producer: Node, name: str) -> None:
        self._sections = sections
        self._name = name
        # The aggregate that publishes it, as the document's map holds it.
        self.producer = self.aggregate_of(producer)

    def aggregate_of(self, node: Node) -> Aggregate:
        """The document's aggregate that node, one of the graph's, is. One another document describes first is found by
        the path its heading stands at here; one this document does not head is refused (*AggregateRuleBroken*)."""
        place = node.practice.reading.document_place(node)
        if place.file.replace("\\", "/") == self._sections.file:
            return self._sections.aggregate(place.line)
        found = next((each for each in self._sections.map.every_aggregate if self._sections.path_of(each) == node.path), None)
        if found is None:
            raise AggregateRuleBroken(f"editing {self._name}", f"{self._sections.file} describes the event and heads no section for {node.path}, which {place.file} describes; write its section there first")
        return found

    @property
    def card(self) -> Any:
        """The card its aggregate draws for it; none when its payload is not written."""
        return next((each for each in self.producer.classes if each.name == self._name and kind_named_by(each.stereotypes) == "DomainEvent"), None)

    @property
    def _listed(self) -> DomainEvent | None:
        """The event as its aggregate lists it and the event map reads it."""
        return next((each for each in self.producer.events if each.name == self._name), None)

    def renamed(self, name: str) -> None:
        """Call it name everywhere the document names it, the types and calls on its aggregates' cards among them."""
        card, listed = self.card, self._listed
        for aggregate in self._sections.map.every_aggregate:
            aggregate.consumed_events = [name if each == self._name else each for each in aggregate.consumed_events]
            for part, events in aggregate.event_lists.items():
                if part == CONSUMES or aggregate is self.producer:
                    events.renamed(self._name, name)
            for block in aggregate.classes:
                block.reference_renamed(self._name, name)
        if card is not None:
            card.called(name)
        if listed is not None:
            listed.name = name

    @property
    def reacting(self) -> list[str]:
        """Each aggregate that reacts to it, by its path, and each domain service, by the name the event map gives it."""
        consumers = self._listed.consumers if self._listed is not None else []
        aggregates = [each for each in self._sections.map.every_aggregate if self._name in each.consumed_events or any(each is other for other in consumers)]
        return [*(self._sections.path_of(each) for each in aggregates), *(each.name for each in consumers if not any(each is other for other in aggregates))]

    def removed(self) -> None:
        """Take it out of every place the document writes it."""
        self._left()
        for aggregate in self._sections.map.every_aggregate:
            aggregate.consumed_events = [each for each in aggregate.consumed_events if each != self._name]

    def _left(self) -> None:
        """Take it off the aggregate that publishes it, its card too."""
        card, listed, root = self.card, self._listed, self.producer.root
        if listed is not None:
            root.properties = [each for each in root.properties if each is not listed]
        if card is not None:
            self.producer.classes.remove(card)

    def published_by(self, other: Aggregate) -> None:
        """Have other publish it in place of the aggregate that does."""
        card, listed = self.card, self._listed
        self._left()
        if listed is not None:
            consumers = [each for each in listed.consumers if each is not other]
            listed.emitted_by(other)
            listed.consumers = consumers
            other.root.properties.append(listed)
            if EMITS in self.producer.event_lists:
                self.producer.event_lists[EMITS].given(self._name, other.events_listed(EMITS))
        other.consumed_events = [each for each in other.consumed_events if each != self._name]
        if card is not None:
            other.put_card(card)

    def told_to(self, taken_out: Aggregate | None, put_in: Aggregate | None) -> None:
        """Have put_in react to it, in the place of taken_out when that is named; either may be none."""
        if self._listed is None:
            self.producer.publish(self._name)
        self._sections.event_map_begun()
        consumers = self._listed.consumers
        at = next((index for index, each in enumerate(consumers) if each is taken_out), len(consumers))
        kept = [each for each in consumers if each is not taken_out and each is not put_in]
        self._listed.consumers = [*kept[:at], *([put_in] if put_in is not None else []), *kept[at:]]
        if taken_out is not None:
            taken_out.consumed_events = [each for each in taken_out.consumed_events if each != self._name]
        if put_in is not None and self._name not in put_in.consumed_events:
            put_in.consumed_events.append(self._name)
