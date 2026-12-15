"""NotesListing. A list a story's notes hold under a heading of its own, such as its Domain terms or its Evidence, as a
list, a table or lines of text.
DescribedNotes. The notes under a heading of a scenarios file with a description written in, every other section kept."""

from __future__ import annotations

import re
from typing import List, Optional, Tuple

from harness.graph.heading_node_lines import without_blank_end
from harness.markdown.markdown import link_words

_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
_ITEM = re.compile(r"^\s*[-*]\s+(.*)$")
# A row of a table, the cells between its outer bars; the rule under its heading row.
_ROW = re.compile(r"^\s*\|(.*)\|\s*$")
_RULE_ROW = re.compile(r"^\s*\|[\s:|-]+\|\s*$")
# The marks around a term, and what its line says of it after a dash.
_TERM = re.compile(r"^\W*(?P<term>.*?)\W*(?:\s[-–—:]\s.*)?$")


def term_said(item: str) -> str:
    """The term an item of a list names: its words without their link, their marks, or what is said of it."""
    return _TERM.match(link_words(item)).group("term").strip().casefold()


class NotesListing:
    """*NotesListing* is the list notes, a story's, hold under the heading called heading, in the form the notes hold it:
    the items of a list, the rows of a table under its heading row, or else each line of text; ``written`` answers the
    notes with other items in its place, in the same form, the words above and below them kept. An Evidence table read
    as no items was replaced by a list, and the words above a list were lost, at the first edit (card 9d08cfbe8d98)."""

    def __init__(self, notes: str, heading: str) -> None:
        self._lines = notes.splitlines()
        self._heading = heading

    @property
    def items(self) -> List[str]:
        """What each item of the list says, in order."""
        return [self._form.said(self._section[at]) for at in self._form.places]

    def written(self, items: List[str]) -> str:
        """The notes with items as the list: an item that names only a term the list holds already keeps that term's line,
        with its link and what is said of it. A list the notes hold left with no items is written as its heading alone,
        which the notes' description reads as the list taken out (*DescribedNotes*); none is written for notes with no
        such list, and a list the notes have no heading for is added after them under one."""
        held = {term_said(item): item for item in self.items}
        kept = [held.get(item.strip().casefold(), item.strip()) for item in items]
        place = self._place
        first, last = place if place else (len(self._lines), len(self._lines))
        if not kept:
            block = [self._lines[first]] if place else []
        elif place:
            block = [self._lines[first], *self._section_with(kept)]
        else:
            block = [f"### {self._heading}", "", *_ListForm().lines(kept)]
        parts = ["\n".join(part).strip("\n") for part in (self._lines[:first], block, self._lines[last:])]
        return "\n\n".join(part for part in parts if part)

    def _section_with(self, items: List[str]) -> List[str]:
        """The lines under its heading with items in place of the items it holds, the lines above and below them kept;
        after the lines it holds when it holds no item yet."""
        section, form = self._section, self._form
        if not form.places:
            return [*without_blank_end(section), *form.gap_above, *form.lines(items)]
        return [*section[:form.places[0]], *form.lines(items), *section[form.places[-1] + 1:]]

    @property
    def _section(self) -> List[str]:
        """The lines under its heading, up to the next heading as high or higher; none when the notes have no such heading."""
        place = self._place
        return self._lines[place[0] + 1:place[1]] if place else []

    @property
    def _form(self) -> "_ListForm":
        """How its section holds its items: as a list when any line is an item of one, else as a table when any line is
        a row of one, else as lines of text; as a list when it holds nothing."""
        section = self._section
        return next((form for form in (_ListForm(), _TableForm(), _TextForm()) if form.read_from(section)), _ListForm())

    @property
    def _place(self) -> Optional[Tuple[int, int]]:
        """The line of its heading and the line after its section; none when the notes hold no such heading."""
        headed = [(at, found) for at, line in enumerate(self._lines) if (found := _HEADING.match(line))]
        at = next((each for each, (_, found) in enumerate(headed) if found.group(2).casefold() == self._heading.casefold()), None)
        if at is None:
            return None
        level = len(headed[at][1].group(1))
        return headed[at][0], next((line for line, found in headed[at + 1:] if len(found.group(1)) <= level), len(self._lines))


class _ListForm:
    """Items as the items of a list, ``- item``: ``places`` are the lines of a section that hold one."""

    # What stands between the lines above and the first item written where it held none: a blank line, or none for
    # the rows of a table, which run on from its heading row.
    gap_above = [""]

    def __init__(self) -> None:
        self.places: List[int] = []

    def read_from(self, section: List[str]) -> bool:
        """Find the lines of section holding an item; whether there are any."""
        self.places = [at for at, line in enumerate(section) if self._holds(line)]
        return bool(self.places)

    def _holds(self, line: str) -> bool:
        return _ITEM.match(line) is not None

    def said(self, line: str) -> str:
        return _ITEM.match(line).group(1).strip()

    def lines(self, items: List[str]) -> List[str]:
        return [f"- {item}" for item in items]


class _TableForm(_ListForm):
    """Items as the rows of a table, ``| cell | cell |``, each item the cells of its row between its outer bars: its
    heading row and the rule under it are the table's own, kept above its rows."""

    gap_above: List[str] = []

    def read_from(self, section: List[str]) -> bool:
        rows = [at for at, line in enumerate(section) if _ROW.match(line)]
        self.places = [at for at in rows[1:] if not _RULE_ROW.match(section[at])]
        return bool(rows)

    def said(self, line: str) -> str:
        return _ROW.match(line).group(1).strip()

    def lines(self, items: List[str]) -> List[str]:
        return [f"| {item} |" for item in items]


class _TextForm(_ListForm):
    """Items as lines of text, each a paragraph of its own."""

    def _holds(self, line: str) -> bool:
        return bool(line.strip())

    def said(self, line: str) -> str:
        return line.strip()

    def lines(self, items: List[str]) -> List[str]:
        return [line for item in items for line in ("", item)][1:]


class DescribedNotes:
    """*DescribedNotes* are the notes under a heading of a scenarios file, a story's or a sub-epic's, with a description
    written in: the description's text before its first heading takes the place of the notes' text before theirs, each
    section the description heads takes the place of the notes' section of the same heading, or follows the others when
    the notes have none, and every other section stays as written. A description of one paragraph then keeps the
    Domain terms and Evidence the notes hold under their own headings (card df1025fcc70a). A section the description
    heads with no lines under its heading takes the notes' section of that heading out (card 7d75879f25c3), as a story's
    last domain term or evidence taken out leaves no heading over nothing."""

    def __init__(self, notes: str) -> None:
        self._notes = notes

    def described(self, description: str) -> str:
        """The notes with description written in."""
        paragraph, given = _parted(description)
        _held_paragraph, held = _parted(self._notes)
        emptied = {key for key, section in given if not any(line.strip() for line in section[1:])}
        by_heading = {key: section for key, section in given}
        sections = [by_heading.pop(key, section) for key, section in held if key not in emptied]
        sections += [section for key, section in given if key in by_heading and key not in emptied]
        parts = ["\n".join(part).strip("\n") for part in (paragraph, *sections)]
        return "\n\n".join(part for part in parts if part)


def _parted(text: str) -> Tuple[List[str], List[Tuple[str, List[str]]]]:
    """The lines of text before its first heading, and each section after it: the words of its heading, cased alike,
    with its lines, which run to the next heading as high as its own or higher."""
    lines = text.splitlines()
    headed = [(at, found) for at, line in enumerate(lines) if (found := _HEADING.match(line))]
    if not headed:
        return lines, []
    sections: List[Tuple[str, List[str]]] = []
    at = 0
    while at < len(headed):
        start, found = headed[at]
        level = len(found.group(1))
        after = next((each for each in range(at + 1, len(headed)) if len(headed[each][1].group(1)) <= level), len(headed))
        end = headed[after][0] if after < len(headed) else len(lines)
        sections.append((found.group(2).casefold(), lines[start:end]))
        at = after
    return lines[:headed[0][0]], sections
