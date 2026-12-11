"""IncrementNodeLines. The lines a thin slice writes one increment on: its heading and everything under it up to the next
increment's heading, which a move of the increment moves, every increment's heading numbered again in order."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from harness.graph.node_lines import NodeLines

from harness.graph.heading_node_lines import start_taken_out

from cdd_guidance.practices.stories.model.markdown.map_reading import described
from cdd_guidance.practices.stories.model.markdown.thin_slice import _INCREMENT_H3, _STORIES_LABEL, NumberedIncrements

if TYPE_CHECKING:
    from harness.graph.graph import Node

# An increment named by its number anywhere in a thin slice: its heading, or a note that mentions it.
_MENTIONED_NUMBER = re.compile(r"\bIncrement\s+(\d+)\b", re.IGNORECASE)


class IncrementNodeLines(NodeLines):
    """*IncrementNodeLines* are the lines a thin slice writes one increment on: its ``### Increment n: name`` heading,
    its outcome, notes and the bullets of the stories it delivers, up to the next increment's heading or the file's
    end. A move takes them out and puts them before another increment's heading, ending them with a blank line as an
    increment written before another is, then numbers every heading in the order they are written
    (*NumberedIncrements*); each increment's node is put at its heading's new line."""

    @property
    def _span(self) -> tuple[int, int]:
        lines = self._stripped
        start = self._node.source.start_line
        end = start
        while end < len(lines) and not _heads_increment(lines[end]):
            end += 1
        return start, end

    def described(self, description: str) -> bool:
        """Write description as the lines between its heading and the label above its stories, between blank lines;
        whether it did, which it does not when no such label is written under its heading."""
        start, end = self._span
        lines = self._stripped
        label = next((at for at in range(start + 1, end + 1) if lines[at - 1].strip() == _STORIES_LABEL), None)
        if label is None:
            return False
        self._replace(start + 1, label - 1, described(description) or [""])
        return True

    def taken_out(self) -> None:
        """Take out its lines, the last increment of the file taking the blank lines above it with it, so the file ends
        as it did, and number every heading in order (*NumberedIncrements*): its number stays unused, as a merged
        increment's does, so no other increment's number changes."""
        start, end = self._span
        self._replace(start_taken_out(self._stripped, start, end), end, [])
        self._numbered()

    def increment_put_after(self, name: str) -> None:
        """Put a new increment called name just after its own lines, apart from them by a blank line, numbered one past
        every increment number the file writes (``_highest_number``), as the thin slice writes an increment delivering no
        story yet: its heading and the label above its stories."""
        start, end = self._span
        apart = [""] if self._stripped[end - 1].strip() else []
        heading = f"### Increment {self._highest_number + 1}: {name}"
        self._replace(end + 1, end, [*apart, heading, "", _STORIES_LABEL])

    @property
    def number(self) -> int:
        """The number its heading carries."""
        return int(_INCREMENT_H3.match(self._stripped[self._node.source.start_line - 1].strip()).group(1))

    @property
    def _highest_number(self) -> int:
        """The highest increment number the file writes, in a heading or in a note that mentions an increment merged or
        retired, such as "Increment 15 (Track Changes In Git) is worked with this one": a new increment numbered at or
        below it would take a number the file already uses for another."""
        mentioned = [int(found) for line in self._stripped for found in _MENTIONED_NUMBER.findall(line)]
        return max([self.number, *mentioned])

    def _numbered(self) -> None:
        """Every increment heading of the file numbered again in order; the same lines, so no node moves."""
        held = "".join(self._file_lines)
        text = NumberedIncrements(held).numbered()
        if text != held:
            self._texts.write(self._path, text.splitlines(keepends=True))

    def moved_before(self, other: Node) -> bool:
        """Move its lines to just before other's heading; whether it moved, which it does not before a line of its own."""
        start, end = self._span
        target = other.source.start_line
        if start <= target <= end:
            return False
        held = self._file_lines
        block = list(held[start - 1:end])
        ending = self._texts.new_line(self._path)
        if not block[-1].endswith(("\n", "\r")):
            block[-1] += ending
        if block[-1].strip():
            block.append(ending)
        rest = held[:start - 1] + held[end:]
        at = target - 1 if target < start else target - 1 - (end - start + 1)
        text = NumberedIncrements("".join(rest[:at] + block + rest[at:])).numbered()
        self._texts.write(self._path, text.splitlines(keepends=True))
        self._moved(lambda line: line)
        self._place_increments()
        return True

    def _place_increments(self) -> None:
        """Put each increment node read from this file at the line its heading is now written on."""
        headed = {_INCREMENT_H3.match(line).group(2): at for at, line in enumerate(self._stripped, start=1) if _heads_increment(line)}
        for node in self._in_graph.nodes():
            if node.source is not None and node.source.file == self._file and node.name in headed:
                node.source.start_line = node.source.end_line = headed[node.name]


def _heads_increment(line: str) -> bool:
    return bool(_INCREMENT_H3.match(line.strip()))
