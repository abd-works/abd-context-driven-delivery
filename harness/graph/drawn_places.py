"""DrawnPlaces, LastDrawn, PlacesPutBack. Where CDD last drew each cell of a drawing, and which of them a person placed,
so a render that does not keep a place a person gave a card says so.

The graph keeps no text of a drawing (CDR 0006). What it keeps here is each cell's box as it was last written, beside
the render stamps, and the sides of it a person gave: a cell a person moved stands, on the drawing read for the next
render, elsewhere than where CDD last drew it. Nothing is worked out from where the cells beside it stand, which took a
whole sub-epic dragged together for a layout's own move (card 9b99bbcde8f2). The records are the checkout's, not one
session's, so a ticket's new session has them, and a new worktree starts from the main clone's. For a drawing with none,
as in a new clone, each cell that stands elsewhere than a layout alone puts it may be one a person placed: a render that
does not keep one says so once."""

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
from harness.graph.drawn_mark import DrawnMark
from harness.graph.file_lines import long_path
from harness.guidance.cells_placed import CellsPlaced, PlacedCell
from harness.markdown.format import Format
from harness.process.file_swap import FileSwap
from harness.process.whole_path import whole_path
from harness.whiteboard import Box, Whiteboard

DRAWN_PLACES_FOLDER = "drawn-places"
MAY_HAVE_BEEN_PUT_BACK = (
    "There was no record of where CDD last drew the cards and bars of this drawing, and some of them that stood elsewhere "
    "than a layout puts them are now drawn elsewhere, so places a person gave them may have been put back. Compare the drawing with the one in git. From now on "
    "each place put back is named."
)
"""What a render says, once, of a drawing it moved or resized cards on with no record of where CDD last drew them."""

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
    (given), such as "xy" for a card dragged and "w" for a bar made wider. may_be_given holds, the same way, the sides a
    person may have given before any were kept, those where a layout alone puts the cell elsewhere; none while no render
    has told where a layout puts them."""

    boxes: Mapping[str, Box] = field(default_factory=dict)
    given: Mapping[str, str] = field(default_factory=dict)
    may_be_given: Mapping[str, str] | None = None

    def rekeyed(self, ids: Mapping[str, str]) -> LastDrawn:
        """This with each cell of ids under its new id."""
        return replace(self, boxes={ids.get(name, name): box for name, box in self.boxes.items()}, given=_rekeyed(self.given, ids), may_be_given=None if self.may_be_given is None else _rekeyed(self.may_be_given, ids))

    def drawn_since(self, held: Mapping[str, Box]) -> LastDrawn:
        """This brought up to held, a drawing a tool drew after this was kept, as in another checkout whose drawing git
        brought here: each cell was last drawn where it stands there. A side that draw changed is no longer known to be a
        person's; every other stays theirs."""
        def unchanged(sides: Mapping[str, str]) -> dict[str, str]:
            left = {name: "".join(side for side in given if name in held and not self.differs(name, held[name], side)) for name, given in sides.items()}
            return {name: given for name, given in left.items() if given}

        return LastDrawn(dict(held), unchanged(self.given), None if self.may_be_given is None else unchanged(self.may_be_given))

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
        return cls({name: Box(*box) for name, box in record["boxes"].items()}, dict(record["given"]), record["may_be_given"])

    @property
    def record(self) -> dict[str, Any]:
        return {"boxes": {name: [getattr(box, side) for side in _SIDES] for name, box in self.boxes.items()}, "given": dict(self.given), "may_be_given": None if self.may_be_given is None else dict(self.may_be_given)}


def _rekeyed(sides: Mapping[str, str], ids: Mapping[str, str]) -> dict[str, str]:
    return {ids.get(name, name): each for name, each in sides.items()}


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
        self._may_be_given = self._may_be_given_on(held, cells.laid_out)
        self._put_back = {cell.cell_id: sides for cell in self._cells if (sides := self._sides_put_back(cell, self._given))}

    @property
    def told(self) -> tuple[str, ...]:
        """Each cell put back, in words; and, once, that places may have been put back, when the render did not keep one a
        person may have given before any were kept."""
        named = tuple(self._said(cell, self._put_back[cell.cell_id]) for cell in self._cells if cell.cell_id in self._put_back)
        return (*named, *([MAY_HAVE_BEEN_PUT_BACK] if self._may_have_put_back else []))

    @property
    def drawn(self) -> LastDrawn:
        """Where the cells stand as the drawing is now written, each side a person gave that was kept still theirs."""
        given = {name: sides for name, sides in self._given.items() if name in self._now and name not in self._put_back}
        may_be_given = {} if self._may_have_put_back else self._may_be_given
        return LastDrawn(dict(self._now), given, may_be_given and {name: sides for name, sides in may_be_given.items() if name in self._now})

    @property
    def _may_have_put_back(self) -> bool:
        return any(self._sides_put_back(cell, self._may_be_given or {}) for cell in self._cells if cell.cell_id not in self._put_back)

    def _may_be_given_on(self, held: Mapping[str, Box], laid_out: Mapping[str, Box] | None) -> Mapping[str, str] | None:
        """The sides of each cell of held a person may have given before any were kept: those kept as such, else those
        where laid_out, what a layout alone draws, puts the cell elsewhere; none while no render has told that."""
        if self._last.may_be_given is not None or laid_out is None:
            return self._last.may_be_given if held else {}
        return LastDrawn(laid_out).given_on(held)

    def _sides_put_back(self, cell: PlacedCell, sides: Mapping[str, str]) -> str:
        """The sides of the cell, of those sides gives it, the render did not keep."""
        given = sides.get(cell.cell_id, "")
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
        a card whose bar is new, each bar or lane beside it that no person moved. The cards of a bar that may have been
        dragged with it say nothing of how far the bar had to move."""
        whole = self._stands_with(cell, side)
        if whole != cell.cell_id and whole in self._held and whole in self._now:
            return [self._shift(whole, side)]
        beside = [other for other in self._cells if other.cell_id != cell.cell_id and self._stands_with(other, side) in (whole, other.cell_id)]
        own = {other.cell_id for other in beside if self._stands_with(other, side) == cell.cell_id and side in (self._may_be_given or {}).get(other.cell_id, "")}
        return [self._shift(other.cell_id, side) for other in beside if side not in self._given.get(other.cell_id, "") and other.cell_id not in own]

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
    """Where CDD last drew the cells of each drawing (*LastDrawn*), a file for each drawing, so the next cdd server knows
    them too: in the folder kept_in answers, or, once opened on a checkout, in one folder of it that every session there
    shares (``opened_on``); held in this object alone when there is no folder to keep them in."""

    def __init__(self, kept_in: Callable[[], Path | None] = lambda: None) -> None:
        self._kept_in = kept_in
        self._held: dict[Path, LastDrawn] = {}
        # The checkout the records are kept in, the main clone it was made from, and the folder of each that holds them.
        self._checkout: Path | None = None
        self._main_clone: Path | None = None
        self._within = Path()

    def opened_on(self, checkout: Path, main_clone: Path, within: Path) -> None:
        """Keep the records in the folder within of checkout from now on, whichever session there draws, and start a
        drawing with none from the record the same folder of main_clone holds of it (``_last_in_main_clone``)."""
        self._checkout, self._main_clone, self._within = whole_path(checkout), whole_path(main_clone), within

    def redrawn(self, drawing: Path, held: str, text: str, placed: CellsPlaced | None, ids: Mapping[str, str] = {}) -> tuple[str, ...]:
        """Keep where the cells of text, just written as the drawing over held, stand, and answer what of a person's
        places it did not keep, in words (*PlacesPutBack* ``told``). placed is what the render says of the cells it
        placed: none for one whose practice says nothing, and for a drawing only named again or with cells taken off, of
        which only a record there already is kept up. ids gives each cell of that record its new id."""
        last = self.last(drawing) or self._last_in_main_clone(drawing, held)
        if placed is None and last is None:
            return ()
        if placed is None and text == held:
            # Only named again: every cell stands where it stood, so the record is kept under the new ids, unread. A
            # cell a person moved since still differs from it at the next draw. Reading both drawings was a sixth of a
            # story's rename on this repository's story map (card c682c9808a5b).
            self._keep(drawing, last.rekeyed(ids))
            return ()
        format = Format.from_extension(Path(drawing).suffix)
        stood, known = boxes_on(held, format), (last or LastDrawn()).rekeyed(ids)
        if last is not None and DrawnMark(held).is_drawn_by_a_tool:
            # A person's change breaks the mark, so each place that differs from the record is a tool's draw elsewhere.
            # Read as a person's, 1,480 of the 1,785 cells of this repository's story map were (issue 321).
            known = known.drawn_since(stood)
        put_back = PlacesPutBack(known, stood, boxes_on(text, format), placed or CellsPlaced())
        self._keep(drawing, put_back.drawn)
        return put_back.told

    def keep_given(self, drawing: Path, text: str) -> None:
        """Keep each place a person gave the cells of text, the drawing as it stands, as theirs before a tool marks it
        as its own draw (*RenderStamps* ``stamp``): from then on the mark says a tool put every cell where it is."""
        last = self.last(drawing) or self._last_in_main_clone(drawing, text)
        if last is None:
            return
        stands = boxes_on(text, Format.from_extension(Path(drawing).suffix))
        self._keep(drawing, replace(last, boxes=stands, given=last.given_on(stands)))

    def last(self, drawing: Path) -> LastDrawn | None:
        """Where the drawing's cells were last drawn; none for one with no record."""
        file = self._file_of(drawing)
        if file is None:
            return self._held.get(whole_path(drawing))
        return self._read(file, drawing) if long_path(file).is_file() else None

    def _last_in_main_clone(self, drawing: Path, held: str) -> LastDrawn | None:
        """The main clone's record of the same drawing, when its file there says held, as in a worktree just made from
        it: each place a person gave the cards there is then known here. None otherwise, since every place the two
        drawings differ in would read as one a person gave."""
        resolved = whole_path(drawing)
        if self._checkout is None or self._main_clone in (None, self._checkout) or not resolved.is_relative_to(self._checkout):
            return None
        there = self._main_clone / resolved.relative_to(self._checkout)
        file = self._file_in(self._main_clone / self._within, there)
        if not long_path(file).is_file() or not long_path(there).is_file():
            return None
        if long_path(there).read_text(encoding="utf-8").splitlines() != held.splitlines():
            return None
        return self._read(file, there)

    def _read(self, file: Path, drawing: Path) -> LastDrawn:
        try:
            return LastDrawn.from_record(json.loads(long_path(file).read_text(encoding="utf-8"))["last"])
        except (ValueError, KeyError, TypeError, AttributeError) as reason:
            raise LastDrawnUnreadable(f"{file} does not say where {drawing} was last drawn: {reason}. Delete it, and the next render starts it again") from reason

    def _keep(self, drawing: Path, last: LastDrawn) -> None:
        file = self._file_of(drawing)
        if file is None:
            self._held[whole_path(drawing)] = last
            return
        long_path(file.parent).mkdir(parents=True, exist_ok=True)
        FileSwap(long_path(file)).write_text(json.dumps({"drawing": Path(drawing).name, "last": last.record}), newline="")

    def _file_of(self, drawing: Path) -> Path | None:
        folder = self._kept_in() if self._checkout is None else self._checkout / self._within
        return None if folder is None else self._file_in(folder, drawing)

    def _file_in(self, folder: Path, drawing: Path) -> Path:
        resolved = whole_path(drawing)
        try:
            named = Path(os.path.relpath(resolved, whole_path(folder))).as_posix()
        except ValueError:
            # On another drive, which no path from the folder reaches.
            named = resolved.as_posix()
        return Path(folder) / DRAWN_PLACES_FOLDER / f"{resolved.stem}-{hashlib.sha256(named.encode('utf-8')).hexdigest()[:_HASH_LETTERS]}.json"
