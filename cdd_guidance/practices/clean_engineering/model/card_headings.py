"""CardHeadings, HeadingLink. The headings of the markdown documents of a project and the links that lead to them:
which class's card a link names. A link to a heading an edit gives other words is led to it by the markdown writer
(*HeadingLinks*, in harness/graph)."""

from __future__ import annotations

import posixpath
import re
from pathlib import Path
from typing import TYPE_CHECKING, Iterator, NamedTuple
from urllib.parse import unquote

from harness.markdown.markdown import MarkdownText

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.class_references import ClassReferences

_LINK = re.compile(r"\[(?P<words>[^\]]*)\]\((?P<file>[^)#\s]*)#(?P<anchor>[^)\s]+)\)")
_MARKDOWN = ".md"


class HeadingLink(NamedTuple):
    """A link written in a line of a document: its words, the heading it leads to, by document and line, none for one
    that leads nowhere, and where in the line its words and its anchor start and end."""

    words: str
    leads_to: tuple[Path, int] | None
    words_at: tuple[int, int]
    anchor_at: tuple[int, int]


class CardHeadings:
    """The headings of each markdown document of references' project, as the graph's edits leave them."""

    def __init__(self, references: "ClassReferences") -> None:
        self._references = references
        self._anchored: dict[Path, dict[str, int]] = {}
        self._as_linked: dict[Path, dict[int, str]] = {}

    def read_as(self, document: Path, at: int, text: str) -> None:
        """Take the heading at that line of document as text, what it read when the links to it were written: an edit
        made on the card has given it other words already."""
        self._as_linked.setdefault(document, {})[at] = text
        self._anchored.pop(document, None)

    def _lines_linked(self, document: Path) -> list[str]:
        """The lines of document with each heading as the links to it were written."""
        as_linked = self._as_linked.get(document, {})
        return [as_linked.get(at, text) for at, text in enumerate(self._references.document_lines(document), 1)]

    def links_in(self, document: Path, text: str) -> Iterator[HeadingLink]:
        """Each link to a heading that text, a line of document, writes."""
        for found in _LINK.finditer(text):
            yield HeadingLink(found["words"], self._at(document, found["file"], found["anchor"]), found.span("words"), found.span("anchor"))

    def _at(self, document: Path, file: str, anchor: str) -> tuple[Path, int] | None:
        linked = Path(posixpath.normpath(posixpath.join(document.parent.as_posix(), unquote(file)))) if file else document
        line = self._anchors_of(linked).get(unquote(anchor)) if linked.suffix == _MARKDOWN else None
        return (linked, line) if line is not None else None

    def _anchors_of(self, document: Path) -> dict[str, int]:
        if document not in self._anchored:
            self._anchored[document] = _anchors(self._lines_linked(document)) if document.is_file() else {}
        return self._anchored[document]


def _anchors(lines: list[str]) -> dict[str, int]:
    """The line of each heading of a document's lines, by the anchor a link names it by."""
    return {section.anchor: section.start_line for section in MarkdownText("".join(lines)).sections()}
