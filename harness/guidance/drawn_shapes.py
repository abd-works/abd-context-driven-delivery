"""DrawnShapes. The record a Miro board keeps of the shapes its render drew: the id of each, in one element of the board
that draws nothing. A render draws a Miro board whole every time, so the save onto a board already there tells a shape an
earlier render drew, which it may drop, from a person's, which it keeps, by this record alone, never by the form of the
shape's id: a person may name a shape as a render names a bar (review of card 4700fe424d01). A board drawn before the
record existed records nothing, so every shape on it counts as a person's."""

from __future__ import annotations

import html
import xml.etree.ElementTree as ET
from collections.abc import Iterable

# The id of the element a board keeps its record in, and the attribute that lists the ids its render drew.
RECORD_ID = "cdd-drawn"
_SHAPES = "data-shapes"


class DrawnShapes:
    """The ids of the shapes a render drew on a Miro board."""

    def __init__(self, ids: Iterable[str]) -> None:
        self._ids = tuple(ids)

    @classmethod
    def from_board(cls, board: ET.Element) -> DrawnShapes:
        """The record board, a Miro board's page, keeps; none drawn when it keeps none."""
        record = next((shape for shape in board if shape.get("id") == RECORD_ID), None)
        return cls((record.get(_SHAPES) or "").split() if record is not None else ())

    def holds(self, shape_id: str) -> bool:
        """Whether a render drew the shape called shape_id."""
        return shape_id in self._ids

    @property
    def line(self) -> str:
        """The record as a line of the board: an element that draws nothing."""
        return f'<metadata id="{RECORD_ID}" {_SHAPES}="{html.escape(" ".join(self._ids), quote=True)}" />'
