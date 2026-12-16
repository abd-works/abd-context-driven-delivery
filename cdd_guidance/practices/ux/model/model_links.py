"""ModelLinks of UX. The links a UX map writes to the headings of classes in the domain model: a screen's domain terms,
each a link to a class's heading, and a Story Demo control's bound property, a link to a class's heading whose term is
the property's name. No field holds them by the path of the node they lead to, so the UX schema names these writers in
its ``written:`` blocks, and every link edit and removal of the graph writes them through one of them
(``PersistentNode.link_fields``): a class or property removed takes its link out of the UX map that names it."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from harness.graph.node_links import LinkText, WrittenLinks

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.moved_in_graph import MovedInGraph
    from harness.graph.persistent_node import PersistentNode


class _HeadingLinks(WrittenLinks):
    """Links of relation held in fact as the UX map writes them, each to a heading of the domain model, told by the node
    of the model it leads to (``_led_to``); one no node of the model is at any more leads to the path it names."""

    def __init__(self, relation: str, fact: str) -> None:
        super().__init__(relation, fact)

    def held_by(self, node: PersistentNode) -> list[str]:
        return self.written_in(node._graph_node)

    def path_of(self, node: PersistentNode, link: str) -> str:
        led = self._led_to(node._graph_node, link)
        return led[0].path if led else LinkText(link).path

    def taken(self, moved: MovedInGraph, node: PersistentNode, links: list[str]) -> None:
        """Have the knowledge graph's node hold links, and lead to the nodes of the model they name, as a read gives it."""
        graph_node = node._graph_node
        moved.fact_given(graph_node, self.fact, self._value(links))
        graph_node.practice.reading.model_links_followed(graph_node, self.fact)

    def write_in(self, read: Any, links: list[str]) -> None:
        setattr(read, self.fact, self._value(links))

    def _value(self, links: list[str]) -> Any:
        return list(links)

    def _led_to(self, node: Node, link: str) -> list[Node]:
        raise NotImplementedError


class DomainTermLinks(_HeadingLinks):
    """A screen's domain terms: each a link to the heading of a class of the domain model, which it leads to."""

    def _led_to(self, node: Node, link: str) -> list[Node]:
        return node.practice.reading.classes_named(node, link)


class BoundPropertyLinks(_HeadingLinks):
    """A Story Demo control's bound property: one link to a class's heading, which leads to that class's property its
    term names, held as text, empty when it links none."""

    def written_in(self, read: Any) -> list[str]:
        held = read.get_fact(self.fact) if hasattr(read, "has_fact") and read.has_fact(self.fact) else getattr(read, self.fact, "")
        return [held] if held else []

    def _value(self, links: list[str]) -> Any:
        return links[0] if links else ""

    def _led_to(self, node: Node, link: str) -> list[Node]:
        return node.practice.reading.properties_named(node, link)
