"""CardHeadings, HeadingLink, Called. The headings of the markdown documents of a project and the links that lead to them: which
class's card a link names, and each link that must follow a heading an edit gives other words, since a link to
`#late--job` leads nowhere once `## Late : Job` is `## Late : Task` (card e8ba6f4fecb3)."""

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


class Called(NamedTuple):
    """A class an edit renames: its card's heading, by document and line, and the names it had and has."""

    heading: tuple[Path, int]
    old: str
    new: str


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

    ## the links that follow a heading

    def followed(self, reworded: dict[Path, dict[int, str]], written: dict[Path, list[str]], called: "Called | None") -> dict[Path, list[str]]:
        """The lines of each document that links to one of the headings reworded gives other words, by document and line,
        each such link leading to the heading as it now reads, and one whose words are the class's old name alone, in
        prose as on a card, called its new one, when it has one; written are the lines of the documents the edit wrote already, which a
        link's line is taken from."""
        anchors = {at: anchor for document, lines in reworded.items() for at, anchor in self._anchors_changed(document, lines)}
        if not anchors:
            return {}
        reworded_anchors = sorted({re.escape(old) for document in reworded for old, line in self._anchors_of(document).items() if (document, line) in anchors})
        linking = re.compile(rf"#(?:{'|'.join(reworded_anchors)})\)")
        changed = {}
        for document in dict.fromkeys([*written, *self._references.documents_writing(linking)]):
            lines = written.get(document) or self._references.document_lines(document)
            now = [self._leading(document, line, anchors, called) if linking.search(line) else line for line in lines]
            if now != lines:
                changed[document] = now
        return changed

    def _anchors_changed(self, document: Path, lines: dict[int, str]) -> Iterator[tuple[tuple[Path, int], str]]:
        """Each heading of document that has another anchor once lines are written over its own, with that anchor:
        another heading of the same words is numbered by its place among them, so it may change too."""
        reads = [lines.get(at, text) for at, text in enumerate(self._references.document_lines(document), 1)]
        now = {line: anchor for anchor, line in _anchors(reads).items()}
        for anchor, line in self._anchors_of(document).items():
            if now.get(line, anchor) != anchor:
                yield (document, line), now[line]

    def led_to_again(self, document: Path, at: int, was: str) -> list[str]:
        """Have each link to the heading at line at of document, which an edit just wrote over was, lead to it as it now
        reads; each document written, by its path from the project."""
        now = self._references.document_lines(document)[at - 1]
        if now == was:
            return []
        self.read_as(document, at, was)
        written = self.followed({document: {at: now}}, {}, None)
        for each, lines in written.items():
            # Read again first when another hand changed it, which leaves its links where they stand on their lines.
            self._references.lines_now(each)
            self._references.texts.write(each, lines)
        return [self._references.relative(each) for each in written]

    def _leading(self, document: Path, line: str, anchors: dict[tuple[Path, int], str], called: "Called | None") -> str:
        for link in reversed(list(self.links_in(document, line))):
            if link.leads_to in anchors:
                start, end = link.anchor_at
                line = f"{line[:start]}{anchors[link.leads_to]}{line[end:]}"
            if called is not None and link.leads_to == called.heading and link.words.strip("`*") == called.old:
                start, end = link.words_at
                line = f"{line[:start]}{link.words.replace(called.old, called.new)}{line[end:]}"
        return line


def _anchors(lines: list[str]) -> dict[str, int]:
    """The line of each heading of a document's lines, by the anchor a link names it by."""
    return {section.anchor: section.start_line for section in MarkdownText("".join(lines)).sections()}
