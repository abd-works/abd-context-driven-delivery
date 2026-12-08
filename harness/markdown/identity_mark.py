"""IdentityMark. The identity mark a markdown line written before nodes were named by their paths may still carry, as a
trailing comment (``<!-- id:st-4k2p9x -->``). Every markdown reader takes a node's words without it, and no writer
writes one, so a file read and written again holds names only: the knowledge graph names every node by its path."""

from __future__ import annotations

import re

# How an old mark was spelled: two letters of the node's type, a dash, six letters and digits.
_MARK = re.compile(r"\s*<!--\s*id:[0-9a-z]{2}-[0-9a-z]{6}\s*-->\s*$")


class IdentityMark:
    """One markdown line, with or without the identity mark at its end."""

    def __init__(self, line: str) -> None:
        self._ending = "\n" if line.endswith("\n") else ""
        self._line = line[: len(line) - len(self._ending)]
        self._found = _MARK.search(self._line)

    @property
    def words(self) -> str:
        """The line without its mark or its line ending."""
        return self._line[: self._found.start()] if self._found else self._line

    @property
    def unmarked(self) -> str:
        """The line without its mark, with the spaces it ends in, such as a markdown line break, and its line ending."""
        trailing = self._line[len(self._line.rstrip()):]
        return f"{self.words.rstrip()}{trailing}{self._ending}"
