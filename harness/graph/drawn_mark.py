"""DrawnMark. The mark a tool's draw of a drawing carries in the file itself: a hash of the rest of its text, written on
the drawing's top element, so wherever git takes the file, through a commit, a merge or a checkout, the text still says
whether a tool drew it as it is (card 791212d98a69). Git alone cannot tell: a person's edit made in draw.io and
committed is held by git as it is, just as a tool's draw a merge brought is."""

from __future__ import annotations

import hashlib
import re

# The top element of a draw.io drawing, which the mark is written on.
_TOP = re.compile(r"<(?:mxfile|mxGraphModel)\b[^>]*>")
# The top element's name, which the mark is written after.
_TOP_NAMED = re.compile(r"<(?:mxfile|mxGraphModel)\b")
_MARK_NAME = "cddDrawn"
_MARK = re.compile(rf' {_MARK_NAME}="[0-9a-f]*"')
# Bytes of the hash: enough that a person's change never makes the text the mark was taken of by chance.
_HASH_BYTES = 16


class DrawnMark:
    """The mark of text, a drawing: what it says once marked as a tool's draw, what it says without the mark, and
    whether the mark it carries is the one its text was drawn with. Text that is no draw.io drawing, such as a whiteboard
    board, carries none and takes none."""

    def __init__(self, text: str) -> None:
        self._text = text
        self._top = _TOP.search(text)

    @property
    def unmarked(self) -> str:
        """The text without its mark."""
        if self._top is None:
            return self._text
        start, end = self._top.span()
        return self._text[:start] + _MARK.sub("", self._text[start:end], count=1) + self._text[end:]

    @property
    def marked(self) -> str:
        """The text marked as a tool's draw of it as it is: the mark it carries replaced by the one of its text."""
        if self._top is None:
            return self._text
        unmarked = self.unmarked
        named = _TOP_NAMED.search(unmarked).end()
        return f'{unmarked[:named]} {_MARK_NAME}="{self._hash_of(unmarked)}"{unmarked[named:]}'

    @property
    def is_drawn_by_a_tool(self) -> bool:
        """Whether the text carries the mark of a tool's draw of it as it is: one a person changed since, or a text no tool
        marked, does not."""
        if self._top is None:
            return False
        said = _MARK.search(self._text, *self._top.span())
        return said is not None and said.group(0) == f' {_MARK_NAME}="{self._hash_of(self.unmarked)}"'

    def _hash_of(self, unmarked: str) -> str:
        """The hash of unmarked as git keeps it on every checkout: a line end git turns into two letters on Windows
        counted as one, so a draw committed on one checkout keeps its mark on another."""
        kept = unmarked.removeprefix("\ufeff").replace("\r\n", "\n")
        return hashlib.blake2b(kept.encode("utf-8"), digest_size=_HASH_BYTES).hexdigest()
