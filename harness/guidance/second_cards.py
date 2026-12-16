"""SecondCards. A card a render takes off a drawing or a board that says the words of a card the render draws: a second
card of that story, such as one an earlier draw or a person left beside the story's own. The read of the drawing took the
story from the story's own card, or, when neither card carries the story's id, as after its card was renamed or moved,
from the first, and left the other off (*DiagramStoryMap* ``_one_card_kept``). The render's answer says which card it was
a second card of, so an edit made on it is not lost unseen (card e1ef3740206b).

A second card a person drew is never taken off: it is their work, and a render deletes only what a render drew. It stays
on the drawing, set apart below the map when it covers a card the render drew, so the person sees both, and the answer
says where it stands (card 4700fe424d01). It still sits under its story's bar, so the next read takes the story from the
story's own card again, never from it."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from typing import Optional

TAKEN_OFF = "taken off by the render"

# Where a card stands and how large it is: its left, its top, its width and its height.
Box = tuple[float, float, float, float]

# The room left between the lowest card a render drew and a card set apart below the map.
_GAP = 40.0


class SecondCards:
    """The cards a drawing held and a render draws, by id with their words, told apart from the cards it takes off; with
    where each stands, when the format says, so a card is a second card of the card drawn nearest it."""

    def __init__(self, held: Mapping[str, str], drawn: Mapping[str, str], taken_off: Collection[str], held_at: Optional[Mapping[str, Box]] = None, drawn_at: Optional[Mapping[str, Box]] = None) -> None:
        self._held = held
        self._drawn = drawn
        self._taken_off = taken_off
        self._held_at = held_at or {}
        self._drawn_at = drawn_at or {}

    def drawn_as(self, name: str) -> str:
        """The card the render draws that the card called name, held, is a second card of: of those saying its words, the
        one drawn nearest where it stands, as a story drawn twice on the map, under two bars, has two cards saying them;
        empty when the render draws none saying them."""
        words = self._held.get(name, "")
        same = [other for other, said in self._drawn.items() if words and said == words]
        return min(same, key=lambda other: _distance(self._held_at.get(name), self._drawn_at.get(other)), default="")

    def why_taken_off(self, name: str) -> str:
        """Why the card called name, which the render takes off, is left off: a second card of the story the render draws
        with its words, naming the card it is drawn as and, when another, the card the story was read from; else only
        that the render takes it off."""
        drawn_as = self.drawn_as(name)
        if not drawn_as:
            return TAKEN_OFF
        words = self._held[name]
        read_from = [other for other, said in self._held.items() if said == words and other != name and other not in self._taken_off and other not in self._drawn]
        nearest = min(read_from, key=lambda other: _distance(self._held_at.get(name), self._held_at.get(other)), default="")
        source = f"read from {nearest} and drawn as {drawn_as}" if nearest else f"drawn as {drawn_as}"
        return f"a second card of the story {source}, {TAKEN_OFF}"

    def kept_apart(self, name: str, at: Box, drawn: Iterable[Box]) -> Optional[CardKept]:
        """Where the card called name, a person's that stands at at and stays on the drawing, stands once the render's
        cards, drawn at drawn, are there, and what the answer adds for it: when it says the words of a story the render
        draws, set apart below the lowest of them, at its own left so it stays under its story's bar, if it covers any,
        else kept where it stands; none for a card that says no story's words, which stays where the person put it."""
        drawn_as = self.drawn_as(name)
        if not drawn_as:
            return None
        boxes = list(drawn)
        if not any(_overlap(at, box) for box in boxes):
            return CardKept(at, False, f"a person's card with the words of the story drawn as {drawn_as}, kept where it stands at x={at[0]:g}, y={at[1]:g}")
        below = (at[0], max(box[1] + box[3] for box in boxes) + _GAP, at[2], at[3])
        return CardKept(below, True, f"a person's card with the words of the story drawn as {drawn_as}, set apart below the map at x={below[0]:g}, y={below[1]:g}")


@dataclass(frozen=True)
class CardKept:
    """A person's second card of a story kept on a drawing: where it stands, whether it moved there to cover no card the
    render drew, and what the answer says of it."""

    at: Box
    moved: bool
    said: str


def _overlap(one: Box, other: Box) -> bool:
    return one[0] < other[0] + other[2] and other[0] < one[0] + one[2] and one[1] < other[1] + other[3] and other[1] < one[1] + one[3]


def _distance(one: Optional[Box], other: Optional[Box]) -> tuple[float, float]:
    """How far apart the centres of two cards stand, across and then down; nothing apart when either is not known."""
    if one is None or other is None:
        return (0.0, 0.0)
    return (abs(one[0] + one[2] / 2 - other[0] - other[2] / 2), abs(one[1] + one[3] / 2 - other[1] - other[3] / 2))
