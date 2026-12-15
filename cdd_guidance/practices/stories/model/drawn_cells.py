"""DrawnCell and DrawnCells. The cards, bars and lanes a render of a story map or thin slice draws, each with the bar it
is under and what to say should a place a person gave it not be kept: a card that stood under another sub-epic's bar is
moved in the story map itself. What was not kept is worked out where the drawing is written, from where CDD last drew
each cell (``harness.graph.drawn_places``)."""

from __future__ import annotations

from typing import Dict, List, NamedTuple, Tuple

from harness.guidance.cells_placed import PlacedCell
from harness.whiteboard import Box


class DrawnCell(NamedTuple):
    """One card, bar or lane of a drawing: its id, its words, its box, the bar whose column it is in, itself for a bar,
    the line it stands on, a lane's or a bar's own, and whether it is a story's card."""

    cell_id: str
    words: str
    box: Box
    column: str
    line: str
    is_story: bool = False


def _spans(box: Box, across: float) -> bool:
    return box.x <= across <= box.x + box.w


def _is_round_bar(over: Box, bar: Box) -> bool:
    """Whether the bar at over reaches from one end of the one at bar to its other end."""
    return _spans(over, bar.x) and _spans(over, bar.x + bar.w)


class DrawnCells:
    """The cells a render drew over a drawing that held each in its box of held."""

    def __init__(self, drawn: List[DrawnCell], held: Dict[str, Box]) -> None:
        self._drawn = drawn
        self._held = held
        self._bars = {cell.cell_id: cell for cell in drawn if cell.column == cell.cell_id}

    @property
    def placed(self) -> Tuple[PlacedCell, ...]:
        """Each cell, as a render says it (*CellsPlaced*)."""
        return tuple(PlacedCell(cell.cell_id, cell.words, cell.column, cell.line, self._why_another_bar_has(cell)) for cell in self._drawn)

    def stand_as(self, laid_out: List[DrawnCell]) -> bool:
        """Whether each cell of laid_out, the drawing that was held laid out with no person's places, stood there."""
        return all(self._held.get(cell.cell_id) == cell.box for cell in laid_out)

    def _why_another_bar_has(self, cell: DrawnCell) -> str:
        """What to do about a story's card that stood under a bar that is neither its own nor over that one; nothing for
        a card that stood under its own alone."""
        if not cell.is_story or cell.cell_id not in self._held:
            return ""
        over, own = self._bars_over(cell), self._bars.get(cell.column)
        others = [bar for bar in over if own is None or not _is_round_bar(bar.box, own.box)]
        if not others:
            return ""
        other = min(others, key=lambda bar: self._held[bar.cell_id].w)
        if own in over:
            return f"The bar '{other.words}' reached over it, beside its own."
        return f"It stood under '{other.words}': a story is moved to another sub-epic in the story map itself, and the next render draws it there."

    def _bars_over(self, cell: DrawnCell) -> List[DrawnCell]:
        """Each bar the middle of cell stood under in the drawing as it was held."""
        middle = self._held[cell.cell_id].x + self._held[cell.cell_id].w / 2
        return [bar for bar in self._bars.values() if bar.cell_id in self._held and _spans(self._held[bar.cell_id], middle)]
