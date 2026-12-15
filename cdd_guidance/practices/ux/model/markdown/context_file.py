"""A UX context file as a person writes it: the notes and invariants its list items are, and the text around them, such as
a paragraph, a sub heading or a block of code, which no edit of the notes or invariants changes."""

from __future__ import annotations

import re
from bisect import bisect_left
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Callable, List, Optional

from cdd_guidance.practices.ux.model.nodes import ContextLinesNotWritten

TITLE = "# UX context"
SCOPE = "Scope: "
INVARIANTS = "Invariants"
NOTES = "Notes"
SECTION = "## "
BULLET = "- "

_ITEM = re.compile(r"(\s*(?:[-*+]|\d+[.)])\s+)(\S.*)")
_RULE_ACROSS = re.compile(r"\s*([-*_])(?:\s*\1){2,}\s*$")
_HEADING = re.compile(r"(#{1,6})\s")
_CODE_FENCE = re.compile(r"`{3,}|~{3,}")
_NUMBER = re.compile(r"\d+")
# How alike a note taken out and one added must read, from 0 to 1, for the two to be one note reworded and moved.
_REWORDED = 0.6


def _indent(line: str) -> int:
    expanded = line.expandtabs(4)
    return len(expanded) - len(expanded.lstrip())


@dataclass(eq=False)
class ContextItem:
    """One note or invariant of a context file: its text, the mark before it, such as ``  - `` or ``2. ``, the lines its
    text is on, the heading it is under, the item it is nested under, and the line after its last, which the lines nested
    under it, such as another item or a block of code, come before."""

    mark: str
    text: str
    lines: List[int]
    heading: str = ""
    parent: Optional[ContextItem] = None
    end: int = 0

    @property
    def at(self) -> int:
        return self.lines[0]


@dataclass
class ContextFile:
    """A context file's lines, read: each list item is an invariant under the Invariants heading and a note under any
    other, with the indented lines it goes on to; a paragraph, a sub heading and a block of code are text, no note. A file
    of plain lines alone, with neither a list item, a heading under its title nor code, has a note on each line."""

    lines: List[str]
    scope: str = ""
    items: List[ContextItem] = field(default_factory=list)
    headings: List[tuple[int, str]] = field(default_factory=list)
    plain_lines_are_notes: bool = False

    def __post_init__(self) -> None:
        nested_in: List[ContextItem] = []
        plain: List[ContextItem] = []
        goes_on: Optional[ContextItem] = None
        fence, heading, only_plain = "", "", True
        for at, line in enumerate(self.lines):
            text = line.strip()
            if not text:
                goes_on = None
                continue
            while nested_in and not fence and _indent(line) <= _indent(self.lines[nested_in[-1].at]):
                nested_in.pop()
            for item in nested_in:
                item.end = at + 1
            code, title, listed = _CODE_FENCE.match(text), _HEADING.match(text), _ITEM.match(line)
            if fence:
                fence = "" if text.startswith(fence) and not text.strip(fence[0]) else fence
            elif code:
                fence, only_plain, goes_on = code.group(), False, None
            elif title:
                goes_on = None
                only_plain = only_plain and len(title.group(1)) == 1
                if text.startswith(SECTION):
                    heading = text[len(SECTION):].strip()
                    self.headings.append((at, heading))
            elif listed and not _RULE_ACROSS.match(line):
                goes_on = ContextItem(listed.group(1), listed.group(2).rstrip(), [at], heading, nested_in[-1] if nested_in else None, at + 1)
                self.items.append(goes_on)
                nested_in.append(goes_on)
            elif goes_on is not None and goes_on in nested_in:
                goes_on.text = f"{goes_on.text} {text}"
                goes_on.lines.append(at)
            elif text.startswith(SCOPE) and not self.scope:
                self.scope = text[len(SCOPE):]
            else:
                goes_on = None
                plain.append(ContextItem(line[:len(line) - len(line.lstrip())], text, [at], end=at + 1))
        if only_plain and not self.items:
            self.items, self.plain_lines_are_notes = plain, bool(plain)

    @property
    def invariants(self) -> List[str]:
        return [item.text for item in self.items if item.heading == INVARIANTS]

    @property
    def notes(self) -> List[str]:
        return [item.text for item in self.items if item.heading != INVARIANTS]

    def with_context(self, invariants: List[str], notes: List[str]) -> List[str]:
        """The lines, reading as invariants and notes: only the lines of the items that differ written, each in the form
        it has. Refused (*ContextLinesNotWritten*) when other text would have to change."""
        if self.plain_lines_are_notes and invariants:
            # A heading over the invariants would leave the plain lines as text, no longer notes.
            raise ContextLinesNotWritten(self.items[0].at + 1, self.items[-1].end)
        written = _ContextList(self.lines, lambda item: item.heading == INVARIANTS).written(INVARIANTS, invariants)
        written = _ContextList(written, lambda item: item.heading != INVARIANTS).written(NOTES, notes)
        if not self.plain_lines_are_notes and ContextFile(written).plain_lines_are_notes:
            written = [*written, "", f"{SECTION}{NOTES}"]
        read = ContextFile(written)
        if (read.invariants, read.notes) != (invariants, notes):
            raise ContextLinesNotWritten(1, len(self.lines))
        return written

    def with_context_under_headings(self, invariants: List[str], notes: List[str]) -> List[str]:
        """The lines of a file beside the map's own, with invariants as the items under its Invariants heading and notes as
        those under its Notes heading, written as ``with_context`` writes them; an item under any other heading is kept."""
        written = _ContextList(self.lines, lambda item: item.heading == INVARIANTS).written(INVARIANTS, invariants)
        return _ContextList(written, lambda item: item.heading == NOTES).written(NOTES, notes)

    def with_bullets(self, heading: str, items: List[str]) -> List[str]:
        """The lines with items as bullets after the last line under heading; with no such heading, under a new one after
        what the file holds."""
        if not items:
            return self.lines
        bullets = [f"{BULLET}{item}" for item in items]
        at = next((at for at, name in self.headings if name == heading), None)
        if at is None:
            held = max((index + 1 for index, line in enumerate(self.lines) if line.strip()), default=0)
            return [*self.lines[:held], "", f"{SECTION}{heading}", *bullets]
        following = next((later for later, _ in self.headings if later > at), len(self.lines))
        last = max(index for index in range(at, following) if self.lines[index].strip()) + 1
        return [*self.lines[:last], *bullets, *self.lines[last:]]


class _ContextList:
    """One list of a context file, its notes or its invariants, written one change at a time: each item reworded on its
    own lines, then each taken out, moved and added, the file read again after each. Beside the items stands the place
    each has in the list wanted."""

    def __init__(self, lines: List[str], holds: Callable[[ContextItem], bool]) -> None:
        self._first_lines = list(lines)
        self._lines = list(lines)
        self._holds = holds
        self._text_is_notes = ContextFile(lines).plain_lines_are_notes
        self._places: List[int] = []

    @property
    def _items(self) -> List[ContextItem]:
        """This list's items as the file now reads; text that was no note at first is none once every item is out."""
        read = ContextFile(self._lines)
        return [item for item in read.items if self._holds(item)] if read.plain_lines_are_notes <= self._text_is_notes else []

    def written(self, heading: str, wanted: List[str]) -> List[str]:
        """The file's lines, this list reading as wanted."""
        held = self._items
        texts = [item.text for item in held]
        if texts == wanted:
            return self._first_lines
        place_of = self._places_of(texts, wanted)
        for index in sorted(place_of, reverse=True):
            self._reword(held[index], wanted[place_of[index]])
        for index in sorted(set(range(len(held))) - set(place_of), reverse=True):
            self._take_out(self._items[index])
        self._places = [place_of[index] for index in sorted(place_of)]
        moved = self._moved()
        if not self._items:
            self._lines = ContextFile(self._lines).with_bullets(heading, wanted)
        elif moved:
            for place in sorted(set(range(len(wanted))) - set(self._places)):
                self._add(place, wanted[place])
        if not moved or [item.text for item in self._items] != wanted:
            raise ContextLinesNotWritten(*self._lines_differing(held, texts, wanted))
        return self._lines

    @staticmethod
    def _places_of(texts: List[str], wanted: List[str]) -> dict[int, int]:
        """The place in wanted of each text that stays, by its own place: one that reads the same, wherever it went, then
        one reworded, where it stood or where it reads much the same."""
        place_of: dict[int, int] = {}
        for tag, first, end, to, _ in (changes := SequenceMatcher(None, texts, wanted, False).get_opcodes()):
            if tag == "equal":
                place_of.update({first + step: to + step for step in range(end - first)})
        free = [place for place in range(len(wanted)) if place not in place_of.values()]
        for index, text in enumerate(texts):
            same = next((place for place in free if index not in place_of and wanted[place] == text), None)
            if same is not None:
                place_of[index] = same
                free.remove(same)
        pairs = []
        for index in (index for index in range(len(texts)) if index not in place_of):
            for place in free:
                alike = SequenceMatcher(None, texts[index], wanted[place], False).ratio()
                stood = any(first <= index < end and to <= place < until for _, first, end, to, until in changes)
                if stood or alike >= _REWORDED:
                    pairs.append((-alike, abs(index - place), index, place))
        for _, _, index, place in sorted(pairs):
            if index not in place_of and place not in place_of.values():
                place_of[index] = place
        return place_of

    @staticmethod
    def _lines_differing(held: List[ContextItem], texts: List[str], wanted: List[str]) -> tuple[int, int]:
        """The first and last line, from 1, of the items of held that wanted has elsewhere or not at all; of every one
        when each is where it was."""
        changes = SequenceMatcher(None, texts, wanted, False).get_opcodes()
        differing = [item for tag, first, end, _, _ in changes if tag != "equal" for item in held[first:end]] or held
        return min((item.at + 1 for item in differing), default=1), max((item.lines[-1] + 1 for item in differing), default=1)

    def _reword(self, item: ContextItem, text: str) -> None:
        """Write text on item's own lines, each word that stays on the line it was on, after the mark or indent there."""
        if item.text == text:
            return
        befores = [item.mark, *(self._lines[at][:len(self._lines[at]) - len(self._lines[at].lstrip())] for at in item.lines[1:])]
        old = [(word, on) for on, at in enumerate(item.lines) for word in self._lines[at][len(befores[on]):].rstrip().split(" ")]
        new, words_on = text.split(" "), [[] for _ in item.lines]
        for _, first, end, to, until in SequenceMatcher(None, [word for word, _ in old], new, False).get_opcodes():
            for step, word in enumerate(new[to:until]):
                beside = first + min(step, end - first - 1) if end > first else max(first - 1, 0)
                words_on[old[beside][1]].append(word)
        if not words_on[0]:
            emptied = next(on for on, words in enumerate(words_on) if words)
            words_on[0], words_on[emptied] = words_on[emptied], []
        for on in reversed(range(len(item.lines))):
            at, line = item.lines[on], self._lines[item.lines[on]]
            self._lines[at:at + 1] = [befores[on] + " ".join(words_on[on]) + line[len(line.rstrip()):]] if words_on[on] else []

    def _take_out(self, item: ContextItem) -> None:
        """Take item's own lines out, whatever is nested under it kept, with the blank lines between it and the item
        beside it when nothing is."""
        blank = self._blank_beside(item) if item.end == item.lines[-1] + 1 else None
        gone = {*item.lines, *(blank or ())}
        self._lines = [line for at, line in enumerate(self._lines) if at not in gone]

    def _blank_beside(self, item: ContextItem) -> Optional[range]:
        """The blank lines between item and the item after it at its level, else the one before; none when neither is
        next to it, as past a paragraph."""
        beside = [each for each in self._items if self._beside(each, item) and each.at != item.at]
        for first, last in [(item.end, each.at) for each in beside if each.at >= item.end] + [(each.end, item.at) for each in beside if each.end <= item.at]:
            if not any(line.strip() for line in self._lines[first:last]):
                return range(first, last)
        return None

    @staticmethod
    def _beside(one: ContextItem, other: ContextItem) -> bool:
        """Whether the two are nested under one item, or under none."""
        return (one.parent and one.parent.at) == (other.parent and other.parent.at)

    def _moved(self) -> bool:
        """Move each item out of its place, with every line nested under it, next to the item beside it in the list wanted;
        whether the items then stand in that order, each still nested under the item it was."""
        nested = self._nesting()
        for _ in self._places:
            items = self._items
            move = next((move for item in items if (move := self._move_among([each for each in items if self._beside(each, item)], items))), None)
            if move is None:
                break
            self._move(items, *move)
        return self._places == sorted(self._places) and self._nesting() == nested

    def _nesting(self) -> List[tuple[int, str]]:
        return sorted((place, item.parent.text if item.parent else "") for place, item in zip(self._places, self._items))

    def _move_among(self, beside: List[ContextItem], items: List[ContextItem]) -> Optional[tuple[ContextItem, ContextItem, bool]]:
        """The first item of beside out of its place, the item to move it next to, and whether after it; the fewest items
        move, so the longest run already in order stays."""
        place_of = dict(zip(items, self._places))
        staying = self._longest_in_order([place_of[item] for item in beside])
        ordered = sorted(beside, key=place_of.get)
        at = next((at for at, item in enumerate(ordered) if place_of[item] not in staying), None)
        if at is None:
            return None
        return (ordered[at], ordered[at - 1], True) if at else (ordered[0], next(item for item in ordered if place_of[item] in staying), False)

    @staticmethod
    def _longest_in_order(places: List[int]) -> set[int]:
        """The places of the longest run of places, not all next to one another, already in order."""
        ends: List[int] = []
        runs: List[List[int]] = []
        for place in places:
            at = bisect_left(ends, place)
            runs[at:at + 1] = [[*(runs[at - 1] if at else []), place]]
            ends[at:at + 1] = [place]
        return set(runs[-1]) if runs else set()

    def _move(self, items: List[ContextItem], item: ContextItem, beside: ContextItem, after: bool) -> None:
        own, between = self._lines[item.at:item.end], self._blank_beside(item)
        blank = len(between or ())
        to = beside.end if after else beside.at
        placed = [""] * blank + own if after else own + [""] * blank
        gone = {*range(item.at, item.end), *(between or ())}
        self._lines = [line for at in range(len(self._lines) + 1) for line in (
            *(placed if at == to else ()), *(self._lines[at:at + 1] if at not in gone else ()))]
        moving = [place for each, place in zip(items, self._places) if item.at <= each.at < item.end]
        kept = [(each.at, place) for each, place in zip(items, self._places) if place not in moving]
        self._places = [*(place for at, place in kept if at < to), *moving, *(place for at, place in kept if at >= to)]

    def _add(self, place: int, text: str) -> None:
        """Add an item at place, in the form of the item it goes beside: after the one before it, past all nested there
        unless the next one is nested there too, else before the one after it."""
        items = dict(zip(self._places, self._items))
        previous, following = items.get(place - 1), items.get(min((each for each in items if each > place), default=-1))
        if previous is None or following is not None and following.at < previous.end:
            beside, after = following, False
        else:
            beside, after = previous, True
            while beside.parent is not None and not (following is not None and following.at < beside.parent.end):
                beside = beside.parent
        blank = [""] * len(self._blank_beside(beside) or ())
        mark = _NUMBER.sub(lambda number: str(int(number.group()) + 1), beside.mark) if after else beside.mark
        to = beside.end if after else beside.at
        self._lines[to:to] = [*blank, mark + text] if after else [mark + text, *blank]
        self._places = sorted([*self._places, place])
