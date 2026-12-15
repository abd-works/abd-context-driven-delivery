"""What the lines of a source open in place: each member a node written on them calls and each class it reaches, on the
line of its file the graph's edge to it keeps (``named_on``). The graph decides every call and class a line opens, so a
view draws them as they are answered and finds none of its own."""

from __future__ import annotations

from typing import TYPE_CHECKING, Iterable, Literal

from harness.graph.edge import Edge
from harness.installation.data_class import data_field

if TYPE_CHECKING:
    from harness.graph.graph import Node

# What a source reaches on a line: an operation or property it calls (``invokes``), or a class it reaches (``dependsOn``).
ReachKind = Literal["call", "class"]
# The kind of edge each kind of reach is kept as, a call before a class on the same line.
_REACH_EDGES: dict[ReachKind, str] = {"call": "invokes", "class": "dependsOn"}


class ReachedOn:
    """A node a source reaches on one line of its file, which the source view opens in place under that line: a member it
    calls, or a class it reaches. It is sent as the edge the source follows to it and the line, so a view reads what is
    reached, and how, from the graph's own edge."""

    def __init__(self, edge: Edge, line: int) -> None:
        self._edge = edge
        self._line = line

    @property
    @data_field
    def edge(self) -> Edge:
        """The invokes or dependsOn edge from the node written on the line to the node it reaches."""
        return self._edge

    @property
    @data_field
    def line(self) -> int:
        """The line, counted from 1, of the source's file it reaches the node on."""
        return self._line

    @property
    def node(self) -> Node:
        return self._edge.child

    @property
    def node_id(self) -> str:
        return self._edge.child_id

    @property
    def kind(self) -> ReachKind:
        """A call for an invokes edge, else a class."""
        return "call" if self._edge.kind == _REACH_EDGES["call"] else "class"

    def is_inside_itself(self, file: str) -> bool:
        """Whether the line, a line of file, is one of the reached node's own lines, its definition or a line inside it,
        which never opens the node it defines."""
        source = self.node.source
        return source is not None and source.file == file and source.start_line <= self._line <= source.end_line


class LinesReached:
    """Every reach the edges of nodes keep, by the file they are written in, so the lines of any source among them answer
    what they open: the reaches of the nodes written on those lines, its own and those of the classes around it and the
    members inside it alike. Made once for the nodes a source view is sent, a node with every class and member the graph
    holds, so each answers its lines from the same reaches."""

    def __init__(self, nodes: Iterable[Node]) -> None:
        self._by_file: dict[str, list[ReachedOn]] = {}
        seen: set[int] = set()
        for node in nodes:
            if id(node) not in seen:
                seen.add(id(node))
                self._hold(node)

    def within(self, file: str, start_line: int, end_line: int) -> list[ReachedOn]:
        """What the lines from start_line to end_line of file open, in line order, a line's calls before its classes:
        each member once on each line that calls it, and each class once, on the first line that reaches it; never a node
        on one of its own lines."""
        held = [reach for reach in self._by_file.get(file, []) if start_line <= reach.line <= end_line]
        held.sort(key=lambda reach: (reach.line, 0 if reach.kind == "call" else 1))
        opened: set[tuple[int, str]] = set()
        found: list[ReachedOn] = []
        for reach in held:
            key = (0, reach.node_id) if reach.kind == "class" else (reach.line, reach.node_id)
            if key in opened or reach.is_inside_itself(file):
                continue
            opened.add(key)
            found.append(reach)
        return found

    def of(self, node: Node) -> list[ReachedOn]:
        """What the lines of node's own source open; none for a node with no file."""
        source = node.source
        if source is None or not source.file:
            return []
        return self.within(source.file, source.start_line, source.end_line)

    def members_from(self, nodes: Iterable[Node]) -> list[Node]:
        """Each node the lines of nodes reach, and each those reach in turn, once each, the nearest first; none of nodes
        themselves unless one is reached."""
        found: dict[str, Node] = {}
        asked: set[str] = set()
        waiting = list(nodes)
        while waiting:
            reached_next = []
            for node in waiting:
                if node.node_id in asked:
                    continue
                asked.add(node.node_id)
                for reach in self.of(node):
                    if reach.node_id not in found:
                        found[reach.node_id] = reach.node
                        reached_next.append(reach.node)
            waiting = reached_next
        return list(found.values())

    def _hold(self, node: Node) -> None:
        """Keep each reach node's edges keep, on the file node is written in; none for a node no practice holds, which
        has no edges."""
        source = node.source
        if node.practice is None or source is None or not source.file:
            return
        edges = node.graph.edges
        held = self._by_file.setdefault(source.file, [])
        for edge_kind in _REACH_EDGES.values():
            for edge in edges.from_parent(edge_kind, node):
                if edge.child is not node:
                    held.extend(ReachedOn(edge, line) for line in edge.named_on)
