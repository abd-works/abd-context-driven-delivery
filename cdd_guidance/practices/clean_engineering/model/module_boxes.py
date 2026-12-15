"""ModuleBoxes. Where the boxes of a modules drawing stand once a module went under another one: the moved module's box
inside its new parent's, and every box the parent grew over shifted clear of it (card 92a30153e17a). A drawing drawn again
after a move keeps each box where the person placed it, so without this the moved module would stand outside the module
it is now in, and the parent, drawn larger to hold it, would cover its neighbour."""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator
from dataclasses import replace

from harness.graph.drawn_ids import DrawnKeys
from harness.whiteboard import Box

from cdd_guidance.practices.clean_engineering.model.diagram.module_layout import MODULE_CHILD_GAP, MODULE_CHILD_PAD_X, MODULE_CHILD_PAD_Y, MODULE_ROW_GAP


class BoxesOnDrawing(ABC):
    """The boxes of one drawing's text, each measured from the page's corner, by its cell's id."""

    @classmethod
    def of(cls, text: str) -> BoxesOnDrawing:
        return (BoxesOnBoard if text.lstrip().startswith("{") else BoxesOnDrawio)(text)

    @abstractmethod
    def box(self, cell: str) -> Box | None:
        """Where the cell stands; none when the drawing has no box of that id."""

    @abstractmethod
    def with_boxes(self, boxes: dict[str, Box]) -> str:
        """The drawing's text with each cell of boxes there, everything else on the page as it was."""


class BoxesOnBoard(BoxesOnDrawing):
    """A whiteboard's, each element measured from the board's own corner."""

    def __init__(self, text: str) -> None:
        self._text = text
        self._elements = json.loads(text)["elements"]

    def box(self, cell: str) -> Box | None:
        held = self._elements.get(cell, {})
        return Box(held["x"], held["y"], held.get("w", 0), held.get("h", 0)) if "x" in held and "y" in held else None

    def with_boxes(self, boxes: dict[str, Box]) -> str:
        board = json.loads(self._text)
        for cell, box in boxes.items():
            held = board["elements"][cell]
            held.update({side: value for side, value in (("x", box.x), ("y", box.y), ("w", box.w), ("h", box.h)) if side in held})
        return json.dumps(board, indent=1, ensure_ascii=False)


class BoxesOnDrawio(BoxesOnDrawing):
    """A draw.io diagram's, each cell measured there from the corner of the cell it is in."""

    _CELL = re.compile(r"<(UserObject|object|mxCell)\b[^>]*?\sid=\"([^\"]*)\"[^>]*>")
    _PARENT = re.compile(r"\sparent=\"([^\"]*)\"")
    _PLACE = re.compile(r"<mxGeometry\b[^>]*>")
    _SIDES = ("x", "y", "width", "height")

    def __init__(self, text: str) -> None:
        self._text = text
        starts = [(found.group(2), found) for found in self._CELL.finditer(text)]
        self._places: dict[str, tuple[str, re.Match[str]]] = {}
        for at, (cell, found) in enumerate(starts):
            end = starts[at + 1][1].start() if at + 1 < len(starts) else len(text)
            place, parent = self._PLACE.search(text, found.end(), end), self._PARENT.search(text, found.start(), end)
            if place is not None and 'relative="1"' not in place.group(0):
                self._places.setdefault(cell, (parent.group(1) if parent is not None else "", place))

    def box(self, cell: str) -> Box | None:
        held = self._places.get(cell)
        if held is None:
            return None
        corner = self.box(held[0])
        box = Box(*(self._side(held[1].group(0), side) for side in self._SIDES))
        return box if corner is None else box.shifted(corner.x, corner.y)

    def with_boxes(self, boxes: dict[str, Box]) -> str:
        written = []
        for cell, box in boxes.items():
            parent, place = self._places[cell]
            corner = boxes.get(parent) or self.box(parent)
            within = box if corner is None else box.shifted(-corner.x, -corner.y)
            written.append((place, self._said(place.group(0), within)))
        text = self._text
        for place, said in sorted(written, key=lambda each: -each[0].start()):
            text = text[:place.start()] + said + text[place.end():]
        return text

    @staticmethod
    def _side(place: str, side: str) -> float:
        found = re.search(rf'\s{side}="([^"]*)"', place)
        return float(found.group(1)) if found is not None else 0.0

    def _said(self, place: str, box: Box) -> str:
        for side, value in zip(self._SIDES, (box.x, box.y, box.w, box.h)):
            if abs(self._side(place, side) - value) < 1e-6:
                continue
            said = f' {side}="{value:g}"'
            place, found = re.subn(rf'\s{side}="[^"]*"', said, place)
            place = place if found else place.replace("<mxGeometry", f"<mxGeometry{said}", 1)
        return place


class ModuleBoxes:
    """The boxes of the modules a drawing shows, by each module's path now: as they stood before the move (*before*, keyed
    by was) and as the move drew them (*after*, keyed by now)."""

    def __init__(self, before: BoxesOnDrawing, was: DrawnKeys, after: BoxesOnDrawing, now: DrawnKeys) -> None:
        self._before = _module_boxes(before.box, was)
        self._after = after
        self._boxes = _module_boxes(after.box, now)
        # What else is drawn in each module's box, as a board writes a module's purpose, by the module's path.
        self._within = {cell: key[0] for cell, key in now.keys.items() if len(key) == 2 and key[1] and after.box(cell) is not None}
        self._cells = {key[0]: cell for cell, key in now.keys.items() if key[1:] == ("",)}
        self._corners = {path: (box.x, box.y) for path, box in self._boxes.items()}
        drawn = {key for cell, key in was.keys.items() if before.box(cell) is not None}
        self._new = {cell for cell in self._within if now.keys[cell] not in drawn}

    def placed(self, moved: str) -> str:
        """The drawing's text with the module at moved inside the box of the nearest module above it, or clear of the
        others when it is at the top, and each box one of them grew over shifted clear."""
        if moved in self._boxes:
            self._stand(moved)
            for path in self._above(moved):
                self._clear_round(path)
                self._hold_all_in(path)
                self._clear_round(path)
        return self._after.with_boxes({**{self._cells[path]: box for path, box in self._boxes.items()}, **self._words_with_their_module})

    def _stand(self, moved: str) -> None:
        box, container, beside = self._boxes[moved], next(self._above(moved), None), self._beside(moved)
        if container is None:
            if any(box.overlaps(self._boxes[each]) for each in beside):
                self._shift(moved, box.moved_to(min(self._boxes[each].x for each in beside), max(_bottom(self._boxes[each]) for each in beside) + MODULE_ROW_GAP))
            return
        outer = self._boxes[container]
        if not beside:
            self._shift(moved, box.moved_to(outer.x + MODULE_CHILD_PAD_X, _bottom(outer) - MODULE_CHILD_PAD_Y - box.h))
            return
        self._shift(moved, self._free_place(box, outer, [self._boxes[each] for each in beside]))

    def _free_place(self, box: Box, outer: Box, beside: list[Box]) -> Box:
        """The first place beside or below one of beside that outer has room for, else below them all."""
        places = [box.moved_to(_right(each) + MODULE_CHILD_GAP, each.y) for each in beside] + [box.moved_to(each.x, _bottom(each) + MODULE_CHILD_GAP) for each in beside]
        room = [
            place
            for place in sorted(places, key=lambda each: (each.y, each.x))
            if _right(place) + MODULE_CHILD_PAD_X <= _right(outer) and _bottom(place) + MODULE_CHILD_PAD_Y <= _bottom(outer) and not any(place.overlaps(each) for each in beside)
        ]
        return room[0] if room else box.moved_to(min(each.x for each in beside), max(_bottom(each) for each in beside) + MODULE_CHILD_GAP)

    def _hold_all_in(self, container: str) -> None:
        """Grow the container to hold every module in it."""
        outer, inner = self._boxes[container], [self._boxes[each] for each in self._boxes if next(self._above(each), None) == container]
        if inner:
            right, bottom = max(map(_right, inner)) + MODULE_CHILD_PAD_X, max(map(_bottom, inner)) + MODULE_CHILD_PAD_Y
            self._boxes[container] = replace(outer, w=max(outer.w, right - outer.x), h=max(outer.h, bottom - outer.y))

    def _clear_round(self, path: str) -> None:
        """Shift each module beside the one at path that it now covers, and did not before, to the same distance right of
        or below it as it stood, then each one that covers in turn."""
        was, now = self._before.get(path), self._boxes[path]
        if was is None:
            return
        for each in self._beside(path):
            stood, stands = self._before.get(each), self._boxes[each]
            if stood is None or not now.overlaps(stands):
                continue
            below, right = stood.y - _bottom(was), stood.x - _right(was)
            if below >= 0:
                self._shift(each, stands.moved_to(stands.x, _bottom(now) + below))
            elif right >= 0:
                self._shift(each, stands.moved_to(_right(now) + right, stands.y))
            else:
                continue
            self._clear_round(each)

    def _shift(self, path: str, to: Box) -> None:
        """Move the module at path, and every module in it, so its corner is at to's."""
        rightward, downward = to.x - self._boxes[path].x, to.y - self._boxes[path].y
        for each, box in self._boxes.items():
            if each == path or each.startswith(f"{path}/"):
                self._boxes[each] = box.shifted(rightward, downward)

    def _above(self, path: str) -> Iterator[str]:
        """Each module drawn that the one at path is in, the nearest first."""
        while "/" in path:
            path = path.rpartition("/")[0]
            if path in self._boxes:
                yield path

    def _beside(self, path: str) -> list[str]:
        container = next(self._above(path), None)
        return [each for each in self._boxes if each != path and next(self._above(each), None) == container]

    @property
    def _words_with_their_module(self) -> dict[str, Box]:
        """Each thing drawn in a module's box, as far from its corner as before; one drawn for the first time, for a
        module that had none in it, at the corner a render gives it."""
        stand = {}
        for cell, path in self._within.items():
            box, module, corner = self._after.box(cell), self._boxes.get(path), self._corners.get(path)
            if module is None or corner is None:
                continue
            new = cell in self._new
            stand[cell] = box.moved_to(module.x + MODULE_CHILD_PAD_X, module.y + MODULE_CHILD_PAD_Y) if new else box.shifted(module.x - corner[0], module.y - corner[1])
        return stand


def _module_boxes(box_of: Callable[[str], Box | None], keys: DrawnKeys) -> dict[str, Box]:
    return {key[0]: box for cell, key in keys.keys.items() if key[1:] == ("",) and (box := box_of(cell)) is not None}


def _right(box: Box) -> float:
    return box.x + box.w


def _bottom(box: Box) -> float:
    return box.y + box.h
