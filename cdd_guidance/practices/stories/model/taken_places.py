"""TakenPlaces. Where the cards of a drawing stand, kept so that a place is checked against the few cards near it."""

from __future__ import annotations

import itertools
import math
from typing import Dict, Iterable, List, Tuple

from harness.whiteboard import Box


class TakenPlaces:
    """The places cards stand in on a story map or thin slice drawing, each kept in every square of a grid, pitch on a side, that it
    reaches, so a place is checked against the cards in its own squares rather than against every card drawn: on this
    repository's thin slice that check, asked for every free place tried, was asked about four million times a render
    (card 2f5349326f11)."""

    # A card reaching more squares than this, along either side, is checked against every place instead.
    _MOST_SQUARES = 64

    def __init__(self, pitch: float, cards: List[Box]) -> None:
        self._pitch = pitch
        self._squares: Dict[Tuple[int, int], List[Box]] = {}
        self._wide: List[Box] = []
        self.extend(cards)

    def append(self, card: Box) -> None:
        """Note card as standing where its box is."""
        columns, rows = self._reach(card.x, card.w), self._reach(card.y, card.h)
        if len(columns) > self._MOST_SQUARES or len(rows) > self._MOST_SQUARES:
            self._wide.append(card)
            return
        for column in columns:
            for row in rows:
                self._squares.setdefault((column, row), []).append(card)

    def extend(self, cards: Iterable[Box]) -> None:
        for card in cards:
            self.append(card)

    def overlaps(self, place: Box) -> bool:
        """Whether a card stands anywhere inside place, edges touching not counted."""
        near = [card for column in self._reach(place.x, place.w) for row in self._reach(place.y, place.h) for card in self._squares.get((column, row), ())]
        return any(self._overlap(place, card) for card in itertools.chain(near, self._wide))

    def _overlap(self, place: Box, card: Box) -> bool:
        return place.x < card.x + card.w and card.x < place.x + place.w and place.y < card.y + card.h and card.y < place.y + place.h

    def _reach(self, start: float, length: float) -> range:
        """The squares along one side from start to start and length, whichever way length runs."""
        low, high = min(start, start + length), max(start, start + length)
        return range(math.floor(low / self._pitch), math.floor(high / self._pitch) + 1)
