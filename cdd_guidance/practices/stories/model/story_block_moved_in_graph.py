"""StoryBlockMovedInGraph: a story's block moved out of a story test in code it shared with its sub-epic's other stories
into its own story test, taken into the knowledge graph in place, in every practice that reads the file, no file read
again (card c2d6d17c39bf, #183, as #185 asks of every move of story files)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.graph import WRITTEN_IN_FACT

from cdd_guidance.practices.stories.model.said_otherwise import SaidOtherwise

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node, PracticeNodes

# The facts a node keeps a file in that a read of the story test gives it: the story test a step's body is written in,
# and each heading that names a story, a file and a line.
_CODE_FILE_FACT = "code_file"
_HEADED_IN_FACT = "headed_in"


@dataclass(frozen=True)
class _Held:
    """A node read within the block, with the lines it was read at before the block was taken out."""

    nodes: PracticeNodes
    node: Node
    start: int
    end: int


class StoryBlockMovedInGraph:
    """*StoryBlockMovedInGraph* is the move of lines first to last of shared, a story test, to own, where they begin on
    line ``at``, both named from the source root, made on the nodes of every practice that reads shared: each node read
    within those lines, or written at a place within them, read from own on the same line of the block, its id, which
    names its file, made anew. ``held`` takes those nodes before the lines leave shared, since taking them out puts the
    places within them on the line they were taken out at."""

    def __init__(self, graph: Graph, shared: str, own: str, block: tuple[int, int, int]) -> None:
        self._graph = graph
        self._shared, self._own = shared, own
        self._first, self._last, at = block
        self._offset = at - self._first
        self._held: list[_Held] = []
        self._places: list[tuple[Node, dict]] = []

    def held(self) -> None:
        """Take each node read, or written, within the block, with where, before the block leaves shared."""
        for nodes in self._practices():
            for node in nodes.naming_lines_of(self._shared):
                source = node.source
                if source is not None and source.file == self._shared and self._within(source.start_line):
                    self._held.append(_Held(nodes, node, source.start_line, source.end_line or source.start_line))
                within = {name: list(place) for name, place in (node.data.get(WRITTEN_IN_FACT) or {}).items() if place and place[0] == self._shared and self._within(place[1])}
                if within:
                    self._places.append((node, within))
                    SaidOtherwise(node).keep_moved(self._shared, self._own)
                headings = node.data.get(_HEADED_IN_FACT) or []
                if any(file == self._shared and self._within(line) for file, line in headings):
                    node.data[_HEADED_IN_FACT] = [[self._own, line + self._offset] if file == self._shared and self._within(line) else [file, line] for file, line in headings]
                    node.files_changed()

    def made(self) -> bool:
        """Have each node taken read from own, at the line the block puts it on there; always taken."""
        for held in self._held:
            self._read_from_own(held)
        for nodes in self._practices():
            self._whole_file_nodes_given(nodes)
        for node, within in self._places:
            node.data[WRITTEN_IN_FACT] = {**(node.data.get(WRITTEN_IN_FACT) or {}), **{name: self._place_in_own(place) for name, place in within.items()}}
            node.files_changed()
        for nodes in {id(held.nodes): held.nodes for held in self._held}.values():
            self._graph.practices.rebuild_trees([nodes.root.practice])
        return True

    def _whole_file_nodes_given(self, nodes: PracticeNodes) -> None:
        """Give own the node of each type nodes holds for the whole of shared, such as the spec a story test is, named
        as own is: a read of own would make one, and a view that lists what a file holds finds own by it."""
        for node in nodes.naming_lines_of(self._shared):
            if node.source is not None and node.source.file == self._shared and node.node_id.endswith(f":{self._shared}"):
                nodes.add_file(node.type, self._own, Path(self._own).name if node.name == Path(self._shared).name else Path(self._own).stem)

    def _read_from_own(self, held: _Held) -> None:
        node = held.node
        node.source.file = self._own
        node.files_changed()
        node.source.start_line, node.source.end_line = held.start + self._offset, held.end + self._offset
        if node.data.get(_CODE_FILE_FACT) == self._shared:
            node.data[_CODE_FILE_FACT] = self._own
        if self._shared in node.node_id:
            held.nodes.release(node)
            node.node_id = node.node_id.replace(self._shared, self._own)
            held.nodes.hold(node)
        node.forget_paths()

    def _place_in_own(self, place: list) -> list:
        """place, a file and the lines in it within the block, at the same lines of the block in own."""
        return [self._own, *[(line + self._offset if isinstance(line, int) and line else line) for line in place[1:]]]

    def _within(self, line: int | None) -> bool:
        return line is not None and self._first <= line <= self._last

    def _practices(self) -> list[PracticeNodes]:
        return [practice.reading.in_graph for practice in self._graph.practices.opened.values() if practice.reading.in_graph is not None and practice.reading.in_graph.source_root]
