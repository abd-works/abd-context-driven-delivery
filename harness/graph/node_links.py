"""NodeLinks. The links of one relation a persistent node's source writes, added, taken out and put in another's place,
each checked before any line is written (``PersistentNode.linked``, ``unlinked``, ``relinked``), so one set of
operations edits every relation of every kind of node a format writes as links."""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING, Any

from harness.graph.field_text import NotEditable
from harness.graph.practice_node_types import NODE_TYPE_TABLES
from harness.guidance.node_tools import published_tool

if TYPE_CHECKING:
    from collections.abc import Mapping

    from harness.graph.graph import Node
    from harness.graph.moved_in_graph import MovedInGraph
    from harness.graph.persistent_node import PersistentNode

# A link a format writes to a node: its words, and the node's path after ``#``.
_WRITTEN = re.compile(r"^\[(?P<words>[^\]]+)\]\(#(?P<path>[^)\s#]+)\)$")
# The edits of a node's links, as its tools and the change log name them, each with the argument that names the link it
# takes out and the one that names the link it writes.
LINK_EDITS = {"link": ("", "target"), "unlink": ("target", ""), "relink": ("old", "new")}


class LinkText:
    """*LinkText* is a link to a node as a caller or a format writes it: a markdown link whose target is ``#`` and the
    node's path, ``[Browse Books](#shop/browse-books)``, or the path alone."""

    def __init__(self, written: str) -> None:
        self.written = written.strip()
        found = _WRITTEN.match(self.written)
        self.is_link = found is not None
        self.words = found.group("words").strip() if found is not None else ""
        # What it names: the path its target holds; its own text when it is no link to a path, as a key written alone.
        self.path = found.group("path") if found is not None else self.written


class RelationNotEditable(NotEditable):
    """A link edit names a relation this kind of node does not write as links: one another of its tools edits, one the
    graph works out from the source, or one it has no tool for yet; the refusal says which, so the caller knows what to
    call."""

    part = "relation"
    parts_named_in = "editable_links"


class LinkNotHeld(ValueError):
    """A link edit names a link the node does not write; the refusal names those it writes."""

    def __init__(self, node: PersistentNode, relation: str, link: str) -> None:
        held = ", ".join(node.editable_links[relation].held_by(node))
        super().__init__(f"{type(node).__name__} {node.name!r} has no {relation} link {link!r}; its {relation} links are {held or 'none'}")
        self.relation = relation
        self.link = link


class LinkNotWritable(ValueError):
    """A node is linked to a target its relation cannot lead to: a path no node is at, a node of a type its practice's
    schema does not name, a second node where the schema allows one, or one its kind refuses; the refusal says which."""

    def __init__(self, node: PersistentNode, relation: str, link: str, why: str) -> None:
        super().__init__(f"cannot link {type(node).__name__} {node.name!r} to {link!r} by {relation}: {why}")
        self.relation = relation
        self.link = link


class WrittenLinks:
    """*WrittenLinks* is how a kind of node's formats write its links of relation: the fact that holds them, in their
    order, as each format writes it, and back, the relation each linked node records the node by, when the practice's
    reading records one. A kind whose links are kept another way, or that links only some of the nodes the schema
    allows, names a class of its own (``PersistentNode.editable_links``)."""

    def __init__(self, relation: str, fact: str, back: str = "") -> None:
        self.relation = relation
        self.fact = fact
        self.back = back

    def held_by(self, node: PersistentNode) -> list[str]:
        """Each link of the relation node's source writes, as the knowledge graph holds it."""
        return self.written_in(node._graph_node)

    def written_in(self, read: Any) -> list[str]:
        """Each link of the relation read writes, a node of the graph or one a format's adapter read."""
        return list((read.get_fact(self.fact) if read.has_fact(self.fact) else getattr(read, self.fact, None)) or [])

    def write_in(self, read: Any, links: list[str]) -> None:
        """Have read, the node as a format's adapter read it, write links."""
        setattr(read, self.fact, links)

    def taken(self, moved: MovedInGraph, node: PersistentNode, links: list[str]) -> None:
        """Have the knowledge graph's node hold links and lead to the node each names, as a read of its source gives it."""
        moved.fact_given(node._graph_node, self.fact, links)
        targets = [target for target in (self.target_of(node, LinkText(link).path) for link in links) if target is not None]
        moved.links_given(node._graph_node, self.relation, targets, self.back)

    def leads_to_one(self, node: Node) -> bool:
        """Whether the schema of node, one of the knowledge graph, lets it hold one link of the relation, never two."""
        return node.schema.leads_to_one(node.type, self.relation)

    def named_by(self, node: PersistentNode, written: str) -> str:
        """The path of the link of node that written names, a caller's text for it."""
        return LinkText(written).path

    def target_of(self, node: PersistentNode, path: str) -> Node | None:
        """The node at path the relation may lead to from node, of a practice the graph has open; none when none is."""
        return next((found for found in self._nodes_at(node, path) if self._leads_to(node, found)), None)

    def text_of(self, target: Node) -> str:
        """The link to target, as the formats write one."""
        return f"[{target.name}](#{target.path})"

    def refused(self, node: PersistentNode, path: str) -> str:
        """Why node cannot be linked to the node at path; empty when it can. A graph that has no practice open that holds
        a node of a type the relation leads to cannot tell, so it refuses none, as a read of the link joins none."""
        if self.target_of(node, path) is not None or not self._is_read(node):
            return ""
        found = self._nodes_at(node, path)
        if not found:
            return f"no node is at {path!r}"
        kind = node._graph_node
        allowed = " or a ".join(NODE_TYPE_TABLES.label_of(node_type) for node_type in self._types(node)) or "node of no type"
        return f"the {kind.practice.key} schema links {self.relation} to a {allowed}, and {path} is a {found[0].type_label}"

    def _types(self, node: PersistentNode) -> tuple[str, ...]:
        kind = node._graph_node
        return kind.schema.linked_types(kind.type, self.relation)

    def _leads_to(self, node: PersistentNode, found: Node) -> bool:
        return not set(self._types(node)).isdisjoint(found.schema.types_it_is(found.type))

    def _nodes_at(self, node: PersistentNode, path: str) -> list[Node]:
        """The node each open practice of the graph holds at path, once the graph has read what holds it: a graph opened by
        names has read a story of the story map but not yet the scenarios file its steps are in."""
        graph = node.persisted_on
        opened = list(graph.practices.opened.values())
        found = self._held_at(opened, path)
        if found:
            return found
        for practice in opened:
            graph.reads.open_path(practice.key, path)
        return self._held_at(opened, path)

    def _held_at(self, opened: list[Any], path: str) -> list[Node]:
        return [found for found in (practice.reading.in_graph.node_at_path(path) for practice in opened) if found is not None]

    def _is_read(self, node: PersistentNode) -> bool:
        """Whether the graph has a practice open that holds nodes of a type the relation leads to."""
        types = set(self._types(node))
        return any(types & practice.reading.in_graph.rule_run.schema.types for practice in node.persisted_on.practices.opened.values())


def links_relinked(links: list[str], path: str, put_in: str) -> list[str]:
    """links with put_in in the place of the first link to path, and every other link to path or to put_in's path taken
    out, so the list holds one link to each path."""
    target, left = LinkText(put_in).path, []
    for link in links:
        if LinkText(link).path not in (path, target):
            left.append(link)
        elif put_in not in left:
            left.append(put_in)
    return left


class LinkEdit:
    """*LinkEdit* is one edit of the links node's source writes of relation: the link taken_out names taken out, and the
    one put_in names written, in its place when the edit takes one out, else last. A link is named by its node's path or
    written whole (*LinkText*). Each path is linked once."""

    def __init__(self, node: PersistentNode, relation: str, taken_out: str = "", put_in: str = "") -> None:
        self._node = node
        self._relation = relation
        self._taken_out = taken_out
        self._put_in = LinkText(put_in)

    @classmethod
    def from_arguments(cls, node: PersistentNode, operation: str, arguments: Mapping[str, Any]) -> LinkEdit:
        """The edit of node operation makes, one of ``LINK_EDITS``, with the arguments its tool takes."""
        taken_out, put_in = LINK_EDITS[operation]
        return cls(node, arguments["relation"], arguments.get(taken_out, ""), arguments.get(put_in, ""))

    def checked(self) -> LinkEdit:
        """This edit, refused when its kind does not write the relation as links (*RelationNotEditable*), it writes no
        link the edit takes out (*LinkNotHeld*), or the one it puts in leads where the relation cannot
        (*LinkNotWritable*)."""
        if self._relation not in self._node.editable_links:
            raise RelationNotEditable(self._node, self._relation)
        if self._taken_out and self._path_out not in self._paths(self._links.held_by(self._node)):
            raise LinkNotHeld(self._node, self._relation, self._taken_out)
        why = (self._links.refused(self._node, self._put_in.path) or self._refused_as_second()) if self._put_in.path else ""
        if why:
            raise LinkNotWritable(self._node, self._relation, self._put_in.written, why)
        return self

    def _refused_as_second(self) -> str:
        """Why the link put in cannot be written beside those the node writes: its schema lets the relation lead to one
        node, and it leads to another; it gives the call that puts the new one in its place. Empty when it can, and for
        one put in another's place."""
        node = self._node._graph_node
        held = self._links.held_by(self._node)
        if self._taken_out or not held or self._put_in.path in self._paths(held) or not self._links.leads_to_one(node):
            return ""
        return (
            f"its {self._relation} leads to {', '.join(held)} already, and the {node.practice.key} schema lets it lead to one node; "
            f"to put this one in its place, relink it: {self._relink_of(LinkText(held[0]).path)}"
        )

    def _relink_of(self, held: str) -> str:
        """The call of the node's tool that puts the link put in, in the place of the one to the node at held."""
        node = self._node
        arguments = {"file": node.file, "read_path": node.read_path, "relation": self._relation, "old": held, "new": self._put_in.path}
        return f"{published_tool(type(node), 'relink')} {json.dumps(arguments, ensure_ascii=False)}"

    def made_on(self, links: list[str]) -> list[str]:
        """links, those a source writes, as the edit leaves them."""
        if not self._taken_out:
            return links if self._put_in.path in self._paths(links) else [*links, self._text_in]
        if not self._put_in.path:
            return [link for link in links if LinkText(link).path != self._path_out]
        return links_relinked(links, self._path_out, self._text_in)

    def is_made_on(self, links: list[str]) -> bool:
        """Whether links, those a source writes, are already as the edit leaves them."""
        paths = self._paths(links)
        gone = not self._taken_out or self._path_out == self._put_in.path or self._path_out not in paths
        return gone and (not self._put_in.path or self._put_in.path in paths)

    def write_in(self, read: Any) -> None:
        """Make the edit on read, the node as a format's adapter read it."""
        self._links.write_in(read, self.made_on(self._links.written_in(read)))

    def is_written_in(self, read: Any) -> bool:
        """Whether read, the node as a format's adapter read it, is already as the edit leaves it."""
        return self.is_made_on(self._links.written_in(read))

    def taken(self, moved: MovedInGraph) -> None:
        """Have the knowledge graph take the edit."""
        self._links.taken(moved, self._node, self.made_on(self._links.held_by(self._node)))

    @property
    def _links(self) -> WrittenLinks:
        return self._node.editable_links[self._relation]

    @property
    def _path_out(self) -> str:
        return self._links.named_by(self._node, self._taken_out)

    @property
    def _text_in(self) -> str:
        """The link put in, as it is given, or as the formats write one to the node at the path given; a path no node is at
        names itself, as when the node was renamed since a change waiting in the log was made."""
        if self._put_in.is_link:
            return self._put_in.written
        target = self._links.target_of(self._node, self._put_in.path)
        return self._links.text_of(target) if target is not None else f"[{self._put_in.path}](#{self._put_in.path})"

    def _paths(self, links: list[str]) -> list[str]:
        return [LinkText(link).path for link in links]
