"""PlacesPutBack. Which cards and bars of a story map or thin slice drawing a person moved or sized, and a render drawn
over it did not keep. A render also moves cards nobody touched: what is right of a new bar moves with it, and a column
that grows moves every column after it. So a card counts only when it moved apart from what it stands with, both from
where a layout has it to where the person had it, and from there to where the render drew it."""

from __future__ import annotations

from collections import Counter
from typing import Callable, Dict, List, NamedTuple, Set

from harness.whiteboard import Box

# How far apart two places may be read, in a drawing's numbers, and still be one place.
_SAME = 0.5
_SIDES = ("x", "y")


class DrawnCell(NamedTuple):
    """One card, bar or lane of a drawing: its id, its words, its box, the bar whose column it is in, itself for a bar,
    the line it stands on, a lane's or a bar's own, and whether it is a story's card."""

    cell_id: str
    words: str
    box: Box
    column: str
    line: str
    is_story: bool = False


class _Moves:
    """How far each cell moved between two drawings of one map, was and now, its neighbours being those of cells, read
    from the one of the two a render laid out."""

    def __init__(self, cells: List[DrawnCell], was: Dict[str, Box], now: Dict[str, Box]) -> None:
        self._cells = cells
        self._both = [cell for cell in cells if cell.cell_id in was and cell.cell_id in now]
        self._was, self._now = was, now

    def apart(self) -> Set[str]:
        """The ids of the cells that moved, across or down, apart from the ones they stand with, and of each bar or lane
        that moved, with all it holds, apart from the ones beside it."""
        return self._apart_on("x", lambda cell: cell.column) | self._apart_on("y", lambda cell: cell.line)

    def sized(self) -> Set[str]:
        return {cell.cell_id for cell in self._both if any(abs(one - other) > _SAME for one, other in self._sizes(cell.cell_id))}

    def made_smaller(self) -> Set[str]:
        return {cell.cell_id for cell in self._both if any(now < was - _SAME for was, now in self._sizes(cell.cell_id))}

    def _sizes(self, name: str) -> "List[tuple[float, float]]":
        was, now = self._was[name], self._now[name]
        return [(was.w, now.w), (was.h, now.h)]

    def _by(self, name: str, side: str) -> float:
        return round(getattr(self._now[name], side) - getattr(self._was[name], side))

    def _grown(self, name: str, side: str) -> float:
        was, now = self._sizes(name)[_SIDES.index(side)]
        return round(now - was)

    def _apart_on(self, side: str, group_of: Callable[[DrawnCell], str]) -> Set[str]:
        groups: Dict[str, List[DrawnCell]] = {}
        for cell in self._cells:
            groups.setdefault(group_of(cell), []).append(cell)
        everywhere = Counter(self._by(cell.cell_id, side) for cell in self._both)
        both = {cell.cell_id for cell in self._both}
        moves = {name: Counter(self._by(cell.cell_id, side) for cell in group if cell.cell_id in both) for name, group in groups.items()}
        together = {name: max(counted, key=lambda by: (counted[by], everywhere[by])) for name, counted in moves.items() if counted}
        apart = {cell.cell_id for cell in self._both if self._by(cell.cell_id, side) != together[group_of(cell)]}
        in_order = sorted(groups, key=lambda name: min((getattr(cell.box, side), -getattr(cell.box, "w" if side == "x" else "h")) for cell in groups[name]))
        for at, name in enumerate(in_order):
            if name in both and name in together and not self._moves_with(name, together, in_order[at - 1] if at else "", side):
                apart.add(name)
        return apart

    def _moves_with(self, name: str, together: Dict[str, float], before: str, side: str) -> bool:
        """Whether the group called name moved as far as the one before it did, or grew, or made room for that one, which
        was not there."""
        by = together[name]
        if by == 0 or (before and before not in together):
            return True
        grown = self._grown(before, side) if before in self._was and before in self._now else 0
        return before in together and by in (together[before], together[before] + grown)


def _spans(box: Box, across: float) -> bool:
    return box.x <= across <= box.x + box.w


class PlacesPutBack:
    """The cards and bars whose place or size in held, a drawing's boxes by id as a person left it, the render's drawn
    does not keep; laid_out gives the cells of that drawing as a layout alone draws them."""

    def __init__(self, held: Dict[str, Box], drawn: List[DrawnCell], laid_out: Callable[[], List[DrawnCell]]) -> None:
        self._held = held
        self._drawn = drawn
        self._laid_out = laid_out

    def named(self) -> List[str]:
        """Each of them in words, for the render's result."""
        render = _Moves(self._drawn, self._held, {cell.cell_id: cell.box for cell in self._drawn})
        moved, smaller = render.apart(), render.made_smaller()
        if not moved | smaller:
            return []
        laid = self._laid_out()
        boxes = {cell.cell_id: cell.box for cell in laid}
        by_hand = _Moves(laid, boxes, self._held)
        # One the drawing's layout has no place for stood where no reader takes it for its node's.
        moved = moved & (by_hand.apart() | (self._held.keys() - boxes.keys()))
        smaller = smaller & by_hand.sized()
        return [self._said(cell, cell.cell_id in smaller) for cell in self._drawn if cell.cell_id in moved | smaller]

    def _said(self, cell: DrawnCell, is_smaller: bool) -> str:
        held, now = self._held[cell.cell_id], cell.box
        sizes = (f", {held.w:g} wide and {held.h:g} high", f", {now.w:g} wide and {now.h:g} high") if is_smaller else ("", "")
        said = f"'{cell.words}' ({cell.cell_id}) stood at ({held.x:g}, {held.y:g}){sizes[0]}, and is drawn at ({now.x:g}, {now.y:g}){sizes[1]}"
        return " ".join([f"{said}.", *([self._why_another_bar_has(cell)] if cell.is_story else [])]).strip()

    def _why_another_bar_has(self, cell: DrawnCell) -> str:
        """What to do about a story's card that stood under a bar that is neither its own nor over that one; nothing for
        a card that stood under its own alone."""
        middle = self._held[cell.cell_id].x + self._held[cell.cell_id].w / 2
        bars = {bar.cell_id: bar for bar in self._drawn if bar.column == bar.cell_id and bar.cell_id in self._held}
        over = [bar for name, bar in bars.items() if _spans(self._held[name], middle)]
        own = bars.get(cell.column)
        others = [bar for bar in over if own is None or not (_spans(bar.box, own.box.x) and _spans(bar.box, own.box.x + own.box.w))]
        if not others:
            return ""
        other = min(others, key=lambda bar: self._held[bar.cell_id].w)
        if own in over:
            return f"The bar '{other.words}' reached over it, beside its own."
        return f"It stood under '{other.words}': a story is moved to another sub-epic in the story map itself, and the next render draws it there."
