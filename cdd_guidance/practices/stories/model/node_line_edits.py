"""NodeLineEdits. An edit of a story map saved at the lines of the nodes it changed, which the knowledge graph gives
each node, so every other line of the file stays as a person wrote it."""

from __future__ import annotations

from harness.markdown.identity_mark import IdentityMark


class NodeLineEdits:
    """The lines an edit changes, found by writing the map before and after the edit in its own format: each line that
    differs must be a node's own line, carrying the node's identity before and after, such as a renamed story's
    heading. Each such line is written over the line the knowledge graph says the node is written at in the file
    (``lines``: the line each identity is written at). An edit that changes any other line, such as one that adds,
    removes or moves a node, or a description, cannot be saved this way and answers none."""

    def __init__(self, before: str, after: str, lines: dict[str, int]) -> None:
        self._before = before.splitlines()
        self._after = after.splitlines()
        self._lines = lines

    def applied_to(self, text: str) -> str | None:
        """text, the file as it is, with each changed node's line written over; none when the edit changes a line no
        node owns, or the file no longer holds a changed node at the line the graph gives it."""
        if len(self._before) != len(self._after):
            return None
        written = text.splitlines(keepends=True)
        for before, after in zip(self._before, self._after):
            if before == after:
                continue
            index = self._index_of(before, after, written)
            if index is None:
                return None
            ending = written[index][len(written[index].rstrip("\r\n")):]
            written[index] = after + ending
        return "".join(written)

    def _index_of(self, before: str, after: str, written: list[str]) -> int | None:
        """The index in written of the line the node that before and after both write is at; none when they write no
        one node, or the graph's line for it no longer carries it."""
        identity = IdentityMark(before).identity
        if not identity or IdentityMark(after).identity != identity or identity not in self._lines:
            return None
        index = self._lines[identity] - 1
        if not 0 <= index < len(written) or IdentityMark(written[index]).identity != identity:
            return None
        return index
