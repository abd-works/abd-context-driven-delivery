"""A move or a removal of one node of a story map made on the session's knowledge graph as its markdown was changed,
without reading the file again."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.saved_graph import WRITTEN_IN_FACT

from cdd_guidance.practices.stories.model.moved_lines import MovedLines

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes

# The edges a story map file's read records for a node: under its epic, and under the file it is read from.
_MOVED_KINDS = ("decomposedInto", "holds")
# The facts a story map file's File node keeps of each heading's lines.
_SECTIONS_FACT = "sections"
_CHILD_COUNT_FACT = "child_count"


class MovedInGraph:
    """*MovedInGraph* is a story map file's move, the node carrying one identity put just before the node carrying
    another (*MovedLines*), made on what the knowledge graph holds of the file: the moved node's edges put before the
    other node's, under its parent, every line the graph names in the file moved as the move moved it, and each parent's
    count of children counted again; and a removal (``removed``), made on it as the node's lines were taken out.
    Reading the file again reads every story file of the map with it, which on a real map takes a minute, while a move
    or a removal changes only one node."""

    def __init__(self, nodes: PracticeNodes, file: str, lines: MovedLines) -> None:
        self._nodes = nodes
        self._file = file
        self._lines = lines

    def made(self, moved: str, before: str) -> bool:
        """Make the move of the node carrying identity moved to just before the node carrying identity before; whether
        the graph held both, read from this file, and so took the move."""
        child, other = self._read_here(moved), self._read_here(before)
        if child is None or other is None:
            return False
        parents = {self._nodes.edge_index.direct_parent(child), self._nodes.edge_index.direct_parent(other)}
        if not self._nodes.edge_index.move_before(_MOVED_KINDS[0], child, other):
            return False
        self._nodes.edge_index.move_before(_MOVED_KINDS[1], child, other)
        for node in self._nodes.nodes():
            self._move_lines_of(node)
        for parent in parents - {None}:
            self._count_children_of(parent)
        self._nodes.root.tree.rebuild()
        return True

    def removed(self, identity: str) -> bool:
        """Make the removal of the node carrying identity, as its lines were taken out (*MovedLines* ``removed``): it
        and every node under it read from this file dropped, with every edge of every practice joining one of them, every
        line the graph names in the file after them moved up, and its parent's count of children counted again; a node
        under it read from another file, such as a scenario of its scenarios file, keeps what that file says. Whether
        the graph held it, read from this file, and so took the removal."""
        node = self._read_here(identity)
        if node is None:
            return False
        parent = self._nodes.edge_index.direct_parent(node)
        dropped = {id(each) for each in self._read_here_under(node)}
        for practice in self._nodes.graph.practices.opened.values():
            practice.reading.in_graph.edge_index.drop(lambda edge: id(edge.parent) in dropped or id(edge.child) in dropped)
        self._nodes.drop(dropped)
        for each in self._nodes.nodes():
            self._move_lines_of(each)
        if parent is not None:
            self._count_children_of(parent)
        self._nodes.root.tree.rebuild()
        return True

    def _read_here_under(self, node: Node) -> list[Node]:
        """node and every node under it that the graph read from this file."""
        found, pending = [], [node]
        while pending:
            each = pending.pop()
            found.append(each)
            pending.extend(edge.child for edge in self._nodes.edge_index.from_parent(_MOVED_KINDS[0], each) if edge.child.source is not None and edge.child.source.file == self._file)
        return found

    def _read_here(self, identity: str) -> Node | None:
        """The node carrying identity, when the graph read it from this file."""
        node = self._nodes.node_with_identity(identity)
        return node if node is not None and node.source is not None and node.source.file == self._file else None

    def _move_lines_of(self, node: Node) -> None:
        """Move the lines node is named at in this file: its own, each other place it is written here, and the lines of
        each heading the file's File node keeps."""
        source = node.source
        if source is not None and source.file == self._file:
            source.start_line, source.end_line = self._span_after(source.start_line, source.end_line)
        written = node.data.get(WRITTEN_IN_FACT)
        if written:
            node.data[WRITTEN_IN_FACT] = {name: self._place_after(place) for name, place in written.items()}
        sections = node.data.get(_SECTIONS_FACT)
        if sections and source is not None and source.file == self._file:
            node.data[_SECTIONS_FACT] = [[anchor, *self._span_after(start, end)] for anchor, start, end in sections]

    def _place_after(self, place: list) -> list:
        """place, a file and its lines, with its lines moved when it is this file."""
        if not place or place[0] != self._file or len(place) < 3:
            return place
        return [place[0], *self._span_after(place[1], place[2]), *place[3:]]

    def _span_after(self, start: int, end: int) -> tuple[int, int]:
        """The lines start to end once moved: a heading's one line goes where it went; a span of several keeps its
        first line's place and ends no sooner than it starts, as the next read of the file would name it."""
        if not start:
            return start, end
        first = self._lines.line_after(start)
        if end == start or not end:
            return first, first if end else end
        return first, max(first, self._lines.line_after(end))

    def _count_children_of(self, parent: Node) -> None:
        if parent.has_fact(_CHILD_COUNT_FACT):
            parent.data[_CHILD_COUNT_FACT] = len(self._nodes.edge_index.from_parent(_MOVED_KINDS[0], parent))
