"""A story map's markdown with one node moved, or removed, by moving or taking out the lines it is written on."""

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
        headed = set(self._heading_lines())
        shift = self._level(target) - level
        block = self._ended([self._shifted(self._lines[at], shift) if at in headed else self._lines[at] for at in range(start, end)])
        rest = self._lines[:start] + self._lines[end:]
        at = target if target < start else target - (end - start)
        self._span = (start, end, len(block), at)
        return "".join(rest[:at] + block + rest[at:])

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

    def line_after(self, line: int) -> int:
        """The line, counted from 1, that line of the text is at once the last node was moved or removed: a line moved
        goes with its node, a line between where the node was and where it went moves up or down past it, and a line
        after a node removed moves up by as many lines as it took out."""
        if self._span is None:
            return line
        start, end, put, at = self._span
        index = line - 1
        if start <= index < end:
            return at + (index - start) + 1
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
