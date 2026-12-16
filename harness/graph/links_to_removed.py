"""LinksToRemoved. The links that reach a node a node tool removes, or a node under it, from a node the removal leaves,
wherever that node is written: a UX screen's link to a scenario, a scenario step's link to a DDD class, a nav
component's link to a screen of its own map. The removal takes each out through the holder's own link edit before it
takes the node out, in the same edit, so every file that held one is written and none is left naming a node nobody
holds (the person, 2026-12-15: "you remove a node, you remove its edges. FULL STOP", and "you remove its children, you
remove the children's edges. FULL STOP"). The links are found from the knowledge graph's own edges, and each is
written out through the field of its holder that writes it (``PersistentNode.link_fields``), as its kind or its
schema's ``written:`` block says, whatever tool sets that field, so one way serves every practice."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from harness.annotations.name import Name
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.graph.file_lines import bytes_at, long_path
from harness.graph.graph_sources import GraphSources
from harness.graph.node_links import TAKING_OUT_LINKS_TO_REMOVED

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.graph.persistent_node import PersistentNode


class HeldLink(NamedTuple):
    """One link a removal takes out: the kind of node that writes it, the file and path its tools name that node by,
    the link's relation, the path of the node being removed that it names, and the holder as the graph holds it."""

    kind: type[PersistentNode]
    file: str
    path: str
    relation: str
    target: str
    holder: Node

    def taken_out(self, call: ToolCall, graph: Graph) -> None:
        """Take the link out through its holder's ``unlink`` edit, the holder loaded as its tools load it, on graph, the
        graph of the node removed: by call when graph is the graph of the session call works in, as for every node
        tool; else as graph holds it (``PersistentNode.held_on``), since loaded by call a removal on a graph of its own
        wrote its links on the session's, and a removal refused could not put them back."""
        if call.session.session_graph.graph is graph:
            holder = self.kind.load(self.file, self.path, call=call)
        else:
            holder = self.kind.held_on(graph, self.file, self.path)
        holder.unlink(relation=self.relation, target=self.target)

    @property
    def is_held(self) -> bool:
        """Whether the holder still writes the link, as the graph holds it now."""
        return _kind_writing(self.holder, self.relation, self.target) is not None


class LinksToRemoved:
    """*LinksToRemoved* are the links that reach node, which a node tool is about to remove, or a node under it, from
    nodes the removal leaves, each written by its holder's kind as a link (``held``); ``taken_out`` takes each out."""

    def __init__(self, node: PersistentNode) -> None:
        self._node = node
        self._graph: Graph = node.persisted_on

    @property
    def held(self) -> list[HeldLink]:
        """Each link to take out, once: an edge that reaches a removed node from a node outside them, which is not the
        edge that places the removed node under its parent, of a relation the holder's kind writes as links. On a graph
        opened by names, the files not read yet that write a link to a removed node are read first, so a link in a file
        nobody opened is found too."""
        removed = self._removed()
        self._linking_files_read(removed)
        ids = {id(node) for node in removed}
        found: dict[tuple[int, str, str], HeldLink] = {}
        for practice in list(self._graph.practices.opened.values()):
            index = practice.reading.in_graph.edge_index
            for target in removed:
                placing = index.direct_edge(target)
                for edge in index.reaching(target):
                    if id(edge.parent) in ids or edge is placing:
                        continue
                    kind = _kind_writing(edge.parent, edge.kind, target.path)
                    if kind is not None:
                        found.setdefault((id(edge.parent), edge.kind, target.path), HeldLink(kind, edge.parent.source.file, edge.parent.path, edge.kind, target.path, edge.parent))
        return list(found.values())

    def taken_out(self, held: list[HeldLink]) -> list[tuple[HeldLink, Exception]]:
        """Take each link of held out through its holder's ``unlink`` edit, an edit of its own in the change log written
        in every format, never refused as the last link of a relation its schema requires, since the node it leads to is
        going. Each holder is loaded just before its edit, as an earlier edit may have read its file again. Answer each
        link whose holder its tools do not load by the file it is read from, with why: a Stories increment read from the
        thin slice, which its tools name by the story map, whose removal of a story takes the story's bullets out of
        the thin slice itself (``left_checked``). Only the failure the holder's kind declares for that
        (``PersistentNode.named_elsewhere``) leaves a link; any other stops the removal."""
        call = CALLS_BEING_ANSWERED.current or ToolCall({}, Path(self._graph.scope.folder))
        left = []
        with TAKING_OUT_LINKS_TO_REMOVED.taking_out():
            for link in held:
                try:
                    link.taken_out(call, self._graph)
                except link.kind.named_elsewhere as not_loaded:
                    left.append((link, not_loaded))
        return left

    def left_checked(self, left: list[tuple[HeldLink, Exception]]) -> None:
        """Refuse, with why its holder could not be loaded, a link of left that the removal itself has not taken out, so
        no link to the removed node is left without a word, and the removal is put back with it."""
        for link, not_loaded in left:
            if link.is_held:
                raise not_loaded

    def _removed(self) -> list[Node]:
        """The node and every node under it, each once, as the knowledge graph holds them; none when the graph holds no
        node for it."""
        start = self._held_node()
        if start is None:
            return []
        index = start.practice.reading.in_graph.edge_index
        found: dict[int, Node] = {}
        pending = [start]
        while pending:
            node = pending.pop()
            if id(node) in found:
                continue
            found[id(node)] = node
            pending.extend(index.direct_children(node))
        return list(found.values())

    def _held_node(self) -> Node | None:
        """The node of the knowledge graph the removal takes out: the one the node stands on, or, for a node of a model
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

    def _linking_files_read(self, removed: list[Node]) -> None:
        """On a graph opened by names, read each file it has not read that writes a link to one of removed: by its path
        after ``#``, or by the anchor its name gives a heading, as a scenario links a class of a model document."""
        reads = self._graph.reads
        if not reads.opened_by_names:
            return
        wanted = re.compile(b"|".join(re.escape(each.encode("utf-8")) for each in _link_targets(removed)), re.IGNORECASE)
        unread = [file for file in GraphSources(self._graph).files if not reads.has_read(file)]
        reads.open_files([file for file in unread if _writes(file, wanted)])


def _kind_writing(holder: Node, relation: str, target: str) -> type[PersistentNode] | None:
    """The kind of node whose tools load holder and write its link of relation to the node at target; none when holder
    writes no such link: no kind of its practice writes the relation as links, as for a scenario's place under its
    story, or the graph works the link out instead, as a class depends on the type of a member it holds."""
    if holder.practice is None or holder.source is None or holder.is_group:
        return None
    written = holder.schema.written_links(holder.type)
    kinds = [kind for kind in holder.practice.node_tools.toolset_classes() if hasattr(kind, "editable_links")
             and (relation in kind.editable_links or relation in kind.links_written_elsewhere or relation in written)]
    # The kind the graph read it as first, as a markdown step is a step; else the kind whose tools name its type.
    kind = next((kind for kind in kinds if isinstance(holder, kind)), None) or next((kind for kind in kinds if kind.loads_type(holder.type)), None)
    if kind is None:
        return None
    standing = holder if isinstance(holder, kind) else kind.from_graph_node(holder, holder.practice)
    links = standing.link_fields.get(relation)
    return kind if links is not None and links.held_named(standing, target) else None


def _link_targets(removed: list[Node]) -> list[str]:
    """What a link to each of removed ends with: ``#`` and its path, or ``#`` and the anchor its name starts."""
    return sorted({target for node in removed for target in (f"#{node.path})", f"#{Name(node.name).kebab}", f"#{node.name.lower().replace(' ', '-')}")})


def _writes(file: Path, wanted: re.Pattern[bytes]) -> bool:
    held = long_path(file)
    return held.is_file() and wanted.search(bytes_at(file)) is not None

