"""ScreenLinks. The references a record of a UX map makes to the screens of its map, such as the screen a tab shares its
chrome with or the one an interaction goes to, each written as a link to that screen's path, so the base node's one set
of link edits makes, takes out and replaces them (``PersistentNode.linked``)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from harness.graph.node_links import LinkText, WrittenLinks

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.moved_in_graph import MovedInGraph
    from harness.graph.persistent_node import PersistentNode


class ScreenLinks(WrittenLinks):
    """*ScreenLinks* are the references of one relation, held in attribute as the screens themselves: the one screen it
    leads to, which a link takes the place of, or every one of them for a relation that leads to many."""

    def __init__(self, relation: str, attribute: str, many: bool = False) -> None:
        super().__init__(relation, "")
        self.attribute = attribute
        self.many = many

    def held_by(self, node: PersistentNode) -> list[str]:
        """The link to each screen node refers to, in their order."""
        graph_node = node._graph_node
        edges = graph_node.practice.reading.in_graph.edge_index.from_parent(self.relation, graph_node)
        return [self.text_of(edge.child) for edge in edges]

    def written_in(self, read: Any) -> list[str]:
        """The link to each screen read refers to, a record read alone, which names a screen by its path on the map."""
        held = getattr(read, self.attribute)
        screens = held if self.many else [held]
        return [f"[{screen.name}](#{read.records_read.path_on_map(screen)})" for screen in screens if screen is not None]

    def write_in(self, read: Any, links: list[str]) -> None:
        """Have read refer to the screens links name, the last of them alone for a relation that leads to one."""
        screens = [read.records_read.screen_referenced({"path": LinkText(link).path.rsplit("/", 1)[-1]}) for link in links]
        setattr(read, self.attribute, screens if self.many else next(reversed(screens), None))

    def taken(self, moved: MovedInGraph, node: PersistentNode, links: list[str]) -> None:
        """Have the knowledge graph's node lead to the screens links name, and the model's node hold them."""
        graph_node = node._graph_node
        targets = [target for target in (self.target_of(node, LinkText(link).path) for link in links) if target is not None]
        targets = targets if self.many else targets[-1:]
        moved.links_given(graph_node, self.relation, targets, self.back)
        if hasattr(graph_node, self.attribute):
            setattr(graph_node, self.attribute, targets if self.many else next(iter(targets), None))

    def recorded(self, moved: MovedInGraph, part: Node) -> None:
        """Have part, a new node of the knowledge graph, lead to the screens it was made to refer to."""
        held = getattr(part, self.attribute)
        moved.links_given(part, self.relation, held if self.many else [screen for screen in (held,) if screen is not None], self.back)

    def refused(self, node: PersistentNode, path: str) -> str:
        """Why node cannot refer to the screen at path: none is there, or it is a screen of another map, which no record
        of this one can name."""
        return super().refused(node, path) if self._nodes_at(node, path) == [] or self.target_of(node, path) else f"{path} is no screen of its own map"

    def _leads_to(self, node: PersistentNode, found: Node) -> bool:
        return super()._leads_to(node, found) and found.source is not None and found.source.file == node.change_file
