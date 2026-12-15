"""HeadingNodeLines. The lines a node headed in a markdown file is written on: its heading and the lines under it up to
the next heading, which a move takes with every node headed under it, raising or lowering each heading by as many
levels as it moves, and a removal takes out with them; no other line of the file."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Callable

from harness.graph.node_lines import NodeLines

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.location import Location

# A markdown heading: its marks, then its words.
_HEADING = re.compile(r"^(?P<marks>#{1,6})\s+\S")
# A line of prose, as a description under a heading is written: words, not a member, list, fence, table or emphasis.
_PROSE = re.compile(r"^\s*[A-Za-z0-9`\[(\"']")
# The levels a heading of marks stands at; an outline written as indented lines stands below them all.
MARKED_LEVELS = 6


class HeadingNodeLines(NodeLines):
    """*HeadingNodeLines* are the lines a markdown file writes one headed node on: its heading, and the lines under it
    up to the next heading (``heads_next``) or the end of what the file's headed nodes hold (``ends_outline``). A
    format whose headings are written otherwise, such as a story map's outline of `(E)` and `(S)` lines, says how it
    tells a heading and its level."""

    def heads_next(self, line: str) -> bool:
        """Whether line opens the next headed node, which ends a node's lines."""
        return bool(_HEADING.match(line))

    def level_of(self, line: str) -> int:
        """How high the heading line stands: its count of heading marks."""
        found = _HEADING.match(line)
        return len(found.group("marks")) if found else MARKED_LEVELS + 1

    def ends_outline(self, line: str) -> bool:
        """Whether line ends what the file's headed nodes hold, such as the document's own sections after a story map."""
        return False

    @property
    def _span(self) -> tuple[int, int]:
        lines = self._stripped
        start = self._start
        end = start
        while end < len(lines) and not self.heads_next(lines[end]):
            end += 1
        return start, end

    def described(self, description: str) -> None:
        """Write description as the paragraphs just under its heading, in place of the ones there, every line after them
        as it was, such as a class card's members; no paragraph for an empty description."""
        held = self.text
        heading, under = held[0], held[1:]
        at = 0
        while at < len(under) and (not under[at].strip() or _PROSE.match(under[at])):
            at += 1
        rest = under[at:]
        paragraph = ["", *description.strip().splitlines()] if description.strip() else []
        ending = [""] * (len(under) - len(without_blank_end(under)))
        self.write_over([heading, *paragraph, *(["", *rest] if rest else ending)])

    def put_after_with_under(self, lines: list[str]) -> int:
        """Put in lines, the own lines of a node just added under this one, after its heading, the lines under it and
        every node headed under it, parted from them by a blank line; the blank lines that ended them stay after the new
        lines, so this node and each node holding it ends on the new lines and the file ends as it did. Answer the line
        the new node begins on."""
        start, end = self._span_with_under
        own_end = start + len(without_blank_end(self._stripped[start:end]))
        put = ["", *without_blank_end(lines)]
        holders = self._holders_ending_on(own_end) if own_end == end else []
        # With a blank line after its lines, the nodes holding it end past the new lines already.
        self._replace(own_end + 1, own_end, put)
        for each in holders:
            each.source.end_line = own_end + len(put)
        return _first_written(own_end + 1, put)

    def _holders_ending_on(self, line: int) -> list[Node]:
        """This node and each node holding it that ends on line, which a line put in just after it moves no end of."""
        return [each for each in self._in_graph.nodes() if each.source is not None and each.source.file == self._file and each.source.start_line <= self._start and each.source.end_line == line]

    def put_after(self, lines: list[str]) -> int:
        """Put in lines, the own lines of a node just added beside this one, after its heading, the lines under it, every
        node headed under it and the blank lines that end them, then a blank line before the next heading; after a
        blank line when they end the file. Answer the line the new node begins on."""
        end = self._span_with_under[1]
        own = without_blank_end(lines)
        put = ["", *own] if self._stripped[end - 1].strip() else [*own, ""]
        self._replace(end + 1, end, put)
        return _first_written(end + 1, put)

    def put_before(self, lines: list[str]) -> int:
        """Put in lines, the own lines of a node just added beside this one, just before its heading, parted from it and
        from the line above by a blank line. Answer the line the new node begins on."""
        start = self._start
        parted = start == 1 or not self._stripped[start - 2].strip()
        put = [*([] if parted else [""]), *without_blank_end(lines), ""]
        self._replace(start, start - 1, put)
        return _first_written(start, put)

    def of(self, other: Node) -> HeadingNodeLines:
        """The heading and lines of other, a node written in this file."""
        return type(self)(other, self._texts, self._place_of(other))

    def taken_out_with_under(self) -> None:
        """Take out its heading, the lines under it and every epic or story under it (``_span_with_under``); the last
        node of the file takes the blank lines above it with it, so the file ends as it did."""
        start, end = self._span_with_under
        self._replace(start_taken_out(self._stripped, start, end), end, [])

    def moved_before(self, other: Node) -> bool:
        """Move its heading, the lines under it and every epic or story under it to just before other's heading, each
        heading among them raised or lowered by as many levels as other's heading stands above or below its own; whether
        it moved, which it does not when other is under it, when either is written as indented lines with no heading
        marks, or when its heading and description meet the next heading without a blank line, which a move puts before
        another node."""
        lines = self._stripped
        start, end = self._span_with_under
        target = self.start_of(other)
        heads = [self.level_of(lines[start - 1]), self.level_of(lines[target - 1])]
        if start <= target <= end or max(heads) > MARKED_LEVELS:
            return False
        own = start + len(without_blank_end(lines[start:end]))
        if own == start < end and (start == 1 or not lines[start - 2].strip()) and self._listed_above(lines, target):
            # Its heading alone between blank lines, moved into a list of headings on the lines after each other: the
            # blank lines below it are taken out first, the one above it left to part what stood around it.
            self._replace(start + 1, end, [])
            lines, end, target = self._stripped, start, self.start_of(other)
        if (start > 1 and lines[start - 2].strip()) or (lines[end - 1].strip() and own == start):
            # Listed on the line after the node above it, or a heading alone on the line before the next: the blank
            # lines around it part a list from the nodes beside it, so they stay where they are and only its own lines
            # move.
            end = own
        elif lines[end - 1].strip() and not (end == len(lines) and start > 1):
            return False
        ending = self._texts.new_line(self._path)
        block = [f"{self._shifted(line, heads[1] - heads[0])}{ending}" for line in lines[start - 1:end]]
        if lines[end - 1].strip() and end == len(lines) and not self._listed_above(lines, start):
            # Its lines end the file with no blank line after them: they move with the blank line above them, put in
            # above the blank line before other's heading, so the file ends as it did, on the lines above them; before
            # a heading on the file's first line, the blank line goes after them, between them and that heading. Listed
            # on the line after the node above it, there is no blank line above them to take: only its own lines move,
            # never the heading above them (card 0d9abe774e6d). Other's heading listed on the line after the node above
            # it has no blank line before it: they go just before other's heading, their blank line parting them from
            # that node, which stays where it is (card 87fa1ecc2ab3).
            if target == 1:
                lines_written = self._file_lines
                self._write([*block, lines_written[start - 2], *lines_written[:start - 2]], _ending_block_first(start, end))
            else:
                self._move_block(start - 1, end, target if self._listed_above(lines, target) else target - 1, [ending, *block])
            return True
        self._move_block(start, end, target, block)
        return True

    def _listed_above(self, lines: list[str], target: int) -> bool:
        """Whether the line above line target holds text, as a heading listed on the line after another's does; a
        heading on the file's first line has nothing above it."""
        return target > 1 and bool(lines[target - 2].strip())

    def moved_under(self, parent: Node, before: Node | None = None) -> bool:
        """Move its heading, the lines under it and every epic or story under it to be the last lines of parent and the
        nodes under parent, or, with before, a node headed under parent, to just before its heading (``moved_before``),
        each heading one level below parent's; whether it moved, which it does not under a node of its own, when either
        is written as indented lines with no heading marks, when a heading would stand below the last level of marks, or
        when no blank line parts its lines from those beside them. Listed on the lines after another's heading or before
        one, it goes into parent's list (``_listed_under``)."""
        lines = self._stripped
        start, end = self._span_with_under
        held_start, held_end = self.start_of(parent), self._last_line_under(parent)
        heads = [self.level_of(lines[start - 1]), self.level_of(lines[held_start - 1])]
        if start <= held_start <= end or max(heads) > MARKED_LEVELS or self._deepest_level(lines[start - 1:end]) + heads[1] + 1 - heads[0] > MARKED_LEVELS:
            return False
        if before is not None:
            return self.moved_before(before)
        follows_blank = start > 1 and not lines[start - 2].strip()
        if self._listed_above(lines, start) or (lines[end - 1].strip() and end < len(lines)):
            return self._listed_under(parent, heads[1] + 1 - heads[0])
        ending = self._texts.new_line(self._path)
        block = [f"{self._shifted(line, heads[1] + 1 - heads[0])}{ending}" for line in lines[start - 1:end]]
        if lines[held_end - 1].strip():
            # Parent's lines end the file with no blank line after them: its lines go after them with the blank line
            # above them, the blank lines after them left to part what stood around them, so the file ends as it did.
            own = len(without_blank_end(lines[start - 1:end]))
            if follows_blank:
                self._move_block(start - 1, start + own - 1, held_end + 1, [ending, *block[:own]])
            return follows_blank
        if lines[end - 1].strip() and not (end == len(lines) and follows_blank):
            return False
        if lines[end - 1].strip():
            # Its lines end the file with no blank line after them: they move with the blank line above them, put in
            # before the blank line that ends parent's lines, so the file ends as it did, on the lines above them.
            self._move_block(start - 1, end, held_end, [ending, *block])
            return True
        self._move_block(start, end, held_end + 1, block)
        return True

    def _listed_under(self, parent: Node, levels: int) -> bool:
        """Move its heading and the lines under it, each heading levels lower, to just after the last line of parent and
        the nodes under parent: on the line after it when that is the heading of a node under parent, in the list they
        stand in, else parted from it by a blank line. The blank lines around its list stay where they are, since they
        part the list from the nodes beside it. Always moves."""
        lines, (start, end) = self._stripped, self._span_with_under
        own = start + len(without_blank_end(lines[start:end]))
        held_start, held_end = self.start_of(parent), self._last_line_under(parent)
        last = held_start + len(without_blank_end(lines[held_start:held_end]))
        if last == own:
            return True
        ends_list = last > held_start and self.heads_next(lines[last - 1])
        if not ends_list and (last == len(lines) or not lines[last].strip()):
            self._replace(last + 1, last, [""])
            start, own, last = (each + 1 if each > last else each for each in (start, own, last))
            last += 1
            lines = self._stripped
        ending = self._texts.new_line(self._path)
        self._move_block(start, own, last + 1, [f"{self._shifted(line, levels)}{ending}" for line in lines[start - 1:own]])
        return True

    def _deepest_level(self, lines: list[str]) -> int:
        """The lowest level a heading of marks among lines stands at."""
        return max(level for line in lines if self.heads_next(line) and (level := self.level_of(line)) <= MARKED_LEVELS)

    def _place_of(self, other: Node) -> Location | None:
        """other's place in this file when it is read from another; none when it is read from this one."""
        if other.source is not None and other.source.file == self._file:
            return None
        return next(place for place in other.places.values() if place.file == self._file)

    @property
    def _start(self) -> int:
        """The line of its heading in its file: where the node is read from, or its place there when it is read from
        another file, such as a class card whose class code declares."""
        return self._place.line if self._place is not None else self._node.source.start_line

    def start_of(self, other: Node) -> int:
        """The line of other's heading in this file: where other is read from, or its place in this file."""
        place = self._place_of(other)
        return other.source.start_line if place is None else place.line

    @property
    def level(self) -> int:
        """How high its heading stands."""
        return self.level_of(self._stripped[self._start - 1])

    @property
    def _span_with_under(self) -> tuple[int, int]:
        """Its first and last lines with every epic or story under it: up to the next heading as high as its own, or
        the first of the document's own sections."""
        lines = self._stripped
        start = self._start
        level = self.level_of(lines[start - 1])
        end = start
        while end < len(lines) and not self.ends_outline(lines[end]) and not (self.heads_next(lines[end]) and self.level_of(lines[end]) <= level):
            end += 1
        return start, end

    def _last_line_under(self, parent: Node) -> int:
        """The line this node goes after when it is put last under parent: the last of parent's and those headed under it."""
        return self.of(parent)._span_with_under[1]

    def _shifted(self, line: str, levels: int) -> str:
        """line with its epic or story heading marks raised or lowered by levels; any other line as it is."""
        marks = re.match(r"^#{1,6}(?= )", line)
        if marks is None or not levels or not self.heads_next(line):
            return line
        return "#" * max(1, len(marks.group(0)) + levels) + line[len(marks.group(0)):]


def without_blank_end(lines: list[str]) -> list[str]:
    """lines without the blank lines they end with."""
    end = len(lines)
    while end and not lines[end - 1].strip():
        end -= 1
    return lines[:end]


def start_taken_out(lines: list[str], start: int, end: int) -> int:
    """The first line to take out with the lines start to end of a markdown file: start, or, when they end the file,
    the first of the blank lines above them, so the file ends as it did."""
    while end == len(lines) and start > 1 and not lines[start - 2].strip():
        start -= 1
    return start


def _first_written(at: int, put: list[str]) -> int:
    """The first line with text among put, the lines put in at line at."""
    return at + next((index for index, line in enumerate(put) if line.strip()), 0)


def _ending_block_first(start: int, end: int) -> Callable[[int], int]:
    """Where a line goes once lines start to end, which end the file after the blank line start - 1, are put first,
    that blank line after them and every line above it after that."""
    size = end - start + 1

    def line_after(line: int) -> int:
        if start <= line <= end:
            return line - start + 1
        return size + 1 if line == start - 1 else line + size + 1

    # The lines moved, which a node holding them at its end keeps its end by (``NodeLines._move_source``).
    line_after.span = (start, end)
    return line_after
