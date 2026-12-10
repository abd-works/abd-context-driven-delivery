"""StoryTestBlocks: the blocks of the story tests in one code format that write the nodes of a story map, each found at
the place the knowledge graph holds its node at in that format, and written on its own lines, every other line of the
file as it was."""

from __future__ import annotations

import re
from difflib import SequenceMatcher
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
    places the node at in the code format now (``Node.places``), or the place it is given, such as the story call a
    story is headed under, down to the last line indented further than that one. Its writes change only those lines, and move the places of every other node the graph read from the file, as
    *NodeLines* does; a node's adapter renders what an edit puts in, moves or takes out of it."""

    def __init__(self, node: Node, texts: FileTexts, format: str, writing: StoryWriting, place: Location | None = None) -> None:
        super().__init__(node, texts, place or node.places[format])
        self._format = format
        self._writing = writing
        # The place it was given, which it keeps; none to follow the place the graph holds the node at as edits move it.
        self._given = place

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
        """The line its block opens on: at the place it was given, else as the knowledge graph places its node now."""
        return self._at.line or 0

    @property
    def path(self) -> str:
        """The path of the node on the knowledge graph its block writes."""
        return self._node.path

    def rendered_over(self, before: list[str], after: list[str]) -> bool:
        """Write after, its node as its format's adapter renders it once edited, over its own lines, which the adapter
        rendered as before. A render that moves one stretch of its lines to another place among them, every line as
        the file writes it, such as a scenario moved before another, is written as that move, so every node written in the
        lines moved keeps its place in them (*NodeLines* ``_move_block``); any other render writes only the lines it
        changed (*NodeLines* ``rendered_over``)."""
        moved = _moved_stretch(before, after)
        held = self.text
        if moved is None or len(held) != len(before) or held[min(moved):max(moved)] != before[min(moved):max(moved)]:
            return super().rendered_over(before, after)
        start, end, target = moved
        first, _ = self._span
        self._move_block(first + start, first + end - 1, first + target, self._file_lines[first + start - 1:first + end - 1])
        return True

    def location_of(self, start: int, end: int) -> Location:
        """Where lines start to end of its span, counted from its first line, are written in the story test."""
        first, _ = self._span
        return Location(self._file, first + start, first + end)

    @property
    def _at(self) -> Location:
        return self._given or self._node.places[self._format]

    @property
    def _file(self) -> str:
        return self._at.file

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


class BraceBlock(StoryTestBlock):
    """*BraceBlock* is the block one node of a story map is written as in a story test in a brace language, TypeScript or
    JavaScript: a call whose callback holds its lines, such as `scenario("Add one book", ({ when }) => {`, down to the
    line that closes it, `});`, and the calls chained onto it (`}).and("...", () => {`). A step chained onto another
    is its chained call alone, from the line that opens it, and the closing line above when the call opens a line of
    its own, down to the line that closes its callback."""

    @property
    def _span(self) -> tuple[int, int]:
        start, lines = self.line, self._stripped
        opening = lines[start - 1]
        if _CHAINED_CALL.match(opening.strip()):
            return self._chained_span(start, lines)
        depth, end = depth_of(opening), start
        for number in range(start + 1, len(lines) + 1):
            line = lines[number - 1].strip()
            if not line:
                continue
            if depth_of(lines[number - 1]) < depth or (depth_of(lines[number - 1]) == depth and not line.startswith(_CLOSING)):
                break
            end = number
            if depth_of(lines[number - 1]) == depth and line.endswith(";"):
                break
        return start, end

    def _chained_span(self, start: int, lines: list[str]) -> tuple[int, int]:
        """A chained call's lines: from the line that opens it, or the closing line above when it opens a line of its
        own, down to the line at its depth that closes its callback."""
        depth, end = depth_of(lines[start - 1]), start
        for number in range(start + 1, len(lines) + 1):
            if lines[number - 1].strip():
                end = number
                if depth_of(lines[number - 1]) <= depth and lines[number - 1].strip().startswith("}"):
                    break
        above = next((number for number in range(start - 1, 0, -1) if lines[number - 1].strip()), start)
        return (above if lines[start - 1].strip().startswith(".") else start), end


class BraceBlockWithComments(BraceBlock):
    """*BraceBlockWithComments* is a story's block in a story test in a brace language with the doc comment above it
    that describes the story (`/** ... * Actor: Shopper ... */`), and any line comment or blank line between them."""

    @property
    def _span(self) -> tuple[int, int]:
        start, end = super()._span
        lines = self._stripped
        above = start - 1
        while above >= 1 and (not lines[above - 1].strip() or lines[above - 1].strip().startswith("//")):
            above -= 1
        if above < 1 or not lines[above - 1].strip().endswith("*/"):
            return start, end
        while above > 1 and not lines[above - 1].strip().startswith("/*"):
            above -= 1
        return above, end


# A line that opens a step chained onto the one before it: `.and(`, `.but(`, or the closing `})` of the step before.
_CHAINED_CALL = re.compile(r"^(?:\}\)\s*)?\.(?:and|but)\(", re.IGNORECASE)
# How a line that closes a callback, or chains onto one, begins.
_CLOSING = ("}", ")", ".")


def _moved_stretch(before: list[str], after: list[str]) -> tuple[int, int, int] | None:
    """Where after is before with one stretch of its lines moved, every line as it was, to another place among them:
    the first line of the stretch, the line after it, and the line it goes before, counted from the first line; none
    when after is not before so moved."""
    changed = [opcode for opcode in SequenceMatcher(None, before, after, autojunk=False).get_opcodes() if opcode[0] != "equal"]
    tags = sorted(opcode[0] for opcode in changed)
    if tags != ["delete", "insert"]:
        return None
    taken = next(opcode for opcode in changed if opcode[0] == "delete")
    put = next(opcode for opcode in changed if opcode[0] == "insert")
    if before[taken[1]:taken[2]] != after[put[3]:put[4]]:
        return None
    return taken[1], taken[2], put[1]


def depth_of(line: str) -> int:
    """How far line is indented, a tab counted as the spaces it takes."""
    expanded = line.expandtabs()
    return len(expanded) - len(expanded.lstrip())
