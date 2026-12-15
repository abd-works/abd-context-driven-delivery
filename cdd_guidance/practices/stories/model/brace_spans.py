"""BraceSpans: the span of a story, a scenario or a step of a story test in a brace language, TypeScript or JavaScript,
as its format's adapter reads it for one edit (*BraceSpanAsRead*): a call's words written anew in its opening line, a
part put in, moved or taken out, and a step chained onto another put in or taken out of the chain; and the block each
such node's span is (*BraceCodeLines*)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, List, Optional, Tuple

from pathlib import Path

from harness.markdown.format import Format
from cdd_guidance.practices.stories.model.declared_names import BraceDeclaredNames
from cdd_guidance.practices.stories.model.story_test_blocks import BraceBlock, depth_of, inside_long_texts
from cdd_guidance.practices.stories.model.story_test_spans import SpanAsRead, StoryTestLines, indent_of

if TYPE_CHECKING:
    from harness.graph.file_texts import FileTexts
    from harness.graph.location import Location

# How a line that is a comment begins, which opens no part.
_COMMENT = ("//", "/*", "*")


@dataclass
class BraceSpanAsRead(SpanAsRead):
    """*BraceSpanAsRead* is a brace-language node's span as read: its parts are the calls one level in from its opening
    line, each down to the line before the next; the line that closes it, its last, holds none. What an edit does to
    it beside a part put in, moved or taken out: the part it chains a step onto, which stops ending the statement
    (``unended``), or its own chained call taken out of the chain (``unchained``)."""

    unended: Optional[int] = None
    unchained: bool = False

    @property
    def parts(self) -> List[Tuple[int, int]]:
        found: List[List[int]] = []
        inner = None
        goes_on = list(inside_long_texts(self.lines, self.writing.language.line_comment))
        for at in range(self.opening + 1, len(self.lines) - 1):
            line = self.lines[at].strip()
            if not line:
                continue
            if goes_on[at] and found:
                found[-1][1] = at
                continue
            inner = inner if inner is not None else depth_of(self.lines[at])
            if depth_of(self.lines[at]) == inner and not line.startswith(("}", ")", ".", *_COMMENT)):
                found.append([at, at])
            elif found:
                found[-1][1] = at
        return [(start, end) for start, end in found]

    @property
    def placed(self) -> List[Tuple[int, int]]:
        """Its parts, and each step chained onto one of them on the line its chained call opens, as a read places it."""
        chained = [(at, at) for at in range(self.opening + 1, len(self.lines) - 1) if chained_at(self.lines[at]) is not None]
        return sorted([*self.parts, *chained])

    def part_put(self, block: List[str], after: Optional[int]) -> bool:
        """Put block, a part's lines as the writing writes them with no indentation, one level in from the opening line:
        just after the part that holds the line after, else after the last part, else just above the closing line,
        after a blank line when a blank line parts the parts already there, as it parts a story's scenarios; whether
        it had a place."""
        at = self._end_of_part_holding(after)
        if at is None:
            return False
        inner = indent_of(self.lines[self.opening]) + self.writing.language.indent
        parted = any(not self.lines[start - 1].strip() for start, _ in self.parts[1:])
        self.put = (at + 1, [*([""] if parted else []), *(f"{inner}{line}" if line else line for line in block)])
        return True

    def parts_moved(self, first: int, last: int, before: int) -> bool:
        """Move the parts from the one that begins at first through the one that holds last, such as a step and the
        calls chained onto it, before the part that begins at before (*SpanAsRead* ``parts_moved``)."""
        held = next((start for start, end in self.parts if start <= last <= end), None)
        return held is not None and super().parts_moved(first, held, before)

    def parts_taken(self, first: int, last: int) -> bool:
        """Take out the parts from the one that begins at first through the one that holds last, such as a step and the
        calls chained onto it (*SpanAsRead* ``parts_taken``)."""
        held = next((start for start, end in self.parts if start <= last <= end), None)
        return held is not None and super().parts_taken(first, held)

    def chain_put(self, block: List[str], after: int) -> bool:
        """Chain block, an And or But step's lines as the writing writes them with no indentation, onto the part that
        holds the line after: the part stops ending its statement and the block, which ends it, follows; whether
        after is in a part that ends its statement."""
        at = self._end_of_part_holding(after)
        if at is None or not self.lines[at].rstrip().endswith(";"):
            return False
        self.unended = at
        return self.part_put(block, after)

    def _end_of_part_holding(self, line: Optional[int]) -> Optional[int]:
        """The last line of the part that holds line, of the last part when line is none, or the line above the closing
        line when there is no part; none when no part holds line."""
        parts = self.parts
        if line is None:
            return parts[-1][1] if parts else len(self.lines) - 2
        return next((end for start, end in parts if start <= line <= end), None)

    @property
    def lines_given_up(self) -> List[str]:
        """Those of any span, the line that closes the part a step is chained onto, and a chained call taken out with the
        closing line above it."""
        if self.unchained:
            return list(self.lines)
        return [*super().lines_given_up, *([self.lines[self.unended]] if self.unended is not None else [])]

    def call_rendered(self, pattern: re.Pattern, rendered: str) -> List[str]:
        """The lines as read, the call pattern finds on the opening line written as the writing writes it in
        rendered, every other character of the line as read, such as the callback it opens."""
        line = self.lines[self.opening]
        held, written = pattern.search(line), pattern.search(rendered)
        opened = line if held is None or written is None else f"{line[:held.start()]}{written.group(0)}{line[held.end():]}"
        return [*self.lines[: self.opening], opened, *self.lines[self.opening + 1:]]

    def edit_rendered(self, lines: List[str]) -> List[str]:
        """lines, the lines as read and written again, with what the edit puts in, moves or takes out; a chained call
        taken out leaves the closing line above it ending as its own closing line ended."""
        if self.unchained:
            return self._unchained(lines)
        if self.unended is not None:
            lines = [*lines[: self.unended], lines[self.unended].rstrip()[:-1], *lines[self.unended + 1:]]
        return super().edit_rendered(lines)

    def _unchained(self, lines: List[str]) -> List[str]:
        """The chained call taken out of lines: what its closing line holds after the callback's close joined onto what
        comes before the call, on its own line or the closing line above."""
        rest = lines[-1].strip()[2:] if lines[-1].strip().startswith("})") else ""
        call = self.opening
        before = lines[call][: chained_at(lines[call])]
        return [*lines[:call - 1], f"{lines[call - 1]}{rest}"] if not before.strip() else [*lines[:call], f"{before}{rest}"]


def chained_at(line: str) -> Optional[int]:
    """Where in line the step call chained onto the step before it opens (`.and(`, `.but(`); none when it opens none."""
    found = re.search(r"\.(?:and|but)\(", line, re.IGNORECASE)
    stripped = line.strip()
    return found.start() if found is not None and (stripped.startswith(".") or stripped.startswith("})")) else None


class BraceCodeLines(StoryTestLines):
    """*BraceCodeLines* is how a story, a scenario or a step of a story test in a brace language writes its own lines
    when an edit renders it through its format's adapter (*PersistentNode* ``_span_rendered``): its span is its block
    (*BraceBlock*), read from the call that opens it (*BraceSpanAsRead*), and rendered with that call's words as the
    story test's writing writes them and every other line of the block as read, with a part put in, moved or the block
    taken out as the edit says."""

    declared_names = BraceDeclaredNames
    # The block its span is: a call down to the line that closes it.
    block_class = BraceBlock

    def span_lines(self, texts: "FileTexts", place: "Optional[Location]") -> BraceBlock:
        """Its block in the story test at place, else in the file the knowledge graph reads it from."""
        node = self._graph_node
        format = Format.from_extension(Path((place or node.source).file).suffix).name
        return type(self).block_class(node, texts, format, node.practice.formats.adapter_class(format)().writing, place)
