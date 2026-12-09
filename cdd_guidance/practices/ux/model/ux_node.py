"""UxNode - abstract base for every node in every format."""

from __future__ import annotations

from typing import List, Optional

from harness.graph.persistent_node import PersistentNode
from harness.graph.graph import Graph


class UxNode(PersistentNode):
    """Subclasses declare `_semantic_type_name`, the node type the graph records, and each child belongs to its owner."""

    _semantic_type_name: str = "UxNode"
    _belongs = {
        ("Screen", "UxMap"),
        ("Transition", "UxMap"),
        ("ContentType", "UxMap"),
        ("NavComponent", "UxMap"),
        ("UxContext", "UxMap"),
        ("Region", "Screen"),
        ("Control", "Region"),
        ("StoryDemoControl", "Region"),
        ("Interaction", "Control"),
        ("Interaction", "StoryDemoControl"),
    }

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)

    def board_names(self, chain: list[tuple[str, str]]) -> tuple[str, ...]:
        """The names a UX board keys a node by: the type and name of each node from under the map down to it, as
        ``DrawnNode.element_id`` hashes them."""
        return tuple(f"{type}:{name}" for type, name in chain if type != "UxMap")

    def _renumber(self, nodes: List["UxNode"]) -> None:
        for index, node in enumerate(nodes):
            node.sequential_order = index
