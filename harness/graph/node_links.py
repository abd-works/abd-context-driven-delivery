"""NodeLinks. The links of one relation a persistent node's source writes, added, taken out and put in another's place,
each checked before any line is written (``PersistentNode.linked``, ``unlinked``, ``relinked``), so one set of
operations edits every relation of every kind of node a format writes as links."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import TYPE_CHECKING, Any

from harness.graph.field_text import NotEditable
from harness.graph.kind_schema import KindSchema
from harness.graph.practice_node_types import NODE_TYPE_TABLES
from harness.guidance.node_tools import published_tool

if TYPE_CHECKING:
    from collections.abc import Mapping

    from harness.graph.graph import Node
    from harness.graph.moved_in_graph import MovedInGraph
    from harness.graph.persistent_node import PersistentNode
    from harness.graph.schema_rules import PracticeSchema

# A link a format writes to a node: its words, and the node's path after ``#``.
_WRITTEN = re.compile(r"^\[(?P<words>[^\]]+)\]\(#(?P<path>[^)\s#]+)\)$")
# What stands between the names of a link's words that name several levels of its path, as ``Story › Scenario``.
LEVEL_SEPARATOR = " › "
# The edits of a node's links, as its tools and the change log name them, each with the argument that names the link it
# takes out and the one that names the link it writes.
LINK_EDITS = {"link": ("", "target"), "unlink": ("target", ""), "relink": ("old", "new")}


class LinksReachingEdited:
    """Whether the links being edited reach a node another edit is making away with: one it is removing, whose links
    are taken out (*LinksToRemoved*) even when one is the last of a relation the schema requires, since nothing is left
    to lead it to, and the rule that requires it then says so of its holder; or one it is renaming or moving, whose
    links are led to its new path (*LinksToMoved*) even when another tool of the holder puts them in, as an
    interaction's screen sets its When→Then pair, since the link stays the one that tool put in, at the node's new
    path."""

    def __init__(self, name: str) -> None:
        self._held = ContextVar(name, default=False)

    @property
    def is_editing(self) -> bool:
        return self._held.get()

    @contextmanager
    def editing(self) -> Iterator[None]:
        token = self._held.set(True)
        try:
            yield
        finally:
            self._held.reset(token)


TAKING_OUT_LINKS_TO_REMOVED = LinksReachingEdited("taking_out_links_to_removed")
LEADING_LINKS_TO_MOVED = LinksReachingEdited("leading_links_to_moved")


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

    def led_to(self, path: str, names_before: list[str], names_now: list[str]) -> str:
        """This link led to path, the path an edit gave the node it names: a link to a path alone, the path; a link with
        words, those words naming path, each of the last levels they name (``LEVEL_SEPARATOR``, its last name the node
        itself) given the name the node at that level has now where they named it by the one it had (names_before and
        names_now, the node's name and those above it, the node's first), as ``[List Books › List every book](#...)``
        names a scenario and its story, so a rename or a move to another parent leaves no label naming the node as it
        was."""
        if not self.is_link:
            return path
        names = self.words.split(LEVEL_SEPARATOR)
        for level, (before, now) in enumerate(zip(names_before, names_now)):
            at = len(names) - 1 - level
            if at < 0:
                break
            if names[at] == before:
                names[at] = now
        return f"[{LEVEL_SEPARATOR.join(names)}](#{path})"


class RelationNotEditable(NotEditable):
    """A link edit names a relation this kind of node does not write as links: one the graph works out from the source,
    or one it has no tool for yet; or it puts in a link another of its tools writes (``WrittenLinks.put_in_by``), which
    an edit may only take out; the refusal says which, so the caller knows what to call."""

    part = "relation"
    parts_named_in = "linked_relations"


class LinkNotHeld(ValueError):
    """A link edit names a link the node does not write; the refusal names those it writes."""

    def __init__(self, node: PersistentNode, relation: str, link: str) -> None:
        held = ", ".join(node.link_fields[relation].held_by(node))
        super().__init__(f"{type(node).__name__} {node.name!r} has no {relation} link {link!r}; its {relation} links are {held or 'none'}")
        self.relation = relation
        self.link = link


class SeveralLinksHeld(ValueError):
    """An edit names by its target alone one of several links the node writes to it, told apart by what they say
    (``WrittenLinks.are_told_by_words``); the refusal names each, as the call is to name the one it means."""

    def __init__(self, node: PersistentNode, relation: str, link: str, held: list[str]) -> None:
        super().__init__(f"{type(node).__name__} {node.name!r} writes {len(held)} {relation} links to {link!r}: {', '.join(held)}; name the one you mean as it is written here")
        self.relation = relation
        self.link = link


class LinkNotWritable(ValueError):
    """A node is linked to a target its relation cannot lead to: a path no node is at, a node of a type its practice's
    schema does not name, a second node where the schema allows one, or one its kind refuses; the refusal says which."""

    def __init__(self, node: PersistentNode, relation: str, link: str, why: str) -> None:
        super().__init__(f"cannot link {type(node).__name__} {node.name!r} to {link!r} by {relation}: {why}")
        self.relation = relation
        self.link = link


class LinkRequired(ValueError):
    """An edit takes out the last link of a relation the schema requires its node to have
    (``PracticeSchema.requires``); the refusal gives the call that leads it elsewhere instead."""

    def __init__(self, node: PersistentNode, relation: str, link: str, why: str) -> None:
        super().__init__(f"cannot unlink {type(node).__name__} {node.name!r} from {link!r} by {relation}: {why}")
        self.relation = relation
        self.link = link


class WrittenLinks:
    """*WrittenLinks* is how a kind of node's formats write its links of relation: the fact that holds them, in their
    order, as each format writes it, and back, the relation each linked node records the node by, when the practice's
    reading records one. A kind whose links are kept another way, or that links only some of the nodes the schema
    allows, is a writer of its own that the ``written:`` block of its type in its practice's schema names
    (``links_written_as``)."""

    def __init__(self, relation: str, fact: str, back: str = "") -> None:
        self.relation = relation
        self.fact = fact
        self.back = back

    # The tool that puts its links in, when another than the node's own ``link`` and ``relink`` does, such as a screen's
    # set_interaction_pair for an interaction's When→Then pair: its link edits may only take them out.
    put_in_by = ""

    def held_by(self, node: PersistentNode) -> list[str]:
        """Each link of the relation node's source writes, as the knowledge graph holds it."""
        return self.written_in(node._graph_node)

    # Whether a node may write several links to one node, told apart by what they say, such as the arrows `asks` and
    # `tells` from one class to another; else it is linked to each node once.
    are_told_by_words = False

    def held_named(self, node: PersistentNode, written: str) -> list[str]:
        """The links node writes that written, a caller's link, names: each to the node it leads to."""
        path = self.named_by(node, written)
        return [link for link in self.held_by(node) if self.path_of(node, link) == path]

    def path_of(self, node: PersistentNode, link: str) -> str:
        """The path of the node link, one node writes, leads to: the path the link names, for a link written to a path."""
        return LinkText(link).path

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
        """The node at path the relation may lead to from node, of a practice the graph has open; none when none is, or
        when one file writes two there (``_told_apart``)."""
        return self._told_apart([found for found in self._nodes_at(node, path) if self._leads_to(node, found)])

    def target_for_type(self, holder: PersistentNode, node_type: str, path: str) -> Node | None:
        """The node at path the relation may lead to from a node of node_type, one holder is being given or holds, so it
        need not be on the graph yet; none when none is, or when one file writes two there (``_told_apart``)."""
        return self._told_apart([found for found in self._nodes_at(holder, path) if self._leads_from(holder, node_type, found)])

    def _told_apart(self, held: list[Node]) -> Node | None:
        """The first of held, nodes at one path the relation may lead to; none when one file writes two of them, siblings
        of one name that no path tells apart (``PracticeNodes.node_at_path``)."""
        written = [(found.practice.key, found.source_file) for found in held]
        return held[0] if held and len(written) == len(set(written)) else None

    def text_of(self, target: Node) -> str:
        """The link to target, as the formats write one."""
        return f"[{target.name}](#{target.path})"

    def text_from(self, node: PersistentNode, target: Node) -> str:
        """The link node writes to target, as its formats write one: the link to target for links written alike from
        every node."""
        return self.text_of(target)

    def refused(self, node: PersistentNode, path: str) -> str:
        """Why node cannot be linked to the node at path; empty when it can. A graph that has no practice open that holds
        a node of a type the relation leads to cannot tell, so it refuses none, as a read of the link joins none."""
        return "" if self.target_of(node, path) is not None else self._refused_by_type(node, node._graph_node.type, path)

    def refused_for_type(self, holder: PersistentNode, node_type: str, path: str) -> str:
        """Why a node of node_type, one holder is being given or holds (``target_for_type``), cannot be linked to the node
        at path, as ``refused`` says it of one on the graph; empty when it can."""
        return "" if self.target_for_type(holder, node_type, path) is not None else self._refused_by_type(holder, node_type, path)

    def _refused_by_type(self, node: PersistentNode, node_type: str, path: str) -> str:
        """Why the relation cannot lead a node of node_type to what is at path: nothing, or a node of another type."""
        if not self._is_read(node, node_type):
            return ""
        found = self._nodes_at(node, path)
        if not found:
            return f"no node is at {path!r}"
        schema = node._graph_node.schema
        return f"the {schema.key} schema links {self.relation} to a {self._types_said(schema, node_type)}, and {path} is a {found[0].type_label}"

    def refused_as_second(self, node: PersistentNode, path: str) -> str:
        """Why a link to the node at path cannot be written beside those node writes: its schema lets the relation lead
        to one node, and it leads to another; it gives the call that puts the new one in its place. Empty when it can."""
        held = self.held_by(node)
        if not held or path in [self.path_of(node, link) for link in held] or not self.leads_to_one(node._graph_node):
            return ""
        return (
            f"its {self.relation} leads to {', '.join(held)} already, and the {node._graph_node.practice.key} schema lets it lead to one node; "
            f"to put this one in its place, relink it: {self._relink_call(node, self.path_of(node, held[0]), path)}"
        )

    def refused_as_last(self, node: PersistentNode, path: str) -> str:
        """Why the link to the node at path cannot be taken out: the schema requires the relation of node
        (``PracticeSchema.requires``), and no other node is left that it leads to; it gives the call that leads it to
        another instead. Empty when it can."""
        kind = node._graph_node
        if not kind.schema.requires(kind, self.relation) or any(left.path != path for left in self.led_to(kind)):
            return ""
        other = f"another {self._types_said(kind.schema, kind.type)}"
        return (
            f"it is the last, and the {kind.practice.key} schema requires one; to lead it to {other}, relink it: "
            f"{self._relink_call(node, path, f'<the path of {other}>')}"
        )

    def led_to(self, node: Node) -> list[Node]:
        """Each node the relation leads node, one of the knowledge graph, to."""
        return [edge.child for edge in node.practice.reading.in_graph.edge_index.from_parent(self.relation, node)]

    def _relink_call(self, node: PersistentNode, old: str, new: str) -> str:
        """The call that has the relation lead node to the one at new in the place of the one at old."""
        call = {"file": node.change_file, "read_path": node._graph_node.path, "relation": self.relation, "old": old, "new": new}
        return f"{published_tool(type(node), 'relink')} {json.dumps(call, ensure_ascii=False)}"

    def types_for(self, schema: PracticeSchema, node_type: str) -> tuple[str, ...]:
        """The types the relation may lead a node of node_type to, as schema, its practice's, says
        (``PracticeSchema.linked_types``); links the schema does not write on that type name them themselves."""
        return schema.linked_types(node_type, self.relation)

    def _types_said(self, schema: PracticeSchema, node_type: str) -> str:
        """The types the relation may lead a node of node_type to, said for a person."""
        labels = dict.fromkeys(NODE_TYPE_TABLES.label_of(named) for named in self.types_for(schema, node_type))
        return " or a ".join(labels) or "node of no type"

    def _leads_to(self, node: PersistentNode, found: Node) -> bool:
        return self._leads_from(node, node._graph_node.type, found)

    def _leads_from(self, node: PersistentNode, node_type: str, found: Node) -> bool:
        return found.is_one_of(self.types_for(node._graph_node.schema, node_type))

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
        """Every node at path: a method's parameter can stand at a class's path, so the node the relation leads to is told
        by its type, not by being alone there."""
        return [found for practice in opened for found in practice.reading.in_graph.nodes_at_path(path)]

    def _is_read(self, node: PersistentNode, node_type: str) -> bool:
        """Whether the graph has a practice open that holds nodes of a type the relation leads a node of node_type to."""
        types = set(self.types_for(node._graph_node.schema, node_type))
        return any(types & practice.reading.in_graph.rule_run.schema.types for practice in node.persisted_on.practices.opened.values())


# A ``written:`` entry that names a writer with the field it writes, ``DomainTermLinks(domain_terms)``, or with none, for
# links no field holds by the paths they lead to, which the graph joins as a read of the file did: ``ModelLinks()``.
_WRITER_NAMED = re.compile(r"^([A-Z]\w*)\((\w*)\)$")


class WriterNotDeclared(LookupError):
    """A schema's ``written:`` block names a writer the practice's reading does not declare (``link_writers``)."""


def links_written_as(relation: str, written: str, writers: Mapping[str, type[WrittenLinks]]) -> WrittenLinks:
    """How a node's files write the links of relation, as its schema's ``written:`` block says (``SchemaType.written``):
    the field written holds them, each a link to the path of the node it leads to, or the writer written names, one of
    writers, writes them in the field it names."""
    named = _WRITER_NAMED.match(written)
    if named is None:
        return WrittenLinks(relation, written)
    writer = writers.get(named.group(1))
    if writer is None:
        raise WriterNotDeclared(f"the schema writes {relation} by {named.group(1)}, which no reading of its practice declares; it declares {', '.join(writers) or 'none'}")
    return writer(relation, named.group(2))


class JoinedLinks(WrittenLinks):
    """*JoinedLinks* are links a node's file writes in words of its own, such as a link to a heading of another document or
    a member's type, so no fact holds them by the paths they lead to: the node holds those the knowledge graph joins it to
    by the relation, as a read of its file joined them."""

    def held_by(self, node: PersistentNode) -> list[str]:
        """A link to each node the graph joins node to by the relation, in their order."""
        return [self.text_of(target) for target in self.led_to(node._graph_node)]


def links_relinked(links: list[str], path: str, put_in: str, path_of: Callable[[str], str] | None = None) -> list[str]:
    """links with put_in in the place of the first link to path, and every other link to path or to put_in's path taken
    out, so the list holds one link to each path; path_of tells the path a link leads to, the path it names when none
    is given."""
    path_of = path_of or (lambda link: LinkText(link).path)
    target, left = path_of(put_in), []
    for link in links:
        if path_of(link) not in (path, target):
            left.append(link)
        elif put_in not in left:
            left.append(put_in)
    return left


class LinkEdit:
    """*LinkEdit* is one edit of the links node's source writes of relation: the link taken_out names taken out, and the
    one put_in names written, in its place when the edit takes one out, else last. A link is named by its node's path or
    written whole (*LinkText*). Each path is linked once, unless its links are told apart by their words
    (``WrittenLinks.are_told_by_words``)."""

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
        """This edit, refused when its kind does not write the relation as links (*RelationNotEditable*), the schema gives
        the node's type no link of it (*LinkNotWritable*), it writes no
        link the edit takes out (*LinkNotHeld*), it writes several the edit could mean (*SeveralLinksHeld*), it leaves the node with none of a relation the schema requires
        (*LinkRequired*), or the one it puts in leads where the relation cannot (*LinkNotWritable*)."""
        if self._relation not in self._node.link_fields and self._relation in KindSchema(type(self._node)).written():
            raise LinkNotWritable(self._node, self._relation, self._taken_out or self._put_in.written, self._refused_of_type())
        put_in_by_another = self._put_in.path and self._relation not in self._node.linked_relations and not LEADING_LINKS_TO_MOVED.is_editing
        if self._relation not in self._node.link_fields or put_in_by_another:
            raise RelationNotEditable(self._node, self._relation)
        named = self._links.held_named(self._node, self._taken_out) if self._taken_out else []
        if self._taken_out and not named and not self._led_with_its_node():
            raise LinkNotHeld(self._node, self._relation, self._taken_out)
        if len(named) > 1 and self._links.are_told_by_words:
            raise SeveralLinksHeld(self._node, self._relation, self._taken_out, named)
        path = self._put_in.path
        if self._taken_out and not path and not TAKING_OUT_LINKS_TO_REMOVED.is_editing and (why := self._links.refused_as_last(self._node, self._path_out)):
            raise LinkRequired(self._node, self._relation, self._taken_out, why)
        why = self._links.refused(self._node, path) if path else ""
        if not why and path and not self._taken_out:
            why = self._links.refused_as_second(self._node, path)
        if why:
            raise LinkNotWritable(self._node, self._relation, self._put_in.written, why)
        return self

    def _led_with_its_node(self) -> bool:
        """Whether the link taken out is one the knowledge graph joins from the words of the node's file
        (*JoinedLinks*), which a rename or a move of the node it reaches is leading to its new path (*LinksToMoved*):
        the graph already leads it to the path put in, with its node, while the file still names the old one."""
        return LEADING_LINKS_TO_MOVED.is_editing and bool(self._put_in.path) and bool(self._links.held_named(self._node, self._put_in.written))

    def _refused_of_type(self) -> str:
        """Why no node of the node's type holds a link of the relation, though its kind edits those of another type of
        node, as DDD's kind edits those of every building block: the relations the schema writes of its type."""
        kind = self._node._graph_node
        held = list(self._node.link_fields)
        return f"the {kind.practice.key} schema gives a {kind.type_label} no {self._relation}; it gives it {' and '.join(held) or 'no link'}"

    def made_on(self, links: list[str]) -> list[str]:
        """links, those a source writes, as the edit leaves them."""
        if self._links.are_told_by_words:
            return self._made_by_words(links)
        if not self._taken_out:
            return links if self._put_in.path in self._paths(links) else [*links, self._text_in]
        if not self._put_in.path:
            return [link for link in links if self._links.path_of(self._node, link) != self._path_out]
        return links_relinked(links, self._path_out, self._text_in, lambda link: self._links.path_of(self._node, link))

    def _made_by_words(self, links: list[str]) -> list[str]:
        """links as the edit leaves them where links to one node are told apart by what they say: the one link it names
        whole taken out, or written as the one put in, and every other link to that node left."""
        put_in = self._text_in if self._put_in.path else ""
        left = []
        for link in links:
            if link != self._taken_out:
                left.append(link)
            elif put_in and (put_in == link or put_in not in links):
                left.append(put_in)
        return left if not put_in or put_in in left else [*left, put_in]

    def is_made_on(self, links: list[str]) -> bool:
        """Whether links, those a source writes, are already as the edit leaves them."""
        if self._links.are_told_by_words:
            return self._made_by_words(links) == links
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
        return self._node.link_fields[self._relation]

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
        return self._links.text_from(self._node, target) if target is not None else f"[{self._put_in.path}](#{self._put_in.path})"

    def _paths(self, links: list[str]) -> list[str]:
        return [self._links.path_of(self._node, link) for link in links]
