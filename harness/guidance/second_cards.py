"""SecondCards. A card a render takes off a drawing or a board that says the words of a card the render draws: a second
card of that story, such as one an earlier draw or a person left beside the story's own. The read of the drawing took the
story from the story's own card, or, when neither card carries the story's id, as after its card was renamed or moved,
from the first, and left the other off (*DiagramStoryMap* ``_one_card_kept``). The render's answer says which card it was
a second card of, so an edit made on it is not lost unseen (card e1ef3740206b)."""

from __future__ import annotations

from collections.abc import Collection, Mapping

TAKEN_OFF = "taken off by the render"


class SecondCards:
    """The cards a drawing held and a render draws, by id with their words, told apart from the cards it takes off."""

    def __init__(self, held: Mapping[str, str], drawn: Mapping[str, str], taken_off: Collection[str]) -> None:
        self._held = held
        self._drawn = drawn
        self._taken_off = taken_off

    def why_taken_off(self, name: str) -> str:
        """Why the card called name, which the render takes off, is left off: a second card of the story the render draws
        with its words, naming the card it is drawn as and, when another, the card the story was read from; else only
        that the render takes it off."""
        words = self._held.get(name, "")
        drawn_as = next((other for other, said in self._drawn.items() if words and said == words), "")
        if not drawn_as:
            return TAKEN_OFF
        read_from = next((other for other, said in self._held.items() if said == words and other != name and other not in self._taken_off and other not in self._drawn), "")
        source = f"read from {read_from} and drawn as {drawn_as}" if read_from else f"drawn as {drawn_as}"
        return f"a second card of the story {source}, {TAKEN_OFF}"
