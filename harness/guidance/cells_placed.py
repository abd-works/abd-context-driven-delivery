"""CellsPlaced and PlacedCell. What a render's adapter says of the cards, bars and lanes it placed on a drawing: the words
of each, and what it stands with, so whoever writes the drawing can tell a card the render drew elsewhere than a person
put it (``harness.graph.drawn_places``) from one that only moved with the bar it is under.

A render gathers them while it runs (``gathering``), and whatever places its cells notes them (``note``); outside a
render nothing is gathered.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, NamedTuple

_GATHERED: ContextVar[list[CellsPlaced] | None] = ContextVar("cells_placed", default=None)


class PlacedCell(NamedTuple):
    """One card, bar or lane a render placed: its cell's id, its words, the id of the bar whose column it is in, itself
    for a bar, the line it stands on, a lane's or a bar's own, and what to say should a person find it put back."""

    cell_id: str
    words: str
    column: str
    line: str
    why: str = ""


class CellsPlaced(NamedTuple):
    """The cells a render placed, and whether the drawing it was drawn over stood as a layout alone draws it, so that no
    place on it is a person's; an adapter that did not look says it did not."""

    cells: tuple[PlacedCell, ...] = ()
    as_laid_out: bool = False

    @property
    def data(self) -> dict[str, Any]:
        """These as a render's worker process writes them."""
        return {"cells": [list(cell) for cell in self.cells], "as_laid_out": self.as_laid_out}

    @classmethod
    def from_data(cls, data: dict[str, Any]) -> CellsPlaced:
        return cls(tuple(PlacedCell(*cell) for cell in data["cells"]), bool(data["as_laid_out"]))


class PlacesGathered:
    """What the render running now says of the cells it placed."""

    @staticmethod
    @contextmanager
    def gathering() -> Iterator[list[CellsPlaced]]:
        """Gather what is noted while the block runs; the list holds it once the render has noted it."""
        found: list[CellsPlaced] = []
        token = _GATHERED.set(found)
        try:
            yield found
        finally:
            _GATHERED.reset(token)

    @staticmethod
    def is_gathering() -> bool:
        """Whether a render runs that says where it placed its cells; an adapter works that out for one alone."""
        return _GATHERED.get() is not None

    @staticmethod
    def note(placed: CellsPlaced) -> None:
        """Note the cells the render placed; nothing outside a render."""
        found = _GATHERED.get()
        if found is not None:
            found.append(placed)
