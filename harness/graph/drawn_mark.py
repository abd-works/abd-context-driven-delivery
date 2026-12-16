"""DrawnMark. The mark a tool's draw of a drawing, a board or a page carries in the file itself: a hash of the rest of its
text, so wherever git takes the file, through a commit, a merge or a checkout, the text still says whether a tool drew
it as it is (card 791212d98a69). Git alone cannot tell: a person's edit made in draw.io and committed is held by git as
it is, just as a tool's draw a merge brought is. A draw.io drawing carries it on its top element, a whiteboard board as
a field of its own beside the ones CDD keeps there already, and an HTML page as a comment after its doctype (card
e2a3eca59432)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import PurePath

from harness.markdown.format import Format

# The drawings and boards a person changes on a canvas, by their suffix in small letters: a file a person saved as
# MAP.DRAWIO is a drawing all the same (card 31469da3fb10).
CANVAS_SUFFIXES = frozenset({Format("drawio").extension, Format("claude_artifact").extension})
# The pages a render draws, by their suffix in small letters; only one carrying a mark was drawn by a tool, since most
# HTML a repository holds no tool drew (card 31469da3fb10).
PAGE_SUFFIXES = frozenset({Format("html").extension})
# The drawings, boards and pages a tool marks as its draw, by their suffix in small letters: a page is drawn by a render
# as a drawing is, so a person's committed edit of one is kept the same way (card e2a3eca59432).
MARKED_SUFFIXES = CANVAS_SUFFIXES | PAGE_SUFFIXES


def suffix_of(path: "str | PurePath") -> str:
    """The suffix of the file at path in small letters, as the suffixes above are kept."""
    return PurePath(path).suffix.lower()


_MARK_NAME = "cddDrawn"
# Bytes of the hash: enough that a person's change never makes the text the mark was taken of by chance.
_HASH_BYTES = 16


def _as_git_keeps(text: str) -> str:
    """text as git keeps it on every checkout: a line end git turns into two letters on Windows as one, and a
    byte-order mark an editor put first left out."""
    return text.removeprefix("\ufeff").replace("\r\n", "\n")


def _line_end_of(text: str) -> str:
    """The line end text is saved with, so the line a mark takes is written as every other line of it is: two letters
    where its lines end in two, as git takes a file out on Windows."""
    return "\r\n" if "\r\n" in text else "\n"


class _OnTopElement:
    """The mark as an attribute of a draw.io drawing's top element, written after the element's name."""

    _TOP = re.compile(r"<(?:mxfile|mxGraphModel)\b[^>]*>")
    _NAMED = re.compile(r"<(?:mxfile|mxGraphModel)\b")
    _MARK = re.compile(rf' {_MARK_NAME}="([0-9a-f]*)"')

    def holds(self, text: str) -> bool:
        return self._TOP.search(text) is not None

    def said(self, text: str) -> str | None:
        top = self._TOP.search(text)
        found = self._MARK.search(text, *top.span()) if top is not None else None
        return found.group(1) if found is not None else None

    def unmarked(self, text: str) -> str:
        start, end = self._TOP.search(text).span()
        return text[:start] + self._MARK.sub("", text[start:end], count=1) + text[end:]

    def marked(self, unmarked: str, hashed: str) -> str:
        named = self._NAMED.search(unmarked).end()
        return f'{unmarked[:named]} {_MARK_NAME}="{hashed}"{unmarked[named:]}'


class _BoardField:
    """The mark as the first field of a whiteboard board, whose file CDD keeps fields of its own in already (``board``,
    ``published_by``) that no board in Claude holds."""

    _OPEN = re.compile(r"\A\ufeff?\s*\{")
    _MARK = re.compile(rf'(?:\r?\n)? *"{_MARK_NAME}": "([0-9a-f]*)",?')

    def holds(self, text: str) -> bool:
        """Whether text is a whole board: a file no board can be read from, such as one cut short, takes no mark, so it
        is left as the person saved it (story_map_edits_spec)."""
        if self._OPEN.match(text) is None:
            return False
        try:
            return isinstance(json.loads(text.removeprefix("\ufeff")), dict)
        except ValueError:
            return False

    def said(self, text: str) -> str | None:
        found = self._MARK.search(text, self._OPEN.match(text).end())
        return found.group(1) if found is not None else None

    def unmarked(self, text: str) -> str:
        opened = self._OPEN.match(text).end()
        return text[:opened] + self._MARK.sub("", text[opened:], count=1)

    def marked(self, unmarked: str, hashed: str) -> str:
        opened = self._OPEN.match(unmarked).end()
        rest = unmarked[opened:]
        after = "," if rest.strip() != "}" else ""
        return f'{unmarked[:opened]}{_line_end_of(unmarked)} "{_MARK_NAME}": "{hashed}"{after}{rest}'


class _PageComment:
    """The mark as a comment of an HTML page, after its doctype so the browser draws the page as written, else first."""

    _PAGE = re.compile(r"<!doctype html|<html\b", re.IGNORECASE)
    _DOCTYPE = re.compile(r"\A\ufeff?\s*<!doctype[^>]*>(?:\r?\n)?", re.IGNORECASE)
    _MARK = re.compile(rf'<!-- {_MARK_NAME}="([0-9a-f]*)" -->(?:\r?\n)?')

    def holds(self, text: str) -> bool:
        return self._PAGE.search(text) is not None

    def said(self, text: str) -> str | None:
        found = self._MARK.search(text)
        return found.group(1) if found is not None else None

    def unmarked(self, text: str) -> str:
        return self._MARK.sub("", text, count=1)

    def marked(self, unmarked: str, hashed: str) -> str:
        doctype = self._DOCTYPE.match(unmarked)
        at = doctype.end() if doctype is not None else 0
        return f'{unmarked[:at]}<!-- {_MARK_NAME}="{hashed}" -->{_line_end_of(unmarked)}{unmarked[at:]}'


# Where each kind of text takes its mark, asked in order: a drawing first, since its text holds no board's brace first.
_PLACES = (_OnTopElement(), _BoardField(), _PageComment())


class DrawnMark:
    """The mark of text, a drawing, a board or a page: what it says once marked as a tool's draw, what it says without
    the mark, and whether the mark it carries is the one its text was drawn with. Text with no place for a mark carries
    none and takes none."""

    def __init__(self, text: str) -> None:
        self._text = text
        self._place = next((place for place in _PLACES if place.holds(text)), None)

    @property
    def unmarked(self) -> str:
        """The text without its mark."""
        return self._text if self._place is None else self._place.unmarked(self._text)

    @property
    def marked(self) -> str:
        """The text marked as a tool's draw of it as it is: the mark it carries replaced by the one of its text."""
        if self._place is None:
            return self._text
        unmarked = self.unmarked
        return self._place.marked(unmarked, self._hash_of(unmarked))

    @property
    def is_drawn_by_a_tool(self) -> bool:
        """Whether the text carries the mark of a tool's draw of it as it is: one a person changed since, or a text no tool
        marked, does not."""
        if self._place is None:
            return False
        said = self._place.said(self._text)
        return said is not None and said == self._hash_of(self.unmarked)

    def _hash_of(self, unmarked: str) -> str:
        """The hash of unmarked as git keeps it on every checkout: a line end git turns into two letters on Windows
        counted as one, and a byte-order mark an editor put first left out, so a draw committed on one checkout keeps its
        mark on another."""
        return hashlib.blake2b(_as_git_keeps(unmarked).encode("utf-8"), digest_size=_HASH_BYTES).hexdigest()

    @property
    def carries_a_mark(self) -> bool:
        """Whether the text carries a mark at all, holding or not: a drawing drawn before tools marked their draws carries
        none, and neither does one draw.io saved, which writes its top elements anew."""
        return self._place is not None and self._place.said(self._text) is not None

    def draws_as(self, other: str) -> bool:
        """Whether the text draws what other, another text of the same drawing, board or page, draws: the same once each
        mark is left out and each line ends as git keeps it, since git takes a drawing out with Windows line ends on one
        checkout and a render writes it with the file's own, so a drawing nobody touched still draws as the model does
        (card 31469da3fb10)."""
        return _as_git_keeps(self.unmarked) == _as_git_keeps(DrawnMark(other).unmarked)
