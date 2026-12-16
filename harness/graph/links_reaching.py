"""LinksReaching. The links that reach a node a node tool edits, or a node under it, from nodes the edit leaves where
they are, wherever those nodes are written, each one its holder's kind writes as a link: a UX screen's link to a
scenario, a scenario step's link to a DDD class, a BDD describe's link to the class it describes. A removal takes each
out (*LinksToRemoved*) and a rename or a move leads each to the node's new path (*LinksToMoved*), each through the
holder's own link edit, so one way serves every practice and every schema. The links are found from the knowledge
graph's own edges, and each is written through the field of its holder that writes it (``PersistentNode.link_fields``),
as its kind or its schema's ``written:`` block says, whatever tool sets that field."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from harness.annotations.name import Name
from harness.agent_tools.tool_call import ToolCall
from harness.graph.file_lines import bytes_at, long_path
from harness.graph.graph_sources import GraphSources

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.graph.persistent_node import PersistentNode


class ReachingLink(NamedTuple):
    """One link that reaches a node an edit takes in: the kind of node that writes it, the holder as the graph holds it
    and the file and path its tools name it by, read before the edit, since an edit may read the holder's file again,
    the link's relation, and the node it leads to."""

    kind: type[PersistentNode]
    holder: Node
    file: str
    path: str
    relation: str
    target: Node

    @property
    def standing(self) -> PersistentNode | None:
        """The holder as its kind stands on the node the graph holds now, as the graph reads its links: the node read
        before the edit, or the one an edit that read its file again put at its path there; none when the graph holds no
        such node there any more, as when a person renamed it in the file since the graph read it."""
        holder = self._held_now()
        if holder is None:
            return None
        return holder if isinstance(holder, self.kind) else self.kind.from_graph_node(holder, holder.practice)

    def _held_now(self) -> Node | None:
        in_graph = self.holder.practice.reading.in_graph
        if in_graph.node(self.holder.node_id) is self.holder:
            return self.holder
        now = [node for node in in_graph.nodes_at_path(self.path) if node.source is not None and node.source.file == self.file and node.type == self.holder.type]
        return now[0] if len(now) == 1 else None

    @property
    def written(self) -> str:
        """The link the holder writes to the node it reaches, as its kind holds it (``WrittenLinks.held_named``)."""
        standing = self.standing
        return next(iter(standing.link_fields[self.relation].held_named(standing, self.target.path)), "") if standing is not None else ""

    def holder_loaded(self, call: ToolCall, graph: Graph) -> PersistentNode:
        """The holder, loaded as its tools load it, on graph, the graph of the node edited: by call when graph is the
        graph of the session call works in, as for every node tool; else as graph holds it (``PersistentNode.held_on``),
        since loaded by call an edit on a graph of its own would write its links on the session's, and an edit refused
        could not put them back."""
        if call.session.session_graph.graph is graph:
            return self.kind.load(self.file, self.path, call=call)
        return self.kind.held_on(graph, self.file, self.path)


class LinksReaching:
    """*LinksReaching* are the links that reach node, which a node tool is about to edit, or a node under it, from nodes
    outside them, each written by its holder's kind as a link (``reaching``)."""

    def __init__(self, node: PersistentNode) -> None:
        self._node = node
        self._graph: Graph = node.persisted_on

    @property
    def graph(self) -> Graph:
        """The knowledge graph the edit is made on."""
        return self._graph

    @property
    def reaching(self) -> list[ReachingLink]:
        """Each link, once: an edge that reaches the node or one under it from a node outside them, which is not the edge
        that places that node under its parent, of a relation the holder's kind writes as links. On a graph opened by
        names, the files not read yet that write a link to one of them are read first, so a link in a file nobody opened
        is found too."""
        taken_in = self.taken_in()
        self._linking_files_read(taken_in)
        ids = {id(node) for node in taken_in}
        found: dict[tuple[int, str, str], ReachingLink] = {}
        for practice in list(self._graph.practices.opened.values()):
            index = practice.reading.in_graph.edge_index
            for target in taken_in:
                placing = index.direct_edge(target)
                for edge in index.reaching(target):
                    if id(edge.parent) in ids or edge is placing:
                        continue
                    kind = kind_writing(edge.parent, edge.kind, target.path)
                    if kind is not None:
                        found.setdefault((id(edge.parent), edge.kind, target.path), ReachingLink(kind, edge.parent, edge.parent.source.file, edge.parent.path, edge.kind, target))
        return list(found.values())

    def taken_in(self) -> list[Node]:
        """The nodes the edit takes in (``starts``) and every node under them, each once, as the knowledge graph holds
        them; none when the graph holds no node for the one edited."""
        starts = self.starts()
        if not starts:
            return []
        index = starts[0].practice.reading.in_graph.edge_index
        found: dict[int, Node] = {}
        pending = list(starts)
        while pending:
            node = pending.pop()
            if id(node) in found:
                continue
            found[id(node)] = node
            pending.extend(index.direct_children(node))
        return list(found.values())

    def starts(self) -> list[Node]:
        """The nodes whose paths the edit changes, or takes out, above any under them: the node edited, as the knowledge
        graph holds it."""
        start = self._held_node()
        return [start] if start is not None else []

    def _held_node(self) -> Node | None:
        """The node of the knowledge graph the edit is made on: the one the node stands on, or, for a node of a model
        opened apart from the graph, as a story map's, the one the graph holds at its path in its file."""
        node = self._node._graph_node
        if node.practice is not None:
            return node
        kind = type(self._node)
        in_graph = self._graph.practices.of(kind.practice_class).reading.in_graph
        file = self._node.change_file
        in_file = [held for held in in_graph.nodes_at_path(self._node.change_path) if held.source is not None and held.source.file == file]
        of_kind = [held for held in in_file if kind.loads_type(held.type)]
        # A step of a model opened apart is a Step, which the graph holds as its When or Then: alone at its path there.
        return of_kind[0] if of_kind else in_file[0] if len(in_file) == 1 else None

    def _linking_files_read(self, nodes: list[Node]) -> None:
        """On a graph opened by names, read each file it has not read that writes a link to one of nodes: by its path
        after ``#``, or by the anchor its name gives a heading, as a scenario links a class of a model document."""
        reads = self._graph.reads
        if not reads.opened_by_names or not nodes:
            return
        wanted = re.compile(b"|".join(re.escape(each.encode("utf-8")) for each in _link_targets(nodes)), re.IGNORECASE)
        unread = [file for file in GraphSources(self._graph).files if not reads.has_read(file)]
        reads.open_files([file for file in unread if _writes(file, wanted)])


def kind_writing(holder: Node, relation: str, target: str) -> type[PersistentNode] | None:
    """The kind of node whose tools load holder and write its link of relation to the node at target; none when holder
    writes no such link: no kind of its practice writes the relation as links, as for a scenario's place under its
    story, or the graph works the link out instead, as a class depends on the type of a member it holds."""
    if holder.practice is None or holder.source is None or holder.is_group:
        return None
    if relation not in holder.schema.written_links(holder.type):
        return None
    kinds = [kind for kind in holder.practice.node_tools.toolset_classes() if hasattr(kind, "loads_type")]
    # The kind the graph read it as first, as a markdown step is a step; else the kind whose tools name its type.
    kind = next((kind for kind in kinds if isinstance(holder, kind)), None) or next((kind for kind in kinds if kind.loads_type(holder.type)), None)
    if kind is None:
        return None
    standing = holder if isinstance(holder, kind) else kind.from_graph_node(holder, holder.practice)
    links = standing.link_fields.get(relation)
    return kind if links is not None and links.held_named(standing, target) else None


def _link_targets(nodes: list[Node]) -> list[str]:
    """What a link to each of nodes ends with: ``#`` and its path, or ``#`` and the anchor its name starts."""
    return sorted({target for node in nodes for target in (f"#{node.path})", f"#{Name(node.name).kebab}", f"#{node.name.lower().replace(' ', '-')}")})


def _writes(file: Path, wanted: re.Pattern[bytes]) -> bool:
    held = long_path(file)
    return held.is_file() and wanted.search(bytes_at(file)) is not None
