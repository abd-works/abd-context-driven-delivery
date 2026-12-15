"""DrawnPlaces, LastDrawn, PlacesPutBack. Where CDD last drew each cell of a drawing, and which of them a person placed,
so a render that does not keep a place a person gave a card says so.

The graph keeps no text of a drawing (CDR 0006). What it keeps here is each cell's box as it was last written, beside
the render stamps, and the sides of it a person gave: a cell a person moved stands, on the drawing read for the next
render, elsewhere than where CDD last drew it. Nothing is worked out from where the cells beside it stand, which took a
whole sub-epic dragged together for a layout's own move (card 9b99bbcde8f2). A drawing with no such record, as in a new
clone or session, whose render moves cards apart from their bars, says once that a person's places may be among them."""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from harness.drawio import DrawioFile
from harness.drawio.drawio import UnreadableDrawio
from harness.graph.file_lines import long_path
from harness.guidance.cells_placed import CellsPlaced, PlacedCell
from harness.markdown.format import Format
from harness.process.file_swap import FileSwap
from harness.whiteboard import Box, Whiteboard

DRAWN_PLACES_FOLDER = "drawn-places"
MAY_HAVE_BEEN_PUT_BACK = (
    "This session has no record of where CDD last drew the cards and bars of this drawing, and some of them are now drawn "
    "elsewhere, so places a person gave them may have been put back. Compare the drawing with the one in git. From now on "
    "each place put back is named."
)
"""What a render says, once, of a drawing it moved cards on with no record of where CDD last drew them."""

_SIDES = ("x", "y", "w", "h")
# How far apart two places may be read, in a drawing's numbers, and still be one place.
_SAME = 0.5
# How many letters of the hash of a drawing's path part its record from one of a drawing of the same name.
_HASH_LETTERS = 12


class LastDrawnUnreadable(ValueError):
    """The record of where a drawing's cells were last drawn is not one: the message names the file."""


def boxes_on(text: str, format: Format) -> dict[str, Box]:
    """The box each cell or element of text, a drawing in format, stands in on its page, by its id; none for text that
    is no drawing."""
    if not text.strip():
        return {}
    return _boxes_on_page(text) if format.name == "drawio" else _boxes_on_board(text)


def _boxes_on_board(text: str) -> dict[str, Box]:
    found = {str(element.id): element.record for element in Whiteboard.from_text(text).whole_elements}
    return {name: Box(*(record[side] for side in _SIDES)) for name, record in found.items() if all(isinstance(record.get(side), (int, float)) for side in _SIDES)}


def _boxes_on_page(text: str) -> dict[str, Box]:
    try:
        page = DrawioFile.from_text(text).whole
    except UnreadableDrawio:
        return {}
    boxes = page.boxes()
    holders = {cell.id: cell.parent for cell in page.cells if cell.id in boxes and cell.parent in boxes}
    return {name: _on_the_page(name, boxes, holders) for name in boxes}


def _on_the_page(name: str, boxes: dict[str, Box], holders: dict[str, str]) -> Box:
    box, holder = boxes[name], holders.get(name, "")
    while holder:
        box, holder = box.shifted(boxes[holder].x, boxes[holder].y), holders.get(holder, "")
    return box


@dataclass(frozen=True)
class LastDrawn:
    """Where each cell of a drawing stood as CDD last wrote it, by its id, and the sides of its box a person gave it
    (given), such as "xy" for a card dragged and "w" for a bar made wider. Not whole while cells of it may hold places a
    person gave before any were kept."""

    boxes: Mapping[str, Box] = field(default_factory=dict)
    given: Mapping[str, str] = field(default_factory=dict)
    is_whole: bool = False

    def rekeyed(self, ids: Mapping[str, str]) -> LastDrawn:
        """This with each cell of ids under its new id."""
        return replace(self, boxes={ids.get(name, name): box for name, box in self.boxes.items()}, given={ids.get(name, name): sides for name, sides in self.given.items()})

    def given_on(self, held: Mapping[str, Box]) -> dict[str, str]:
        """The sides a person gave each cell of held, the drawing as it stands: those given before, and each that
        differs from where CDD last drew the cell."""
        sides = {name: "".join(side for side in _SIDES if side in self.given.get(name, "") or self.differs(name, box, side)) for name, box in held.items()}
        return {name: given for name, given in sides.items() if given}

    def differs(self, name: str, box: Box, side: str) -> bool:
        """Whether box has the cell called name elsewhere on side than CDD last drew it."""
        return name in self.boxes and not _same(getattr(self.boxes[name], side), getattr(box, side))

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> LastDrawn:
        return cls({name: Box(*box) for name, box in record["boxes"].items()}, dict(record["given"]), bool(record["is_whole"]))

    @property
    def record(self) -> dict[str, Any]:
        return {"boxes": {name: [getattr(box, side) for side in _SIDES] for name, box in self.boxes.items()}, "given": dict(self.given), "is_whole": self.is_whole}


def _same(one: float, other: float) -> bool:
    return abs(one - other) <= _SAME


class PlacesPutBack:
    """The cells of a drawing whose place or size, as a person gave it, a render drawn over it did not keep: held is
    where each cell stood, now where the render draws it, last where CDD had last drawn it, and cells those the render
    placed. A card that moved as far as the bar it is under, or a lane's card as far as its lane, kept its place."""

    def __init__(self, last: LastDrawn, held: Mapping[str, Box], now: Mapping[str, Box], cells: CellsPlaced) -> None:
        self._last = last
        self._held = held
        self._now = now
        self._cells = [cell for cell in cells.cells if cell.cell_id in held and cell.cell_id in now]
        self._given = last.given_on(held)
        self._is_whole = last.is_whole or not held or cells.as_laid_out
        self._put_back = {cell.cell_id: sides for cell in self._cells if (sides := self._sides_put_back(cell))}

    @property
    def told(self) -> tuple[str, ...]:
        """Each cell put back, in words; and, when the drawing has no whole record and cells nobody is known to have
        placed moved apart from their bars, that places may have been put back."""
        named = tuple(self._said(cell, self._put_back[cell.cell_id]) for cell in self._cells if cell.cell_id in self._put_back)
        return (*named, *([MAY_HAVE_BEEN_PUT_BACK] if self._may_have_put_back else []))

    @property
    def drawn(self) -> LastDrawn:
        """Where the cells stand as the drawing is now written, each side a person gave that was kept still theirs."""
        given = {name: sides for name, sides in self._given.items() if name in self._now and name not in self._put_back}
        return LastDrawn(dict(self._now), given, self._is_whole or self._may_have_put_back)

    @property
    def _may_have_put_back(self) -> bool:
        return not self._is_whole and any(self._moved_apart(cell, side) for cell in self._cells if cell.cell_id not in self._put_back for side in "xy")

    def _sides_put_back(self, cell: PlacedCell) -> str:
        given = self._given.get(cell.cell_id, "")
        return "".join(side for side in given if (self._moved_apart(cell, side) if side in "xy" else self._size_undone(cell, side)))

    def _size_undone(self, cell: PlacedCell, side: str) -> bool:
        """Whether the cell is drawn smaller than the person made it, or at the size it had before they sized it."""
        held, now = getattr(self._held[cell.cell_id], side), getattr(self._now[cell.cell_id], side)
        if _same(held, now):
            return False
        return now < held or not self._last.differs(cell.cell_id, self._now[cell.cell_id], side)

    def _moved_apart(self, cell: PlacedCell, side: str) -> bool:
        """Whether the cell is drawn, on side, neither where it stood nor as far from there as what it stands with."""
        by, with_it = self._shift(cell.cell_id, side), self._shifts_beside(cell, side)
        if any(_same(by, shift) for shift in with_it):
            return False
        return not _same(by, 0) or self._is_back_under_moved_bar(cell, side, with_it)

    def _is_back_under_moved_bar(self, cell: PlacedCell, side: str, with_it: list[float]) -> bool:
        """Whether a cell drawn right where the person put it is there because its bar moved as far as they had moved
        the cell, which is back at its own place under it."""
        if not self._last.differs(cell.cell_id, self._held[cell.cell_id], side):
            return False
        moved = getattr(self._now[cell.cell_id], side) - getattr(self._last.boxes[cell.cell_id], side)
        return any(_same(moved, shift) for shift in with_it)

    def _shift(self, name: str, side: str) -> float:
        return getattr(self._now[name], side) - getattr(self._held[name], side)

    def _shifts_beside(self, cell: PlacedCell, side: str) -> list[float]:
        """How far what the cell stands with moved: the bar it is under, across, or its lane, down; for a bar, a lane or
        a card whose bar is new, each bar or lane beside it that no person moved."""
        whole = self._stands_with(cell, side)
        if whole != cell.cell_id and whole in self._held and whole in self._now:
            return [self._shift(whole, side)]
        beside = [other for other in self._cells if other.cell_id != cell.cell_id and self._stands_with(other, side) in (whole, other.cell_id)]
        return [self._shift(other.cell_id, side) for other in beside if side not in self._given.get(other.cell_id, "")]

    def _stands_with(self, cell: PlacedCell, side: str) -> str:
        return cell.column if side == "x" else cell.line

    def _said(self, cell: PlacedCell, sides: str) -> str:
        held, now = self._held[cell.cell_id], self._now[cell.cell_id]
        sized = "w" in sides or "h" in sides
        was, is_now = ((f", {box.w:g} wide and {box.h:g} high" if sized else "") for box in (held, now))
        named = f"'{cell.words}' ({cell.cell_id}) stood at ({held.x:g}, {held.y:g})"
        if not sized and _same(held.x, now.x) and _same(held.y, now.y):
            return f"{named}, away from its bar; the bar moved as far, and it is drawn at its own place under it."
        return f"{named}{was}, and is drawn at ({now.x:g}, {now.y:g}){is_now}. {cell.why}".strip()


class DrawnPlaces:
    """Where CDD last drew the cells of each drawing (*LastDrawn*), a file for each drawing in a folder beside the render
    stamps, so the next cdd server knows them too; held in this object alone when there is no folder to keep them in."""

    def __init__(self, kept_in: Callable[[], Path | None] = lambda: None) -> None:
        self._kept_in = kept_in
        self._held: dict[Path, LastDrawn] = {}

    def redrawn(self, drawing: Path, held: str, text: str, placed: CellsPlaced | None, ids: Mapping[str, str] = {}) -> tuple[str, ...]:
        """Keep where the cells of text, just written as the drawing over held, stand, and answer what of a person's
        places it did not keep, in words (*PlacesPutBack* ``told``). placed is what the render says of the cells it
        placed: none for one whose practice says nothing, and for a drawing only named again or with cells taken off, of
        which only a record there already is kept up. ids gives each cell of that record its new id."""
        last = self.last(drawing)
        if placed is None and last is None:
            return ()
        format = Format.from_extension(Path(drawing).suffix)
        put_back = PlacesPutBack((last or LastDrawn()).rekeyed(ids), boxes_on(held, format), boxes_on(text, format), placed or CellsPlaced())
        self._keep(drawing, put_back.drawn)
        return put_back.told

    def last(self, drawing: Path) -> LastDrawn | None:
        """Where the drawing's cells were last drawn; none for one with no record."""
        file = self._file_of(drawing)
        if file is None:
            return self._held.get(Path(drawing).resolve())
        if not long_path(file).is_file():
            return None
        try:
            return LastDrawn.from_record(json.loads(long_path(file).read_text(encoding="utf-8"))["last"])
        except (ValueError, KeyError, TypeError, AttributeError) as reason:
            raise LastDrawnUnreadable(f"{file} does not say where {drawing} was last drawn: {reason}. Delete it, and the next render starts it again") from reason

    def _keep(self, drawing: Path, last: LastDrawn) -> None:
        file = self._file_of(drawing)
        if file is None:
            self._held[Path(drawing).resolve()] = last
            return
        long_path(file.parent).mkdir(parents=True, exist_ok=True)
        FileSwap(long_path(file)).write_text(json.dumps({"drawing": Path(drawing).name, "last": last.record}), newline="")

    def _file_of(self, drawing: Path) -> Path | None:
        folder = self._kept_in()
        if folder is None:
            return None
        resolved = Path(drawing).resolve()
        try:
            named = Path(os.path.relpath(resolved, Path(folder).resolve())).as_posix()
        except ValueError:
            # On another drive, which no path from the folder reaches.
            named = resolved.as_posix()
        return Path(folder) / DRAWN_PLACES_FOLDER / f"{resolved.stem}-{hashlib.sha256(named.encode('utf-8')).hexdigest()[:_HASH_LETTERS]}.json"
