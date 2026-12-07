"""IncrementNodeLines. The lines a thin slice writes one increment on: its heading and everything under it up to the next
increment's heading, which a move of the increment moves, every increment's heading numbered again in order."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.node_lines import NodeLines
from harness.markdown.identity_mark import IdentityMark

from cdd_guidance.practices.stories.model.markdown.map_reading import described
from cdd_guidance.practices.stories.model.markdown.thin_slice import _INCREMENT_H3, _STORIES_LABEL, NumberedIncrements

if TYPE_CHECKING:
    from harness.graph.graph import Node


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
        headed = {_INCREMENT_H3.match(IdentityMark(line).words).group(2): at for at, line in enumerate(self._stripped, start=1) if _heads_increment(line)}
        for node in self._in_graph.nodes():
            if node.source is not None and node.source.file == self._file and node.name in headed:
                node.source.start_line = node.source.end_line = headed[node.name]


def _heads_increment(line: str) -> bool:
    return bool(_INCREMENT_H3.match(IdentityMark(line.strip()).words))
