"""What the graph ids of the aggregates and cards of one domain document name them by."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, NamedTuple

from harness.annotations.name import Name
from cdd_guidance.practices.clean_engineering.measures.read_facts import DESCRIBED_FACT
from cdd_guidance.practices.ddd.model.stereotypes import BUILDING_BLOCK_KINDS, TacticalClass

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes

    from cdd_guidance.practices.ddd.model.nodes import Aggregate, BoundedContext, BoundedContextMap

# The nodes a card holds, each named in its id by the card's owner: its members, its concepts, and the responsibilities
# and rules its summary states (*ClassSummary*).
_MEMBER_KINDS = ("Property", "Operation", "Concept", "Responsibility", "Invariant")


class HeadedAggregate(NamedTuple):
    """An aggregate a document heads: the path of its bounded context, its own name, and those of its cards."""

    context: str
    name: str
    cards: tuple[str, ...]


class SectionNames:
    """*SectionNames* say what the id of each aggregate and card of a document names it by: its name alone, or, when
    another aggregate of the document has one of that name, what holds it first, `catalogue/Basket` and
    `Basket/Address`, so each is a node of its own. Named by its name alone, the second joined the node of the first
    and was lost. Every id whose name is not shared stays as it was, so what keeps it still finds it."""

    def __init__(self, aggregates: Iterable[HeadedAggregate]) -> None:
        headed = list(aggregates)
        self._contexts: dict[str, set[str]] = {}
        for each in headed:
            self._contexts.setdefault(each.name, set()).add(each.context)
        self._holders: dict[str, set[str]] = {}
        for each in headed:
            for card in each.cards:
                self._holders.setdefault(card, set()).add(self.aggregate(each.context, each.name))

    @classmethod
    def from_map(cls, described: BoundedContextMap) -> SectionNames:
        """Those of described, the map read from the document."""
        return cls(HeadedAggregate(_context_of(aggregate), aggregate.name, tuple(_blocks_drawn(aggregate))) for aggregate in described.every_aggregate)

    def aggregate(self, context: str, name: str) -> str:
        return f"{context}/{name}" if len(self._contexts.get(name, ())) > 1 else name

    def card(self, holder: str, name: str) -> str:
        """The card called name of the aggregate an id names holder."""
        return f"{holder}/{name}" if len(self._holders.get(name, ())) > 1 else name

    def of_aggregate(self, described: Aggregate) -> str:
        return self.aggregate(_context_of(described), described.name)

    def of_card(self, described: Aggregate, name: str) -> str:
        return self.card(self.of_aggregate(described), name)


def name_of_context(described: BoundedContext) -> str:
    """What the id of described, a bounded context a document heads, names it by: the path of the contexts it is nested
    in, then its name, so a nested context is a node of its own beside one of its name elsewhere."""
    return "/".join([*(Name(each.name).kebab for each in described.enclosing_contexts[:-1]), described.name])


class SectionIds:
    """*SectionIds* give each nested bounded context, aggregate, card and member the graph reads from document the id a read of the document
    gives it (*SectionNames*), once an edit made a name shared or one aggregate's alone again."""

    def __init__(self, nodes: PracticeNodes, document: str) -> None:
        self._nodes = nodes
        self._index = nodes.edge_index
        self._document = document

    def as_read(self, renamed: Node | None = None, name: str = "") -> None:
        """Give each its id; renamed, the one node a rename is about to call name, its id under that name, so the node
        that holds the name already keeps a node of its own."""
        def called(node: Node) -> str:
            return name if node is renamed else node.name

        def path_of(context: Node | None) -> str:
            return "/".join(Name(called(each)).kebab for each in self._contexts_around(context))

        held = [(aggregate, self._cards_of(aggregate)) for aggregate in self._nodes.nodes("Aggregate") if self._is_written(aggregate)]
        names = SectionNames(HeadedAggregate(path_of(self._index.direct_parent(aggregate)), called(aggregate), tuple(called(card) for card in cards)) for aggregate, cards in held)
        nested = [context for context in self._nodes.nodes("BoundedContext") if len(self._contexts_around(context)) > 1]
        wanted: list[tuple[Node, str]] = [(context, f"ddd:BoundedContext:{self._document}:{path_of(self._index.direct_parent(context))}/{called(context)}") for context in nested]
        for aggregate, cards in held:
            holder = names.aggregate(path_of(self._index.direct_parent(aggregate)), called(aggregate))
            wanted.append((aggregate, f"ddd:Aggregate:{self._document}:{holder}"))
            for card in cards:
                owner = names.card(holder, called(card))
                wanted.append((card, f"ddd:{card.type}:{self._document}:{owner}"))
                members = [member for member in self._index.direct_children(card) if member.type in _MEMBER_KINDS]
                wanted.extend((member, f"ddd:{member.type}:{self._document}:{member.name}:{owner}") for member in members)
                wanted.extend((rule, f"ddd:Invariant:{self._document}:{each.name}:{rule.name}:{owner}") for each in members if each.type == "Responsibility" for rule in self._index.direct_children(each) if rule.type == "Invariant")
        changed = [(node, node_id) for node, node_id in wanted if node.source is not None and _posix(node.source.file) == self._document and node.node_id != node_id]
        for node, _node_id in changed:
            self._nodes.release(node)
        for node, node_id in changed:
            node.node_id = node_id
            self._nodes.hold(node)

    def _cards_of(self, aggregate: Node) -> list[Node]:
        """The building blocks of aggregate the document draws a card for: not an event only its event map lists."""
        blocks = [child for child in self._index.direct_children(aggregate) if child.type in (*BUILDING_BLOCK_KINDS, "DomainEvent")]
        return [block for block in blocks if self._is_written(block) and (block.has_fact(DESCRIBED_FACT) or _posix(block.source.file) != self._document)]

    def _contexts_around(self, context: Node | None) -> list[Node]:
        """The contexts context is nested in, outermost first, ending with it; none for no context."""
        if context is None or context.type != "BoundedContext":
            return []
        return [*self._contexts_around(self._index.direct_parent(context)), context]

    def _is_written(self, node: Node) -> bool:
        return any(_posix(place.file) == self._document for place in node.places.values())


def _context_of(aggregate: Aggregate) -> str:
    return "/".join(Name(each.name).kebab for each in aggregate.parent.enclosing_contexts) if aggregate.parent is not None else ""


def _blocks_drawn(aggregate: Aggregate) -> list[str]:
    """The name of each card of aggregate that draws a building block."""
    names = [card.name for card in aggregate.classes]
    return [card.name for card in aggregate.classes if TacticalClass(card).inferred_kind(names) is not None]


def _posix(file: str) -> str:
    return file.replace("\\", "/")
