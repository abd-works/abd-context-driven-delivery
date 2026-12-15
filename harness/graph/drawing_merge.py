"""DrawingMerge, Merged. What a person changed on a drawing by hand, kept through the next draw of it.

Three drawings tell a person's change from a tool's: the drawing as a tool last drew it, the file as it is now, and the new
draw. An element that says in the file what the tool last drew there takes what the new draw says; one the person changed
keeps what they gave it, each of its words, its colours, its link and its ends by itself, so a renamed story shows its new
name in the colour a person gave its box; one they took off stays off. The words of a box are joined line by line, as a class's
box says each member on a line of its own. Where both changed the same thing the person's stays and is told. Where an element stands, and an element only the file holds, are the person's in every draw (*KeptDocument*)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import NamedTuple

from harness.graph.drawing_content import ENDS, WORDS, DrawingContent, ElementKey, Fields, changed_fields, lines_not_in, plain, words_joined
from harness.markdown.format import Format

# How many letters of an element's words a person is told.
_TOLD_LETTERS = 200


class Merged(NamedTuple):
    """A drawing with what a person changed on it put onto a new draw of it (text), and each thing the person and the model
    both changed, in words (told)."""

    text: str
    told: tuple[str, ...] = ()


class DrawingMerge:
    """*DrawingMerge* holds what a person changed between last_drawn, a drawing in format as a tool last drew it, and
    on_disk, the file as it is now. A drawing that cannot be read is refused (*DrawingUnreadable*), since an element not
    read would count as one the person took off."""

    def __init__(self, format: Format, last_drawn: str, on_disk: str) -> None:
        self._format = format
        self._last = DrawingContent.of(format, last_drawn)
        self._on_disk = on_disk
        self._held = DrawingContent.of(format, on_disk)
        self._was, self._now = self._last.elements, self._held.elements
        self._changed: dict[ElementKey, Fields] = {}
        for key, fields in self._was.items():
            by_hand = self._now.get(key, fields)
            if by_hand != fields:
                self._changed[key] = {field: by_hand.get(field) for field in changed_fields(fields, by_hand)}
        self._taken_off = [key for key in self._was if key not in self._now]

    @property
    def is_by_hand(self) -> bool:
        """Whether the person changed more than where elements stand and what they drew themselves."""
        return bool(self._changed or self._taken_off)

    @property
    def as_last_drawn(self) -> str:
        """The file with each element as the tool last drew it, at the place the person gave it, and with every element of
        their own: what the next draw is made over, so it changes only what the model changed since."""
        if not self.is_by_hand:
            return self._on_disk
        drawing = DrawingContent.of(self._format, self._on_disk)
        for key, fields in self._changed.items():
            drawing.change(key, {field: self._was[key].get(field) for field in fields})
        for key in self._taken_off:
            drawing.put_back(key, self._last)
        return drawing.text

    def onto(self, drawn: str, ids: Mapping[str, str]) -> Merged:
        """drawn, a draw made over ``as_last_drawn``, with what the person changed put onto it; ids gives each element an
        edit renamed its new id."""
        if not self.is_by_hand:
            return Merged(drawn)
        drawing, told = DrawingContent.of(self._format, drawn), []
        there = _Drawn(drawing, ids)
        for key, by_hand in self._changed.items():
            told.extend(self._kept_on(there, key, by_hand))
        told.extend(self._left_off(there))
        return Merged(drawing.text, tuple(told))

    def _kept_on(self, there: _Drawn, key: ElementKey, by_hand: Fields) -> list[str]:
        """Give the element at key what the person gave it (by_hand), telling each thing the model changed too."""
        now, was = there.key(key), self._was[key]
        if now is None:
            return [f"'{plain(by_hand[WORDS])[:_TOLD_LETTERS]}' ({key[1]}), the words a person gave a box, went with the box, which is drawn no more."] if by_hand.get(WORDS) else []
        shown, kept, told = there.fields(now), {}, []
        for field, value in by_hand.items():
            was_drawn, wanted = was.get(field), value
            if field in ENDS:
                was_drawn, wanted = there.named_now(was_drawn), there.named_now(value)
                if wanted is not None and not there.holds((now[0], wanted)):
                    continue
            if shown.get(field) == wanted:
                continue
            kept[field] = wanted
            if shown.get(field) == was_drawn:
                continue
            joined = words_joined(was_drawn, shown.get(field), wanted) if field == WORDS else None
            if joined is not None:
                kept[field] = joined
            else:
                told.append(self._told(now, shown, field, wanted, was_drawn))
        there.drawing.change(now, kept)
        if any(field in ENDS for field in kept):
            there.drawing.joined_as_in(now, self._held, key)
        return told

    def _left_off(self, there: _Drawn) -> list[str]:
        """Take off what the person took off, and what cannot be drawn without it, telling each whose words changed."""
        off, told = {now for key in self._taken_off if (now := there.key(key)) is not None}, []
        for key in self._taken_off:
            now = there.key(key)
            if now is None:
                continue
            says, said = there.fields(now).get(WORDS), self._was[key].get(WORDS)
            if says != said:
                told.append(f"'{plain(says)[:_TOLD_LETTERS]}' ({now[1]}), '{plain(said)[:_TOLD_LETTERS]}' before, was taken off the drawing by hand and stays off.")
        while more := {key for key in there.drawing.elements if key not in off and any(each in off for each in there.drawing.hangs_on(key))}:
            off |= more
        for key in [each for each in off if each[1]]:
            there.drawing.take_off(key)
        for key in [each for each in off if not each[1]]:
            there.drawing.take_off(key)
        return told

    def _told(self, key: ElementKey, shown: Fields, field: str, by_hand: object, was: object) -> str:
        if field == WORDS:
            theirs, models = (lines_not_in(was, words)[:_TOLD_LETTERS] for words in (by_hand, shown.get(WORDS)))
            return f"'{theirs}' ({key[1]}) stays as a person wrote it there; the model now says '{models}'."
        return f"'{plain(shown.get(WORDS))[:_TOLD_LETTERS]}' ({key[1] or key[0]}) keeps the {field} a person gave it, {by_hand or 'none'}; it is drawn with {shown.get(field) or 'none'} now."


class _Drawn:
    """A new draw, with each element of the drawing before it found under the id it has now."""

    def __init__(self, drawing: DrawingContent, ids: Mapping[str, str]) -> None:
        self.drawing = drawing
        self._ids = ids
        self._elements = drawing.elements
        self._pages: dict[str, str] = {}
        for page, name in self._elements:
            self._pages.setdefault(name, page)

    def key(self, key: ElementKey) -> ElementKey | None:
        """Where the element at key is now: under its new id, on its page or, for a page drawn under another id, on
        whichever page draws it; none when it is drawn no more."""
        page, name = key[0], self.named_now(key[1]) or ""
        if (page, name) in self._elements:
            return (page, name)
        return (self._pages[name], name) if name and name in self._pages else None

    def named_now(self, name: str | None) -> str | None:
        return name if name is None else self._ids.get(name, name)

    def fields(self, key: ElementKey) -> Fields:
        return self._elements[key]

    def holds(self, key: ElementKey) -> bool:
        return key in self._elements
