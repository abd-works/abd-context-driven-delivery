"""LinksReaching. The links that reach a node a node tool edits, or a node under it, from nodes the edit leaves where
they are, wherever those nodes are written, each one its holder's kind writes as a link: a UX screen's link to a
scenario, a scenario step's link to a DDD class, a BDD describe's link to the class it describes. A removal takes each
out (*LinksToRemoved*) and a rename or a move leads each to the node's new path (*LinksToMoved*), each through the
holder's own link edit, so one way serves every practice and every schema. The links are found from the knowledge
graph's own edges, and each is written through the field of its holder that writes it (``PersistentNode.link_fields``),
as its kind or its schema's ``written:`` block says, whatever tool sets that field."""

from __future__ import annotations

import os
import re
import threading
from bisect import bisect_left
from pathlib import Path
from stat import S_ISREG
from typing import TYPE_CHECKING, NamedTuple

from harness.annotations.name import Name
from harness.agent_tools.tool_call import ToolCall
from harness.graph.file_lines import long_path, searched_text
from harness.graph.graph_sources import GraphSources
from harness.process.texts_waiting import text_waiting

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
    # Whether the holder is among the nodes the edit takes in, as an interaction of a screen that leads back to it.
    inside: bool = False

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

    def holder_named_by_tools(self, call: ToolCall, graph: Graph) -> PersistentNode:
        """The holder, loaded as ``holder_loaded`` loads it, but by call named by the file its tools name it by
        (``PersistentNode.file_named_by_tools``), which for a Stories increment read from the thin slice is its story
        map's: a rename or a move leads its link there, where a removal leaves it to the removal itself, which takes the
        story's bullets out of the thin slice and says so (``PersistentNode.named_elsewhere``)."""
        standing = self.standing
        if standing is not None and call.session.session_graph.graph is graph:
            return self.kind.load_to_relink(standing.file_named_by_tools, self.path, call=call)
        return self.holder_loaded(call, graph)


class LinksReaching:
    """*LinksReaching* are the links that reach node, which a node tool is about to edit, or a node under it, from nodes
    outside them, each written by its holder's kind as a link (``reaching``). The files read_too, which the edit needs
    read before it is made, are read in the same read as the files that link them (``_linking_files_read``)."""

    # Whether a link held by a node the edit takes in, to another node it takes in, is among them: a removal takes such a
    # link out with its holder, while a rename or a move changes the path it names (*LinksToMoved*).
    holders_inside_reach = False

    def __init__(self, node: PersistentNode, read_too: list[Path] | None = None) -> None:
        self._node = node
        self._graph: Graph = node.persisted_on
        self._read_too = list(read_too or [])

    @property
    def graph(self) -> Graph:
        """The knowledge graph the edit is made on."""
        return self._graph

    @property
    def reaching(self) -> list[ReachingLink]:
        """Each link, once: an edge that reaches the node or one under it from a node outside them, or from one of them
        when ``holders_inside_reach``, which is not the edge that places that node under its parent, of a relation the
        holder's kind writes as links. On a graph opened by
        names, the files not read yet that write a link to one of them are read first, so a link in a file nobody opened
        is found too."""
        taken_in = self._read_with_linking_files()
        ids = {id(node) for node in taken_in}
        found: dict[tuple[int, str, str], ReachingLink] = {}
        for practice in list(self._graph.practices.opened.values()):
            index = practice.reading.in_graph.edge_index
            for target in taken_in:
                placing = index.direct_edge(target)
                for edge in index.reaching(target):
                    inside = id(edge.parent) in ids
                    if (inside and not self.holders_inside_reach) or edge is placing:
                        continue
                    kind = kind_writing(edge.parent, edge.kind, target.path)
                    if kind is not None:
                        found.setdefault((id(edge.parent), edge.kind, target.path), ReachingLink(kind, edge.parent, edge.parent.source.file, edge.parent.path, edge.kind, target, inside))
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

    def _read_with_linking_files(self) -> list[Node]:
        """The nodes the edit takes in (``taken_in``), once the files of read_too not read yet and those linking the nodes
        are read, in one read (``_linking_files_read``), found again when a file of read_too was read."""
        taken_in = self.taken_in()
        too = [file for file in self._read_too if not self._graph.reads.has_read(file)]
        return self.taken_in() if self._linking_files_read(taken_in, too) and too else taken_in

    def _linking_files_read(self, nodes: list[Node], too: list[Path]) -> bool:
        """On a graph opened by names, read each file it has not read that writes a link to one of nodes: by its path
        after ``#``, or by the anchor its name gives a heading, as a scenario links a class of a model document, or to
        a node under the one edited, by a path that starts with its own, so a link to a scenario of a file not read yet
        is found too; and, in the same read, each file of too. Whether the graph is opened by names and nodes holds any."""
        reads = self._graph.reads
        if not reads.opened_by_names or not nodes:
            return False
        wanted = sorted({*_link_targets(nodes), *(f"{start.path}/".lower() for start in self.starts() if start.path)})
        reads.open_files([*too, *(file for file in GraphSources(self._graph).files if LINK_TARGETS.writes(file, wanted) and not reads.has_read(file))])
        return True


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
    """What a link to each of nodes ends with after its ``#``, in lower case: its path and the ``)`` that ends the link,
    or the anchor its name starts."""
    return sorted({target.lower() for node in nodes for target in (f"{node.path})", Name(node.name).kebab, node.name.lower().replace(" ", "-")) if target})


# What follows each ``#`` of a file's text up to a space or the next ``#``: the target of a link, such as
# ``story-map.md#sell-books)``, or a word of a comment.
_AFTER_HASH = re.compile(r"#([^\s#]+)")


class LinkTargetsWritten:
    """What each file of a project writes after each ``#`` (``_AFTER_HASH``), in lower case and sorted, kept for as long
    as the file keeps its size and the time it last changed: every rename, move or removal of a node looks in each file
    a graph opened by names has not read for a link to it (``LinksReaching._linking_files_read``), and reading each of
    those files again for every edit took half of a step's rename in a scenarios file, 0.06 of 0.12 s on this
    repository's story map and scenarios (card c682c9808a5b). A file the graph waits to write is read as it waits, and
    kept for no later edit. The process keeps one (``LINK_TARGETS``)."""

    def __init__(self) -> None:
        self._kept: dict[Path, tuple[tuple[int, int], tuple[str, ...]]] = {}
        self._guard = threading.Lock()

    def writes(self, file: Path, wanted: list[str]) -> bool:
        """Whether file writes, after a ``#``, a target that starts with one of wanted, each in lower case; false for a
        file that is not there."""
        targets = self._of(file)
        if not targets:
            return False
        for each in wanted:
            at = bisect_left(targets, each)
            if at < len(targets) and targets[at].startswith(each):
                return True
        return False

    def _of(self, file: Path) -> tuple[str, ...]:
        try:
            stat = os.stat(long_path(file))
        except OSError:
            return ()
        if not S_ISREG(stat.st_mode):
            return ()
        if text_waiting(file) is not None:
            return self._read(file)
        signature = (stat.st_mtime_ns, stat.st_size)
        with self._guard:
            kept = self._kept.get(file)
        if kept is not None and kept[0] == signature:
            return kept[1]
        targets = self._read(file)
        with self._guard:
            self._kept[file] = (signature, targets)
        return targets

    @staticmethod
    def _read(file: Path) -> tuple[str, ...]:
        """file's targets, its text searched as the edit's other searches of the project's files search it
        (``searched_text``), so a node edit reads each file from disk once (*SearchedTexts*)."""
        return tuple(sorted({each.lower() for each in _AFTER_HASH.findall(searched_text(file))}))


LINK_TARGETS = LinkTargetsWritten()
