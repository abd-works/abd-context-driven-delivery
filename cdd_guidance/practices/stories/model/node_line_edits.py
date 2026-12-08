"""NodeLineEdits. An edit of a story map saved at the lines of the nodes it changed, which the knowledge graph gives
each node by its path, so every other line of the file stays as a person wrote it."""

from __future__ import annotations

from harness.markdown.identity_mark import IdentityMark


class NodeLineEdits:
    """The lines an edit changes, found by writing the map before and after the edit in its own format: each line that
    differs must be the own line of a node the edit changed, such as a renamed story's heading, which the knowledge
    graph found at the node's path and says is written at one of ``lines`` (the line, counted from 1, each changed
    node starts at in the file). Each such line is written over the line of the file that still says what the map
    before the edit wrote there. An edit that changes any other line, such as one that adds, removes or moves a node,
    or a description, cannot be saved this way and answers none."""

    def __init__(self, before: str, after: str, lines: list[int]) -> None:
        self._before = before.splitlines()
        self._after = after.splitlines()
        self._lines = sorted(set(lines))

    def applied_to(self, text: str) -> str | None:
        """text, the file as it is, with each changed node's line written over; none when the edit changes a line no
        changed node starts at, or the file no longer holds that line where the graph gives it."""
        if len(self._before) != len(self._after):
            return None
        written = text.splitlines(keepends=True)
        taken: set[int] = set()
        for before, after in zip(self._before, self._after):
            if before == after:
                continue
            index = self._index_of(before, written, taken)
            if index is None:
                return None
            taken.add(index)
            ending = written[index][len(written[index].rstrip("\r\n")):]
            written[index] = after + ending
        return "".join(written)

    def _index_of(self, before: str, written: list[str], taken: set[int]) -> int | None:
        """The index in written of the one changed node's line that still says before, read without the identity mark a
        file written before nodes were named by their paths may still carry; none when no such line, or more than one,
        does."""
        found = [line - 1 for line in self._lines if 0 < line <= len(written) and line - 1 not in taken and IdentityMark(written[line - 1].rstrip("\r\n")).words.rstrip() == before.rstrip()]
        return found[0] if len(found) == 1 else None
