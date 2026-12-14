"""NotesListing. A list a story's notes hold under a heading of its own, such as its Domain terms or its Evidence."""

from __future__ import annotations

import re
from typing import List, Optional, Tuple

from harness.markdown.markdown import link_words

_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
_ITEM = re.compile(r"^\s*[-*]\s+(.*)$")
# The marks around a term, and what its line says of it after a dash.
_TERM = re.compile(r"^\W*(?P<term>.*?)\W*(?:\s[-–—:]\s.*)?$")


def term_said(item: str) -> str:
    """The term an item of a list names: its words without their link, their marks, or what is said of it."""
    return _TERM.match(link_words(item)).group("term").strip().casefold()


class NotesListing:
    """*NotesListing* is the list notes, a story's, hold under the heading called heading; ``written`` answers the notes
    with other items in its place."""

    def __init__(self, notes: str, heading: str) -> None:
        self._lines = notes.splitlines()
        self._heading = heading

    @property
    def items(self) -> List[str]:
        """What each line of the list says, in order."""
        place = self._place
        return [found.group(1).strip() for line in self._lines[place[0] + 1:place[1]] if (found := _ITEM.match(line))] if place else []

    def written(self, items: List[str]) -> str:
        """The notes with items as the list: an item that names only a term the list holds already keeps that term's line,
        with its link and what is said of it; no heading is left over no items."""
        held = {term_said(item): item for item in self.items}
        lines = [f"- {held.get(item.strip().casefold(), item.strip())}" for item in items]
        place = self._place
        first, last = place if place else (len(self._lines), len(self._lines))
        heading = self._lines[first] if place else f"### {self._heading}"
        block = [heading, "", *lines] if lines else []
        parts = ["\n".join(part).strip("\n") for part in (self._lines[:first], block, self._lines[last:])]
        return "\n\n".join(part for part in parts if part)

    @property
    def _place(self) -> Optional[Tuple[int, int]]:
        """The line of its heading and the line after its section; none when the notes hold no such heading."""
        headed = [(at, found) for at, line in enumerate(self._lines) if (found := _HEADING.match(line))]
        at = next((each for each, (_, found) in enumerate(headed) if found.group(2).casefold() == self._heading.casefold()), None)
        if at is None:
            return None
        level = len(headed[at][1].group(1))
        return headed[at][0], next((line for line, found in headed[at + 1:] if len(found.group(1)) <= level), len(self._lines))
