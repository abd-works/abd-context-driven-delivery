"""ModelLinks of UX. The links a UX map writes to the headings of classes in the domain model: a screen's domain terms,
each a link to a class's heading, and a Story Demo control's bound property, a link to a class's heading whose term is
the property's name. No field holds them by the path of the node they lead to, so the UX schema names these writers in
its ``written:`` blocks, and every link edit and removal of the graph writes them through one of them
(``PersistentNode.link_fields``): a class or property removed takes its link out of the UX map that names it."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from harness.graph.node_links import LinkText, WrittenLinks

from cdd_guidance.practices.stories.model.term_links import heading_target, is_written_under_a_heading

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

    def refused(self, node: PersistentNode, path: str) -> str:
        """Why node cannot be linked to the node at path, as every link says it, or because no model document writes it
        under a heading for the link to name: a class only code writes, read from its file with no model card."""
        why = super().refused(node, path)
        target = self.target_of(node, path) if not why else None
        if target is None or is_written_under_a_heading(self._headed(target)):
            return why
        return f"only code writes {target.path}, and a {self.relation} link names a class's heading in a model document; give the class a card in a model document first"

    def path_of(self, node: PersistentNode, link: str) -> str:
        led = self._led_to(node._graph_node, link)
        return led[0].path if led else LinkText(link).path

    def named_by(self, node: PersistentNode, written: str) -> str:
        """The path of the node of the model written leads to, a link to its heading as the UX map writes one, or the
        node's path."""
        return self.path_of(node, written)

    def target_of(self, node: PersistentNode, path: str) -> Node | None:
        """The node of the model path names: by its path, or by a link to its heading as the UX map writes one, which a
        caller may give a link tool as it reads in the map."""
        led = self._led_to(node._graph_node, path)
        return led[0] if len(led) == 1 else super().target_of(node, LinkText(path).path)

    def text_from(self, node: PersistentNode, target: Node) -> str:
        """The link node writes to target as the UX map writes it, a link to the heading that writes it in the domain
        model from the map's folder, which a read of the map follows (``_led_to``): a path link is followed by none, so
        a link tool that wrote one left the screen or the control joined to nothing (card 741197a3e3a9)."""
        return f"[{target.name}]({heading_target(node._graph_node, self._headed(target))})"

    def _headed(self, target: Node) -> Node:
        """The node whose heading the link to target names."""
        return target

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

    def _headed(self, target: Node) -> Node:
        """The class that holds target, a property, whose heading the link names."""
        return target.practice.reading.in_graph.edge_index.direct_parent(target)
