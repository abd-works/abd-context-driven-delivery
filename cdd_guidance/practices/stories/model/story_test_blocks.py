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

    from cdd_guidance.practices.stories.model.story_map import Scenario, Step
    from cdd_guidance.practices.stories.model.story_writing import StoryWriting

class StoryTestBlock(NodeLines):
    """*StoryTestBlock* is the block of code one node of a story map is written as in a story test, such as a
    scenario's `with scenario("Add one book"):` and every line indented under it: from the line the knowledge graph
    places the node at in the code format now (``Node.places``), down to the last line indented further than that one.
    Its writes change only those lines, and move the places of every other node the graph read from the file, as
    *NodeLines* does. The language's writing (*StoryWriting*) writes every line it puts in."""

    def __init__(self, node: Node, texts: FileTexts, format: str, writing: StoryWriting) -> None:
        super().__init__(node, texts)
        self._format = format
        self._writing = writing

    @property
    def line(self) -> int:
        """The line its block opens on, as the knowledge graph places its node now."""
        return self._node.places[self._format].line or 0

    @property
    def path(self) -> str:
        """The path of the node on the knowledge graph its block writes."""
        return self._node.path

    @property
    def _file(self) -> str:
        return self._node.places[self._format].file

    @property
    def _span(self) -> tuple[int, int]:
        start = self.line
        lines = self._stripped
        depth = _depth(lines[start - 1])
        end = start
        for number in range(start + 1, len(lines) + 1):
            line = lines[number - 1]
            if line.strip() and _depth(line) <= depth:
                break
            if line.strip():
                end = number
        return start, end

    @property
    def _indent(self) -> str:
        first = self.text[0]
        return first[: len(first) - len(first.lstrip())]

    def step_put_after(self, step: Step) -> Location:
        """Put step's block, as the writing writes it, just after this block, as a step beside it; answer where."""
        return self.sibling_put_after(self._writing.step_block(step, ""))

    def step_put_inside(self, step: Step) -> Location:
        """Put step's block, as the writing writes it, at the end of this block, a scenario's, as its last step; answer
        where."""
        return self.child_put_inside(self._writing.step_block(step, ""))

    def scenario_put_after(self, scenario: Scenario) -> Location:
        """Put scenario's block, as the writing writes it, just after this block, a scenario's, as the scenario after
        it; answer where."""
        return self.sibling_put_after(self._writing.scenario_block(scenario, ""))

    def sibling_put_after(self, lines: list[str]) -> Location:
        """Put lines, as the writing writes a node's block with no indentation, just after its block, at its
        indentation, as the block of a node beside it; answer the lines they are written on."""
        _, end = self._span
        self._replace(end + 1, end, [f"{self._indent}{line}" if line else line for line in lines])
        return Location(self._file, end + 1, end + len(lines))

    def child_put_inside(self, lines: list[str]) -> Location:
        """Put lines, as the writing writes a node's block with no indentation, at the end of its block, one level
        further in than its first line, as the block of its last child; answer the lines they are written on."""
        _, end = self._span
        inner = self._indent + self._writing.language.indent
        self._replace(end + 1, end, [f"{inner}{line}" if line else line for line in lines])
        return Location(self._file, end + 1, end + len(lines))


def _depth(line: str) -> int:
    """How far line is indented, a tab counted as the spaces it takes."""
    expanded = line.expandtabs()
    return len(expanded) - len(expanded.lstrip())
