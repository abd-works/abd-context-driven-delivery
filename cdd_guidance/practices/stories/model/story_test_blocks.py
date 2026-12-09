"""StoryTestBlocks: the blocks of the story tests in one code format that write the nodes of a story map, each found at
the place the knowledge graph holds its node at in that format, and written on its own lines, every other line of the
file as it was."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.location import Location
from harness.graph.node_lines import NodeLines

from cdd_guidance.practices.stories.model.story_writing import OUTLINE_EXAMPLES, SCENARIO_EXAMPLES, scenario_examples_lines

if TYPE_CHECKING:
    from harness.graph.file_texts import FileTexts
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.story_map import Scenario, Step
    from cdd_guidance.practices.stories.model.story_writing import StoryWriting

# The marks a scenario's block writes its examples after, each in a comment line of its own.
_EXAMPLE_MARKS = ("examples: ", f"{OUTLINE_EXAMPLES}: ", f"{SCENARIO_EXAMPLES}: ")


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

    def step_said(self, step: Step) -> None:
        """Write the line step opens its block with, as the writing writes it, in place of its own first line, at its
        own indentation, once the step says something else or opens with another keyword."""
        self._first_written_over(f"{self._indent}{self._writing.step_block(step, '')[0]}")

    def scenario_named(self, scenario: Scenario) -> None:
        """Write the line scenario opens its block with, as the writing writes it, in place of its own first line."""
        self._first_written_over(f"{self._indent}{self._writing.scenario_block(scenario, '')[0]}")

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

    def examples_written(self, scenario: Scenario) -> bool:
        """Write scenario's examples over the comment lines its block carries them on; whether the block carries them
        on such lines, and so was written."""
        start, end = self._span
        lines = self._stripped
        marks = tuple(self._writing.language.comment(mark).strip() for mark in _EXAMPLE_MARKS)
        held = [number for number in range(start + 1, end + 1) if lines[number - 1].strip().startswith(marks)]
        if not held:
            return False
        first = lines[held[0] - 1]
        inner = first[: len(first) - len(first.lstrip())]
        self._replace(held[0], held[-1], [f"{inner}{self._writing.language.comment(line)}" for line in scenario_examples_lines(scenario)])
        return True


def _depth(line: str) -> int:
    """How far line is indented, a tab counted as the spaces it takes."""
    expanded = line.expandtabs()
    return len(expanded) - len(expanded.lstrip())
