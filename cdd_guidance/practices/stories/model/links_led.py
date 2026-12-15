"""The relative links of a markdown document led to where the file or the heading each reaches is now, once an edit of an
epic, a story or a scenario moved or renamed it: what moved says where (*FilesMoved*, *HeadingsMoved*), and
``links_led`` writes each link of one document that reached it."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Protocol

from harness.graph.file_lines import long_path
from harness.markdown.markdown import MarkdownText, heading_anchor
from harness.markdown.relative_links import RELATIVE_LINK


class Moved(Protocol):
    """Story files or headings an edit gave another place."""

    @property
    def named(self) -> str:
        """Text every document that links one of them holds, so only those documents are opened."""

    def place_now(self, reached: Path, anchor: str) -> tuple[Path, str] | None:
        """The file and anchor a link to the file reached at anchor, ``#story-pay`` or empty, leads to now; none when
        this moved neither."""


class FilesMoved:
    """The file old at new now, or every file of the folder old at the same place under new, as a move of story files put
    them. A file that is not at its new place is not moved, and a link to one that a move made earlier left behind is
    led there by the next."""

    def __init__(self, old: Path, new: Path) -> None:
        self._old, self._new = old, new

    @property
    def named(self) -> str:
        return self._old.name

    def place_now(self, reached: Path, anchor: str) -> tuple[Path, str] | None:
        if not reached.is_relative_to(self._old):
            return None
        there = self._new / reached.relative_to(self._old)
        return (there, anchor) if long_path(there).exists() else None


class HeadingsMoved:
    """Headings of file that another file, or another anchor, names now: anchors gives each old anchor its new one, both
    without the ``#``, in the file now."""

    def __init__(self, file: Path, now: Path, anchors: dict[str, str]) -> None:
        self._file, self._now, self._anchors = file, now, anchors

    @property
    def named(self) -> str:
        return f"{self._file.name}#"

    def place_now(self, reached: Path, anchor: str) -> tuple[Path, str] | None:
        if reached != self._file or anchor[1:] not in self._anchors:
            return None
        return self._now, f"#{self._anchors[anchor[1:]]}"


def anchors_by_line(text: str) -> dict[int, str]:
    """The anchor of each heading of text, markdown, by its line."""
    return {section.start_line: section.anchor for section in MarkdownText(text).sections()}


def anchors_followed(text: str, line: int, now: str, now_line: int) -> dict[str, str]:
    """The anchor of each heading of the section headed at line of text, with the one the same words have in the section
    headed at now_line of now, where the section went; a heading added to it there is passed over."""
    there = iter(_headings_of_section(now, now_line))
    followed: dict[str, str] = {}
    for words, anchor in _headings_of_section(text, line):
        found = next((now_anchor for now_words, now_anchor in there if now_words == words), None)
        if found is None:
            break
        followed[anchor] = found
    return followed


def _headings_of_section(text: str, line: int) -> list[tuple[str, str]]:
    """Each heading of the section headed at line of text, as its words read as an anchor, and its anchor."""
    sections, lines = MarkdownText(text).sections(), text.splitlines()
    section = next(each for each in sections if each.start_line == line)
    return [(heading_anchor(lines[each.start_line - 1].lstrip("#").strip()), each.anchor) for each in sections if section.start_line <= each.start_line <= section.end_line]


def links_led(text: str, folder: Path, moved: Moved) -> tuple[str, dict[str, str]]:
    """text, markdown written in folder, with each relative link to what moved moved leading where that is now, every
    other link as it is; with each target rewritten, its anchor in it, old to new."""
    rewritten: dict[str, str] = {}

    def led_there(link: re.Match) -> str:
        target, anchor = link.group("target"), link.group("anchor") or ""
        place = moved.place_now(Path(os.path.normpath(folder / target)), anchor)
        if place is None:
            return link.group(0)
        rewritten[f"{target}{anchor}"] = f"{Path(os.path.relpath(place[0], folder)).as_posix()}{place[1]}"
        return f"]({rewritten[f'{target}{anchor}']})"

    return RELATIVE_LINK.sub(led_there, text), rewritten
