"""MergedLineEdits. An edit of a story map merged into a file that does not read back exactly as its format writes it,
so a move, an add or a remove saves without writing over the lines a person holds otherwise."""

from __future__ import annotations

from difflib import SequenceMatcher
from typing import NamedTuple


# A heading, or an item of a list, such as a story an increment delivers, is a paragraph of its own.
_STARTS_PARAGRAPH = ("#", "- ", "* ")


class _Paragraph(NamedTuple):
    """A heading, or lines written together, and the blank lines after it."""

    lines: tuple[str, ...]
    blanks: int


class MergedLineEdits:
    """The paragraphs an edit changes, found by writing the map before and after the edit in its own format, merged into
    the file where the file holds those same paragraphs (a three-way merge: the format's text before the edit is the
    common ancestor of the file and of the edited text). A paragraph is a heading, or lines written together, with the
    blank lines after it. Each paragraph the edit removes or replaces must be one the file holds as the format wrote it,
    found wherever the file holds it, and each paragraph it adds goes before the one the file holds after it, else after the one before it. An edit that
    touches a paragraph the file holds otherwise answers none, so the save is refused rather than write over it."""

    def __init__(self, before: str, after: str) -> None:
        self._before = _paragraphs(before.splitlines())
        self._after = _paragraphs(after.splitlines())

    def applied_to(self, text: str) -> str | None:
        """text, the file as it is, with the edit merged in; none when the edit touches a paragraph the file holds
        otherwise."""
        lines = text.splitlines()
        written = _paragraphs(lines)
        held = _held_at([paragraph.lines for paragraph in self._before], [paragraph.lines for paragraph in written])
        changes = []
        for tag, start, end, added_start, added_end in SequenceMatcher(None, self._before, self._after, autojunk=False).get_opcodes():
            if tag == "equal":
                continue
            change = _change_in_file(held, start, end, len(written))
            if change is None:
                return None
            changes.append((*change, self._after[added_start:added_end]))
        merged: list[_Paragraph | None] = list(written)
        for at, removed, _ in changes:
            for place in removed:
                merged[place] = None
        insertions: dict[int, list[_Paragraph]] = {}
        for at, _, added in changes:
            insertions.setdefault(at, []).extend(added)
        ends = {id(written[-1])} if written else set()
        ends.update({id(self._after[-1])} if self._after else set())
        return _text_of(merged, insertions, lines, _ending_of(text), ends)


def _paragraphs(lines: list[str]) -> list[_Paragraph]:
    """lines as paragraphs: a heading or a list item starts one, and a blank line ends one; blank lines before the first are a paragraph
    of no lines."""
    paragraphs: list[_Paragraph] = []
    current: list[str] = []
    blanks = 0
    for line in lines:
        if not line.strip():
            blanks += 1
            continue
        if current and (blanks or line.lstrip().startswith(_STARTS_PARAGRAPH)):
            paragraphs.append(_Paragraph(tuple(current), blanks))
            current, blanks = [], 0
        elif not current and blanks:
            paragraphs.append(_Paragraph((), blanks))
            blanks = 0
        current.append(line)
    if current or blanks:
        paragraphs.append(_Paragraph(tuple(current), blanks))
    return paragraphs


def _held_at(before: list[tuple[str, ...]], written: list[tuple[str, ...]]) -> dict[int, int]:
    """The paragraph of the file each paragraph of the format's text before the edit is held at, for the paragraphs both
    hold alike: one each holds once, such as a heading carrying its node's identity, is held where the file holds it,
    wherever the file moved it, and so is each paragraph next to it, up and down, while both hold the same."""
    held: dict[int, int] = {}
    taken: set[int] = set()
    for before_at, file_at in _once_in_both(before, written):
        for a, b, step in ((before_at, file_at, 1), (before_at - 1, file_at - 1, -1)):
            while 0 <= a < len(before) and 0 <= b < len(written) and before[a] == written[b] and a not in held and b not in taken:
                held[a] = b
                taken.add(b)
                a, b = a + step, b + step
    return held


def _once_in_both(before: list[tuple[str, ...]], written: list[tuple[str, ...]]) -> list[tuple[int, int]]:
    """Where before and written each hold a paragraph that neither holds twice, as its place in each."""
    places: dict[tuple[str, ...], list[list[int]]] = {}
    for side, held in enumerate((before, written)):
        for at, paragraph in enumerate(held):
            places.setdefault(paragraph, [[], []])[side].append(at)
    return sorted((ats[0][0], ats[1][0]) for paragraph, ats in places.items() if paragraph and len(ats[0]) == 1 and len(ats[1]) == 1)


def _change_in_file(held: dict[int, int], start: int, end: int, length: int) -> tuple[int, list[int]] | None:
    """Where in the file the change to the format's paragraphs start to end goes: the paragraph of the file the added
    paragraphs go before, and the file's paragraphs it removes; none when the file does not hold one it removes, or holds
    no paragraph to place what it adds beside."""
    removed = [held.get(paragraph) for paragraph in range(start, end)]
    if None in removed:
        return None
    places = [place for place in removed if place is not None]
    if places:
        return min(places), places
    if start in held:
        return held[start], []
    if start > 0 and start - 1 in held:
        return held[start - 1] + 1, []
    return (0, []) if start == 0 and length == 0 else None


def _text_of(merged: list[_Paragraph | None], insertions: dict[int, list[_Paragraph]], lines: list[str], ending: str, ends: set[int]) -> str:
    """The file's text from its paragraphs kept and those the edit adds before each place, each followed by its own
    blank lines: the last ends as the file's last paragraph ended, and a paragraph that ended the file or the edited
    text (ends) and now has one after it is followed by a blank line."""
    ordered: list[_Paragraph] = []
    for place in range(len(merged) + 1):
        ordered.extend(insertions.get(place, []))
        if place < len(merged) and merged[place] is not None:
            ordered.append(merged[place])
    text_lines: list[str] = []
    for index, paragraph in enumerate(ordered):
        last = index == len(ordered) - 1
        blanks = _trailing_blanks(lines) if last else max(paragraph.blanks, 1 if id(paragraph) in ends else 0)
        text_lines.extend(paragraph.lines)
        text_lines.extend([""] * blanks)
    return "".join(line + ending for line in text_lines)


def _trailing_blanks(lines: list[str]) -> int:
    count = 0
    for line in reversed(lines):
        if line.strip():
            break
        count += 1
    return count


def _ending_of(text: str) -> str:
    """The line ending the file uses."""
    return "\r\n" if "\r\n" in text else "\n"
