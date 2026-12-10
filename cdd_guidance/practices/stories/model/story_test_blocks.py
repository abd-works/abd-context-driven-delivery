"""StoryTestBlocks: the blocks of the story tests in one code format that write the nodes of a story map, each found at
the place the knowledge graph holds its node at in that format, and written on its own lines, every other line of the
file as it was."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.location import Location
from harness.graph.node_lines import NodeLines

if TYPE_CHECKING:
    from harness.graph.file_texts import FileTexts
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.story_writing import StoryWriting


class StoryTestBlock(NodeLines):
    """*StoryTestBlock* is the block of code one node of a story map is written as in a story test, such as a
    scenario's `with scenario("Add one book"):` and every line indented under it: from the line the knowledge graph
    places the node at in the code format now (``Node.places``), down to the last line indented further than that
    one. Its writes change only those lines, and move the places of every other node the graph read from the file, as
    *NodeLines* does; a node's adapter renders what an edit puts in or takes out of it."""

    def __init__(self, node: Node, texts: FileTexts, format: str, writing: StoryWriting) -> None:
        super().__init__(node, texts, node.places[format])
        self._format = format
        self._writing = writing

    @property
    def node(self) -> Node:
        """The node of the knowledge graph its block writes."""
        return self._node

    @property
    def format(self) -> str:
        """The code format of the story test its block is in."""
        return self._format

    @property
    def line(self) -> int:
        """The line its block opens on, as the knowledge graph places its node now."""
        return self._node.places[self._format].line or 0

    @property
    def path(self) -> str:
        """The path of the node on the knowledge graph its block writes."""
        return self._node.path

    def location_of(self, start: int, end: int) -> Location:
        """Where lines start to end of its span, counted from its first line, are written in the story test."""
        first, _ = self._span
        return Location(self._file, first + start, first + end)

    @property
    def _file(self) -> str:
        return self._node.places[self._format].file

    @property
    def _span(self) -> tuple[int, int]:
        start = self.line
        lines = self._stripped
        depth = depth_of(lines[start - 1])
        end = start
        for number in range(start + 1, len(lines) + 1):
            line = lines[number - 1]
            if line.strip() and depth_of(line) <= depth:
                break
            if line.strip():
                end = number
        return start, end


class StoryBlockWithComments(StoryTestBlock):
    """*StoryBlockWithComments* is a story's block in a story test with the comment lines just above it that describe
    the story, such as `# Actor: Shopper`, each a comment in the story test's language."""

    @property
    def _span(self) -> tuple[int, int]:
        start, end = super()._span
        lines = self._stripped
        mark = self._writing.language.line_comment
        while start > 1 and lines[start - 2].strip().startswith(mark):
            start -= 1
        return start, end


def depth_of(line: str) -> int:
    """How far line is indented, a tab counted as the spaces it takes."""
    expanded = line.expandtabs()
    return len(expanded) - len(expanded.lstrip())
