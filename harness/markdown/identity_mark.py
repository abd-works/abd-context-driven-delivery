"""IdentityMark. The identity a markdown line carries for the node it writes, as a trailing comment
(``<!-- id:st-4k2p9x -->``), which a rendered page does not show. Every markdown reader takes a node's words without it,
and every writer keeps it, so a node renamed in markdown is still the node another format writes."""

from __future__ import annotations

import re

# How an identity is spelled (``minted_identity``): two letters of the node's type, a dash, six letters and digits. Every
# format that carries an identity reads it by this one pattern.
IDENTITY_SHAPE = r"[0-9a-z]{2}-[0-9a-z]{6}"
_MARK = re.compile(rf"\s*<!--\s*id:({IDENTITY_SHAPE})\s*-->\s*$")


class IdentityMark:
    """One markdown line, with or without the identity mark at its end."""

    def __init__(self, line: str) -> None:
        self._ending = "\n" if line.endswith("\n") else ""
        self._line = line[: len(line) - len(self._ending)]
        self._found = _MARK.search(self._line)

    @property
    def identity(self) -> str:
        """The identity the line names; empty when it carries none."""
        return self._found.group(1) if self._found else ""

    @property
    def words(self) -> str:
        """The line without its mark or its line ending."""
        return self._line[: self._found.start()] if self._found else self._line

    @property
    def unmarked(self) -> str:
        """The line without its mark, with the spaces it ends in, such as a markdown line break, and its line ending."""
        trailing = self._line[len(self._line.rstrip()):]
        return f"{self.words.rstrip()}{trailing}{self._ending}"

    def on(self, identity: str) -> str:
        """The line carrying identity in place of any it carried, with the spaces it ends in, such as a markdown line
        break, after the mark, and its line ending; the line as it is for no identity."""
        if not identity:
            return self._line + self._ending
        trailing = self._line[len(self._line.rstrip()):]
        return f"{self.words.rstrip()} <!-- id:{identity} -->{trailing}{self._ending}"
