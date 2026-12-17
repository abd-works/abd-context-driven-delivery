"""StoryTestSpans: the span of a story, a scenario or a step of a story test in code as its format's adapter reads it for
one edit (*SpanAsRead*), and what each such node does with it (*StoryTestLines*), whatever language writes the story
test."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from harness.graph.location import Location
from harness.graph.persistent_node import OwnLinesNotWritten
from cdd_guidance.practices.stories.model.section_in_code import SectionInCode
from cdd_guidance.practices.stories.model.story_map import Scenario
from cdd_guidance.practices.stories.model.story_test_blocks import depth_of, inside_long_texts, opened_through
from cdd_guidance.practices.stories.model.story_writing import OUTLINE_EXAMPLES, SCENARIO_EXAMPLES

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_test_blocks import StoryTestBlock

# What a comment line of a scenario's block says when it carries the scenario's examples: their names, or their rows.
EXAMPLES_SAID = re.compile(rf"(examples|{OUTLINE_EXAMPLES}|{SCENARIO_EXAMPLES}):\s")
# How a line that closes a call or a value opened above it begins, which begins no part of its own.
_CLOSES = (")", "]", "}")
# The comment line that names a story above its block, in any language's comment mark: "# Story: ", " * Story: ".
_STORY_SAID = re.compile(r"^(?P<lead>\s*(?:#|//|/?\*+)\s*Story:\s*).*$")


@dataclass
class SpanAsRead:
    """The lines a node of a story test in code was read from for an edit, the story test's writing, the line that opens
    the node's block (``opening``), the lines among them the read found the fact an edit writes on (``marked``), such
    as a story's actor or a scenario's examples, and what an edit puts in, moves or takes out: a part's block put in
    among the parts of the block (``put``), a stretch of its parts moved before another part (``moved``), or the whole
    span taken out (``taken_out``)."""

    lines: List[str]
    writing: Any
    opening: int = 0
    marked: List[int] = field(default_factory=list)
    put: Optional[Tuple[int, List[str]]] = None
    # How many lines at the place a part is put the part replaces: the empty block of a block that held nothing.
    replaced: int = 0
    moved: Optional[Tuple[int, int, int]] = None
    # The first and last line of a stretch of its parts taken out, with the blank lines that parted them from the rest.
    taken: Optional[Tuple[int, int]] = None
    taken_out: bool = False
    # Its lines as an edit of its comment lines or its backgrounds leaves them (*SectionInCode*); none for any other edit.
    rewritten: Optional[List[str]] = None
    # The lines that edit takes out or writes anew, as read.
    given_up: List[str] = field(default_factory=list)

    @property
    def lines_given_up(self) -> List[str]:
        """Every line as read that the edit takes out or writes anew: what opens the block and names it, the lines the
        fact an edit writes was found on, a part taken out or an empty block replaced, or the whole span."""
        if self.taken_out:
            return list(self.lines)
        named = [line for line in self.lines[: self.opening] if _STORY_SAID.match(line)]
        marked = [self.lines[at] for at in self.marked]
        replaced = self.lines[self.put[0]:self.put[0] + self.replaced] if self.put is not None else []
        taken = self.lines[self.taken[0]:self.taken[1] + 1] if self.taken is not None else []
        return [*self.lines[self.opening:self.opened], *named, *marked, *replaced, *taken, *self.given_up]

    @classmethod
    def from_lines(cls, lines: List[str], writing: Any, opening: int = 0, said: Optional["re.Pattern"] = None, said_in: Optional[range] = None) -> "SpanAsRead":
        """lines as read, opened at opening, each comment line among said_in whose words say what said matches
        marked."""
        read = cls(lines, writing, opening)
        if said is not None:
            read.marked = [at for at in (said_in or range(len(lines))) if said.match(read.comment_words(lines[at]) or "")]
        return read

    def comment_words(self, line: str) -> Optional[str]:
        """What line says as a comment in the story test's language; none when it is no comment."""
        mark, words = self.writing.language.line_comment, line.strip()
        return words[len(mark):].strip() if words.startswith(mark) else None

    @property
    def opened(self) -> int:
        """The line after the last one that opens the node's block, which its call takes several of where a formatter
        wrapped it or a decorated function opens it."""
        return opened_through(self.lines, self.opening + 1, self.writing.language.line_comment)

    @property
    def parts(self) -> List[Tuple[int, int]]:
        """The first and last line of each block written one level in from its opening line, such as a scenario's steps
        or a story's scenarios, counted from the span's first line; a part's last line is its last line not blank. A
        block opened by a decorated function, as a shared story file opens a scenario, holds what its function's body
        holds, and a part written as a decorated function, as such a scenario's step, begins at its first decorator."""
        found: List[List[int]] = []
        inside = self.opened
        depth = depth_of(self.lines[inside - 1])
        inner = None
        goes_on = list(inside_long_texts(self.lines, self.writing.language.line_comment))
        for at in range(inside, len(self.lines)):
            line = self.lines[at]
            if goes_on[at] and found:
                found[-1][1] = at
                continue
            if not line.strip():
                continue
            inner = inner if inner is not None else depth_of(line)
            if depth_of(line) <= depth:
                break
            if depth_of(line) == inner and not (found and (self.lines[found[-1][1]].strip().startswith("@") or line.strip().startswith(_CLOSES))):
                found.append([at, at])
            elif found:
                found[-1][1] = at
        return [(start, end) for start, end in found]

    @property
    def placed(self) -> List[Tuple[int, int]]:
        """The first and last line of each node written one level in from its opening line, which a node put in is
        found among once written: its parts."""
        return self.parts

    def part_put(self, block: List[str], after: Optional[int]) -> bool:
        """Put block, a part's lines as the writing writes them with no indentation, one level further in than the
        opening line, just after the part whose first line is after, else after the last part, else at the end of the
        block; whether it had a place, which a part no block begins at does not."""
        parts = self.parts
        if after is not None:
            ends = [end for start, end in parts if start == after]
            if not ends:
                return False
            end = ends[0]
        else:
            end = parts[-1][1] if parts else max(at for at in range(self.opening, len(self.lines)) if self.lines[at].strip())
        inner = indent_of(self.lines[self.opening]) + self.writing.language.indent
        put = [f"{inner}{line}" if line else line for line in block]
        if after is None and self._holds_only_empty_block(parts):
            # A block with nothing in it holds only what keeps it valid code, such as Python's pass, which the part
            # put in replaces, with no blank line above it, since no part stands above to be parted from.
            while put and not put[0]:
                put.pop(0)
            self.put, self.replaced = (parts[0][0], put), parts[-1][1] + 1 - parts[0][0]
            return True
        self.put = (end + 1, put)
        return True

    def _holds_only_empty_block(self, parts: List[Tuple[int, int]]) -> bool:
        """Whether parts, the parts of the block, are only what the writing writes in a block with nothing in it."""
        empty = list(getattr(self.writing, "empty_block", []) or [])
        return bool(parts and empty) and [line.strip() for line in self.lines[parts[0][0]:parts[-1][1] + 1] if line.strip()] == empty

    def parts_moved(self, first: int, last: int, before: int) -> bool:
        """Move the parts from the one that begins at first through the one that begins at last, with the blank lines
        under them when another part follows, to just before the part that begins at before, every line of them as read; whether each is
        a part's first line. A move before one of the moved parts moves nothing."""
        parts = self.parts
        starts = [start for start, _ in parts]
        if not {first, last, before} <= set(starts) or last < first:
            return False
        if not first <= before <= last:
            after = starts.index(last) + 1
            end = parts[after - 1][1]
            while after < len(starts) and end + 1 < starts[after] and not self.lines[end + 1].strip():
                end += 1
            self.moved = (self._noted_from(first), end, self._noted_from(before))
        return True

    def _noted_from(self, start: int) -> int:
        """The first of the comment lines just above the part that begins at start, written as far in as it, which are
        a note on that part and move with it; start when none is (card 10009186a00f). The comment lines that carry the
        block's examples (``EXAMPLES_SAID``) belong to the block, not to the part under them, and stay."""
        while start - 1 >= self.opened and depth_of(self.lines[start - 1]) == depth_of(self.lines[start]) and self._is_note(self.lines[start - 1]):
            start -= 1
        return start

    def _is_note(self, line: str) -> bool:
        words = self.comment_words(line)
        return words is not None and not EXAMPLES_SAID.match(words)

    def parts_taken(self, first: int, last: int) -> bool:
        """Take out the parts from the one that begins at first through the one that begins at last, with the blank
        lines that parted them from the part above, or, when no part is above, from the part below, so parts parted by
        blank lines, as a shared story file's steps are, stay parted by one; whether each is a part's first line. Taking
        every part out leaves what the writing writes in a block with nothing in it, such as Python's pass."""
        parts = self.parts
        starts = [start for start, _ in parts]
        if not {first, last} <= set(starts) or last < first:
            return False
        start, end = first, parts[starts.index(last)][1]
        if first != starts[0]:
            while not self.lines[start - 1].strip():
                start -= 1
        elif last != starts[-1]:
            while not self.lines[end + 1].strip():
                end += 1
        self.taken = (start, end)
        if first == starts[0] and last == starts[-1]:
            inner = indent_of(self.lines[self.opening]) + self.writing.language.indent
            self.put = (start, [f"{inner}{line}" for line in getattr(self.writing, "empty_block", []) or []])
        return True

    def opening_rendered(self, opening: str) -> List[str]:
        """The lines as read, the one that opens its block written as opening at the indent it was read at."""
        return [*self.lines[: self.opening], f"{indent_of(self.lines[self.opening])}{opening}", *self.lines[self.opening + 1:]]

    def call_said(self, words: Tuple[int, int], said: str) -> List[str]:
        """The lines as read, those that open its block written with said in place of what stands at words in them, as
        where a formatter wrapped the call and its words are on a line of their own."""
        text = "\n".join(self.lines[self.opening:self.opened])
        return [*self.lines[: self.opening], *f"{text[:words[0]]}{said}{text[words[1]:]}".split("\n"), *self.lines[self.opened:]]

    def named_rendered(self, lines: List[str], name: str) -> List[str]:
        """lines, the lines as read and written again, with each comment line above the opening that names the story
        (``Story: ...``) naming it name, its comment mark and indent kept."""
        return [_STORY_SAID.sub(lambda said: f"{said.group('lead')}{name}", line) if at < self.opening else line for at, line in enumerate(lines)]

    def marked_rendered(self, lines: List[str], written: List[str], at: int) -> List[str]:
        """lines, the lines as read and written again, with the marked lines replaced by written, each a comment at
        the indent the first was read at; put in before the line at at, at its indent, when none was marked."""
        start, end = (self.marked[0], self.marked[-1] + 1) if self.marked else (at, at)
        indent = indent_of(lines[start])
        return [*lines[:start], *(f"{indent}{self.writing.language.comment(line)}" for line in written), *lines[end:]]

    def edit_rendered(self, lines: List[str]) -> List[str]:
        """lines, the lines as read and written again, with what the edit puts in, moves or takes out: nothing for a span
        taken out, else the part put in at its place, the parts moved before the part they go before, or the parts
        taken out."""
        if self.taken_out:
            return []
        if self.rewritten is not None:
            return self.rewritten
        if self.moved is not None:
            return self._moved_rendered(lines)
        if self.taken is not None:
            start, end = self.taken
            return [*lines[:start], *(self.put[1] if self.put is not None else []), *lines[end + 1:]]
        if self.put is None:
            return lines
        at, block = self.put
        return [*lines[:at], *block, *lines[at + self.replaced:]]


    def _moved_rendered(self, lines: List[str]) -> List[str]:
        """lines with the stretch of parts moved before the part they go before. A stretch that ends the block, with no
        blank line after it, takes the blank lines that parted it from the part above along, put just after it, so
        parts parted by blank lines, as a story's scenarios are, stay parted."""
        start, end, before = self.moved
        gap = start
        while before < start and gap > before and not lines[gap - 1].strip() and lines[end].strip():
            gap -= 1
        block, rest = [*lines[start:end + 1], *lines[gap:start]], [*lines[:gap], *lines[end + 1:]]
        at = before if before < start else before - len(block)
        return [*rest[:at], *block, *rest[at:]]


def indent_of(line: str) -> str:
    """The spaces line is indented by."""
    return line[: len(line) - len(line.lstrip())]


class StoryTestLines:
    """*StoryTestLines* is what a story, a scenario or a step of a story test in code does with its span once its
    format's adapter read it (*SpanAsRead*): where each part of its block is written, read again after an edit, which
    tells the knowledge graph where a part put in went (``parts_placed``); the names an edit's lines call declared
    (``names_declared``); its parts moved; its block taken out."""

    # How a story test in its language declares the names it calls.
    declared_names: type
    # The edits that write a call, whose name the story test may not declare yet.
    _WRITES_CALLS = ("step_put", "step_said", "scenario_put", "background_put", "given_put")

    def span_written(self, lines: "StoryTestBlock", read: "StoryTestLines", before: List[str]) -> bool:
        """Write its block as the edit leaves it, once it is sure the story test keeps every scenario and every line of a
        person's the edit does not take out, and still reads as code (*StoryTestKept*). An edit that leaves every other
        line as read is written over the lines as read: taken over them as rendered, whose opening line is in the quotes
        of the format, a line put in above a call in others was written as that line changed into two, and the node was
        then looked for a line too high."""
        span = read.span_as_read
        return lines.rendered_keeping(before if span.rewritten is None else span.lines, self.span_render(read), span.lines_given_up)

    def names_declared(self, place: Optional[Location], operation: str) -> None:
        """Declare each name its block at place calls once operation is written there (*DeclaredNames*)."""
        if operation in self._WRITES_CALLS:
            self.span_lines_edited(self.persisted_on.file_texts, place, operation).names_declared(self.declared_names)

    def parts_placed(self, lines: "StoryTestBlock", adapter: type) -> List[Location]:
        """Where each part of its block, lines, is written in the story test, as the adapter reads the block; none when
        the block opens no node of its kind."""
        read = self.span_read(lines.text, adapter)
        return [] if read is None else [lines.location_of(start, end) for start, end in read.span_as_read.placed]

    def story_named_in(self, lines: List[str]) -> str:
        """The name lines, its block, give its story themselves, as each scenario's decorator in a shared story file
        does, where no block of the story holds it; empty for a block written inside its story's, which names none."""
        return ""

    def scenario_named_in(self, lines: List[str]) -> str:
        """The scenario the decorator lines open with names, as a shared story file's does; empty for any other line."""
        return ""

    def _parts_moved(self, read: "StoryTestLines", arguments: Dict[str, Any]) -> None:
        """Move read's parts from the one that begins at arguments' first through the one that begins at its last
        before the one that begins at its before, each counted from its span's first line; refused when one of them
        begins no part."""
        if not read.span_as_read.parts_moved(arguments["first"], arguments["last"], arguments["before"]):
            raise OwnLinesNotWritten(self, "parts_moved")

    def _parts_taken(self, read: "StoryTestLines", arguments: Dict[str, Any]) -> None:
        """Take out read's parts from the one that begins at arguments' first through the one that begins at its last,
        each counted from its span's first line; refused when one of them begins no part."""
        if not read.span_as_read.parts_taken(arguments["first"], arguments["last"]):
            raise OwnLinesNotWritten(self, "parts_taken")

    def _section_written(self, read: "StoryTestLines", operation: str, arguments: Dict[str, Any]) -> bool:
        """Whether operation is an edit of read's comment lines or its backgrounds, its lines written so
        (*SectionInCode*); refused when its block has no place for what the edit writes."""
        if operation not in SectionInCode.EDITS:
            return False
        read.span_as_read.rewritten = SectionInCode(read.span_as_read, isinstance(read, Scenario)).made(operation, arguments)
        if read.span_as_read.rewritten is None:
            raise OwnLinesNotWritten(self, operation)
        return True

    def code_taken(self, operation: str, arguments: Dict[str, Any]) -> List[Tuple[int, str]]:
        """The code operation, which takes a background or a given of one out, would take out of its block
        (*SectionInCode* ``code_taken``)."""
        return SectionInCode(self.span_as_read, isinstance(self, Scenario)).code_taken(operation, arguments)

    def _taken_out(self, read: "StoryTestLines", operation: str) -> bool:
        """Whether operation takes read's block out, marking it so."""
        read.span_as_read.taken_out = operation == "remove"
        return read.span_as_read.taken_out
