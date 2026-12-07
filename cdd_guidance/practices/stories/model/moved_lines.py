"""A story map's markdown with one node moved, removed or added, by moving, taking out or putting in the lines it is
written on."""

from __future__ import annotations

import re

_HEADING = re.compile(r"^(#{1,6}) ")
_FENCE = re.compile(r"^\s*(```|~~~)")


class MovedLines:
    """*MovedLines* is the markdown of a story map with one epic, sub-epic or story moved to just before another: the
    lines it is written on, its heading, the lines under it and every node under it, down to the next heading as high
    as its own, are taken out and put back before the other node's heading, each heading among them raised or lowered
    by as many levels as the other node's heading stands above or below its own. A node removed has those lines taken
    out and put nowhere. Every other line of the file stays as it was, so a move or a removal writes only that node's
    lines instead of writing the whole map again. A node is found by the identity
    mark at the end of its heading (``<!-- id:st-4k2p9x -->``); a heading inside a fenced block is no heading."""

    def __init__(self, text: str) -> None:
        self._lines = text.splitlines(keepends=True)
        # Where the last move took its lines from and put them, once moved: the first line taken, the line after the
        # last, how many lines it put back (one more when it ended them with a blank line), and where among the lines
        # left it put them.
        self._span: tuple[int, int, int, int] | None = None

    def moved(self, identity: str, before: str) -> str | None:
        """The text with the node identity moved to just before the node before; none when either is not written in it
        or before is written under the node moved, which no move can put before itself."""
        headings = self._headings()
        start, target = headings.get(identity), headings.get(before)
        if start is None or target is None or start == target:
            return None
        level = self._level(start)
        end = self._end_of(start, level)
        if start < target < end:
            return None
        block = self._ended(self._block_shifted(start, end, self._level(target) - level))
        rest = self._lines[:start] + self._lines[end:]
        at = target if target < start else target - (end - start)
        self._span = (start, end, len(block), at)
        return "".join(rest[:at] + block + rest[at:])

    def moved_under(self, identity: str, parent: str) -> str | None:
        """The text with the node identity moved to be the last node under the node parent, after every line parent and
        the nodes under it are written on, its headings one level below parent's; none when either is not written in it
        or parent is written under the node moved, which no move can put under itself."""
        headings = self._headings()
        start, holder = headings.get(identity), headings.get(parent)
        if start is None or holder is None or start == holder:
            return None
        end = self._end_of_nodes(start)
        if start < holder < end:
            return None
        block = self._ended(self._block_shifted(start, end, self._level(holder) + 1 - self._level(start)))
        # The node that ended the file takes the blank lines above it, which parted it from the node before, with it.
        while end == len(self._lines) and start and not self._lines[start - 1].strip():
            start -= 1
        rest = self._lines[:start] + self._lines[end:]
        holder_end = self._end_of_nodes(holder)
        at = min(holder_end, start) if holder_end <= end else holder_end - (end - start)
        if at == len(rest):
            block = self._at_the_end(rest, block)
        self._span = (start, end, len(block), at)
        return "".join(rest[:at] + block + rest[at:])

    def _end_of_nodes(self, start: int) -> int:
        """The line after the last line of the node whose heading is at start and of the nodes under it, each found by
        its identity mark: a heading below them that carries none, such as a map's closing ``## Scope boundary``, is no
        node of theirs, whatever its level."""
        marked, end = set(self._headings().values()), self._end_of(start, self._level(start))
        last = max((at for at in marked if start < at < end), default=start)
        return next((at for at in self._heading_lines() if at > last and (at not in marked or self._level(at) <= self._level(last))), len(self._lines))

    def _block_shifted(self, start: int, end: int, shift: int) -> list[str]:
        """The lines start to end, each heading among them raised or lowered by shift levels."""
        headed = set(self._heading_lines())
        return [self._shifted(self._lines[at], shift) if at in headed else self._lines[at] for at in range(start, end)]

    @staticmethod
    def _at_the_end(rest: list[str], block: list[str]) -> list[str]:
        """block as the file's last lines once put after rest: a blank line between it and the line above, and none after
        it, so the file ends as it did."""
        if rest and not rest[-1].endswith("\n"):
            rest[-1] += "\n"
        lead = ["\n"] if rest and rest[-1].strip() else []
        return [*lead, *block[:-1]] if block and not block[-1].strip() else [*lead, *block]

    def removed(self, identity: str) -> str | None:
        """The text with the node identity, and every node under it, taken out; none when it is not written in it. The
        file's last node takes the blank line above it with it, so the file ends as it did."""
        start = self._headings().get(identity)
        if start is None:
            return None
        end = self._end_of(start, self._level(start))
        while end == len(self._lines) and start and not self._lines[start - 1].strip():
            start -= 1
        self._span = (start, end, 0, start)
        return "".join(self._lines[:start] + self._lines[end:])

    def added(self, rendered: str, identity: str) -> str | None:
        """The text with the node identity added where rendered, the whole map as its format writes it with that node,
        writes it: its heading, the one line a node just added is written on, put just after the lines of the heading
        rendered writes before it, before the next heading of the text, every other line left as it was. None when
        rendered does not write the node, or writes before it a heading the text does not carry the identity of."""
        written = MovedLines(rendered)
        start = written._headings().get(identity)
        before = written._identity_above(start) if start is not None else None
        after = self._headings().get(before) if before is not None else None
        if after is None:
            return None
        block = [written._lines[start]]
        lines = list(self._lines)
        at = next((each for each in self._heading_lines() if each > after), len(lines))
        if at == len(lines) and lines and not lines[-1].endswith("\n"):
            lines[-1] += "\n"
        lead = ["\n"] if at and lines[at - 1].strip() else []
        block = [*lead, *self._ended(block)] if at < len(lines) else [*lead, *self._ended(block)[:-1]]
        self._lines, self._span = lines, (at, at, len(block), at)
        return "".join(lines[:at] + block + lines[at:])

    def rewritten(self, text: str) -> str:
        """text, the file once an edit wrote some of its lines anew, such as the description under one heading: the
        lines between those both texts start and end with taken as written over by the lines text has there, so
        ``line_after`` moves every line below them by as many lines as the edit added or took out."""
        written = text.splitlines(keepends=True)
        same = min(len(self._lines), len(written))
        start = next((at for at in range(same) if self._lines[at] != written[at]), same)
        tail = next((back for back in range(same - start) if self._lines[-1 - back] != written[-1 - back]), same - start)
        self._span = (start, len(self._lines) - tail, len(written) - tail - start, start)
        return text

    def _identity_above(self, line: int) -> str | None:
        """The identity of the nearest heading above line; none when that heading carries none, or no heading is."""
        above = [at for at in self._heading_lines() if at < line]
        mark = re.search(r"<!-- id:([\w-]+) -->\s*$", self._lines[above[-1]]) if above else None
        return mark.group(1) if mark else None

    def line_after(self, line: int) -> int:
        """The line, counted from 1, that line of the text is at once the last node was moved or removed: a line moved
        goes with its node, a line between where the node was and where it went moves up or down past it, and a line
        after a node removed moves up by as many lines as it took out."""
        if self._span is None:
            return line
        start, end, put, at = self._span
        index = line - 1
        if start <= index < end:
            # A line written over goes no further than the last line written in its place.
            return at + (min(index - start, put - 1) if put else index - start) + 1
        left = index if index < start else index - (end - start)
        return (left if left < at else left + put) + 1

    def _headings(self) -> dict[str, int]:
        """The line each identity's heading is written at."""
        found: dict[str, int] = {}
        for at in self._heading_lines():
            mark = re.search(r"<!-- id:([\w-]+) -->\s*$", self._lines[at])
            if mark:
                found[mark.group(1)] = at
        return found

    def _heading_lines(self) -> list[int]:
        """Every line that is a heading, outside fenced blocks."""
        headings, fenced = [], False
        for at, line in enumerate(self._lines):
            if _FENCE.match(line):
                fenced = not fenced
            elif not fenced and _HEADING.match(line):
                headings.append(at)
        return headings

    def _level(self, at: int) -> int:
        return len(_HEADING.match(self._lines[at]).group(1))

    def _end_of(self, start: int, level: int) -> int:
        """The line after the last line of the node whose heading is at start: the next heading as high as its own."""
        return next((at for at in self._heading_lines() if at > start and self._level(at) <= level), len(self._lines))

    @staticmethod
    def _ended(block: list[str]) -> list[str]:
        """block ending in a blank line, as a node written before another is, though it was the last in the file."""
        if block and not block[-1].endswith("\n"):
            block = [*block[:-1], block[-1] + "\n"]
        return block if block and not block[-1].strip() else [*block, "\n"]

    @staticmethod
    def _shifted(line: str, levels: int) -> str:
        """line with its heading raised or lowered by levels; any other line as it is."""
        heading = _HEADING.match(line)
        if heading is None or not levels:
            return line
        return "#" * max(1, len(heading.group(1)) + levels) + line[len(heading.group(1)):]
