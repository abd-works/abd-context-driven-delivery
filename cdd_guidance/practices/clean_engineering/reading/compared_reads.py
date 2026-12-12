"""What one part of the compared facts reads of Clean Engineering's graph and what it writes there, so a refresh runs
the part again only when something it reads changed, and otherwise gives each node it read again the facts the part
wrote on the node of the same identity it replaces."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.rule_reach import ChangeSoFar

# What every part that compares the production classes reads through *ProductionClasses* and its *ProductionClass*
# views: each class, the operations its owns edges lead to, its bases, whether a model document describes it, the
# stereotypes that make it a value, the fields it holds and the shapes of its operations.
CLASS_TYPES = frozenset({"OoadClass", "Operation"})
CLASS_FACTS = frozenset({"bases", "described_by_model_document", "stereotypes", "held_fields", "operation_shapes"})
CLASS_EDGES = frozenset({"owns"})


class FactReads:
    """What one part of the compared facts reads and writes: the node types whose nodes it goes through, so a node of
    them that came or went changes what it finds; the facts it reads, by name, on whichever node holds them; the kinds of
    edges it follows, and of those the kinds whose facts it reads too (``edge_facts``); whether it reads the code files'
    text; and the facts it writes. A part given the production classes (``with_classes``) reads what *ProductionClasses*
    reads too."""

    def __init__(
        self,
        writes: tuple[str, ...],
        types: frozenset[str] = frozenset(),
        facts: frozenset[str] = frozenset(),
        edges: frozenset[str] = frozenset(),
        edge_facts: frozenset[str] = frozenset(),
        texts: bool = False,
        with_classes: bool = False,
    ) -> None:
        self.writes = frozenset(writes)
        self.types = types | (CLASS_TYPES if with_classes else frozenset())
        self.facts = facts | (CLASS_FACTS if with_classes else frozenset())
        self.edges = edges | (CLASS_EDGES if with_classes else frozenset())
        self.edge_facts = edge_facts
        self.texts = texts

    def reached_by(self, change: "ChangeSoFar", written: set[str]) -> bool:
        """Whether the part has to run again: it reads the code files' text, which a refresh changed; it reads a fact a
        part run before it in this record wrote; or change reaches a type, a fact, an edge kind it follows, or the facts
        of an edge kind it reads them on."""
        return self.texts or bool(self.facts & written) or change.reaches(self.types, self.facts, self.edges, self.edge_facts)

    def carry(self, pairs: list[tuple["Node", "Node"]]) -> None:
        """Give each node of pairs read again the facts the part wrote on the node of the same identity it replaces, and
        none it did not write there: what the part would find again, since nothing it reads changed."""
        for before, now in pairs:
            for fact in self.writes:
                if fact in before.data:
                    now.set_fact(fact, before.data[fact])
                elif now.has_fact(fact):
                    now.forget_fact(fact)
