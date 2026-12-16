"""A draw.io drawing rendered onto one that is already there, page by page: what only the file held stays in it.

Each page of the file is matched with the page of the render that draws it, each render page with one page of the file
at most: the page with the same id, else the page that draws more than half of its cards (its vertices, not its
arrows) under the names the file gives them. Any other page is a page of a person's own, such as a "System Wide"
overview drawn by hand, or one an earlier render left beside the page it draws now: it stays its own page, as it was,
where the file had it among the pages the render draws, with every cell on it.

On a matched page, each cell both draw keeps the place the file gave it on the page, since people lay a drawing out by
hand, and the size the person gave it when that is larger than the render's. The place is kept on the page, not as the
numbers the file wrote: a card the file drew on the page that the render draws inside a container, such as an aggregate
inside its bounded context, is measured from the container's corner, so it stays where the person put it. A container
the file does not hold, round cards the person placed, is drawn round them with the room the render gives it, behind
every other cell. A cell only the file holds is put back on the page; one whose words the render drew under another
name, or one with no words on a page whose cells the render named anew, is left out, so it is not drawn twice, and
named as dropped. An arrow that joins two cells staying under their own names is put back, whatever it says, when the
render draws none between them, as is any cell a person drew in the draw.io editor, which gives its cells ids of a form
of its own. A cell put back whose container, or an edge whose card, is left out goes to the one drawn again in its
place, where the person sees it, or with none onto the page, so no cell names one that is not in the file
(*_CellsRejoined*). A cell the render names as one it takes off (``taken_off``), by its exact id, such as the actor of a
story that has none now, is left out wherever the person put it, and named as dropped; a person's own cell that says the
same words has another id, and stays. Unless the render placed the file's cells itself (``layout_kept``), when each
stays where it put it.
"""

from __future__ import annotations

import copy
import math
import re
import xml.etree.ElementTree as ET
from collections.abc import Collection
from functools import cached_property
from typing import Dict, List, Optional, Tuple

from harness.guidance.practice_formats import Reshaped
from harness.guidance.second_cards import TAKEN_OFF, SecondCards, set_apart

# The two cells every draw.io page holds, which no one draws.
_PAGE_CELLS = frozenset({"0", "1"})
_LAYER = "1"
_SIDES = ("x", "y")
_SIZES = ("width", "height")
# What an edge names its ends in, what its style calls the side it joins each on, and the point that says where an end
# that joins no cell is.
_ENDS = {"source": ("exit", "sourcePoint"), "target": ("entry", "targetPoint")}
# The id the draw.io editor gives a cell a person draws: twenty random characters, then a number. A render's is a number
# or the words of what it draws, with no capital, and twenty random characters nearly always hold one. A person's cell
# with an id of a render's form cannot be told from an earlier render's, and is left out as one on purpose: kept, every
# old arrow of a class diagram, numbered by its render, would come back.
_EDITOR_ID = re.compile(r"(?=.*[A-Z])[A-Za-z0-9_-]{20}-\d+")


def is_drawn_by_a_person(cell_id: str) -> bool:
    """Whether cell_id is of the form the draw.io editor gives the cells a person draws."""
    return _EDITOR_ID.fullmatch(cell_id) is not None


def _words_of(cell: ET.Element) -> str:
    return cell.get("value") or cell.get("label") or ""


def _kind_of(cell: ET.Element) -> str:
    """The first part of the style of the cell, which says what a story map's card draws, such as story:system."""
    inner = _cell_in(cell)
    return ((inner.get("style") if inner is not None else "") or "").split(";")[0]


def _cell_in(element: ET.Element) -> Optional[ET.Element]:
    """The mxCell element is, or the one in it when it is the UserObject round a linked cell."""
    return element if element.tag == "mxCell" else element.find("mxCell")


def _along(point: ET.Element) -> Tuple[float, float]:
    return (float(point.get("x") or 0), float(point.get("y") or 0))


def _number(value: float) -> str:
    """value as draw.io writes a measure: a whole number without its point."""
    return str(int(value)) if float(value).is_integer() else str(round(value, 4))


class _Page:
    """One page of a drawing: its cells by id, as the page held them when read, and where each stands on the page."""

    def __init__(self, diagram: ET.Element) -> None:
        self.diagram = diagram
        self.root = diagram.find(".//root")
        children = list(self.root) if self.root is not None else []
        self.cells: Dict[str, ET.Element] = {cell.get("id"): cell for cell in children if cell.get("id") and cell.get("id") not in _PAGE_CELLS}

    @property
    def id(self) -> str:
        return self.diagram.get("id") or ""

    @property
    def name(self) -> str:
        return self.diagram.get("name") or ""

    def cell(self, cell_id: str) -> Optional[ET.Element]:
        """The mxCell called cell_id; none when the page has no such cell."""
        return _cell_in(self.cells[cell_id]) if cell_id in self.cells else None

    def geometry(self, cell_id: str) -> Optional[ET.Element]:
        """The mxGeometry of the cell called cell_id, when it places a vertex on the page; none for an edge's, or a label's
        measured along its edge."""
        held = self.cell(cell_id)
        geometry = held.find("mxGeometry") if held is not None else None
        return None if geometry is None or geometry.get("relative") == "1" else geometry

    def parent_of(self, cell_id: str) -> str:
        held = self.cell(cell_id)
        return (held.get("parent") if held is not None else None) or _LAYER

    def corner(self, cell_id: str) -> Tuple[float, float]:
        """Where the cell's top-left corner stands on the page: its geometry measured from its container's corner."""
        if cell_id not in self.cells:
            return (0.0, 0.0)
        geometry = self.geometry(cell_id)
        left, top = self.corner(self.parent_of(cell_id))
        if geometry is None:
            return (left, top)
        return (left + float(geometry.get("x") or 0), top + float(geometry.get("y") or 0))

    def size(self, cell_id: str) -> Tuple[float, float]:
        geometry = self.geometry(cell_id)
        return (0.0, 0.0) if geometry is None else (float(geometry.get("width") or 0), float(geometry.get("height") or 0))

    def depth(self, cell_id: str) -> int:
        return 0 if cell_id not in self.cells else 1 + self.depth(self.parent_of(cell_id))

    def mostly_drawn_by(self, drawn: "_Page") -> bool:
        """Whether drawn draws more than half of this page's cards, the vertices with or without words, under the names
        this page gives them: a page of the render's, not of a person's own. Arrows are not counted, since a person
        draws many of them between the render's cards."""
        named = self.cells
        cards = [name for name, cell in named.items() if self._is_vertex(cell)]
        return 2 * sum(1 for name in cards if name in drawn.cells) > len(cards)

    def holds_vertex(self, cell_id: str) -> bool:
        """Whether the page holds a card called cell_id, not an arrow."""
        return cell_id in self.cells and self._is_vertex(self.cells[cell_id])

    def _is_vertex(self, cell: ET.Element) -> bool:
        held = _cell_in(cell)
        return held is not None and held.get("vertex") == "1"

    def place(self, cell_id: str, corner: Tuple[float, float], size: Tuple[float, float]) -> bool:
        """Stand the cell with its corner at corner on the page, in size; true when that moved or resized it."""
        geometry = self.geometry(cell_id)
        left, top = self.corner(self.parent_of(cell_id))
        wanted = {"x": corner[0] - left, "y": corner[1] - top, "width": size[0], "height": size[1]}
        moved = {side: value for side, value in wanted.items() if abs(float(geometry.get(side) or 0) - value) > 1e-6}
        for side, value in moved.items():
            geometry.set(side, _number(value))
        return bool(moved)

    def end(self, edge_id: str, side: str) -> Optional[Tuple[float, float]]:
        """Where the edge ends at side, its source or its target, on the page: where its style joins it to the card
        there, else where a line from its next bend, or its other end, meets the card's edge, as draw.io draws it; the
        point it writes when it joins no card, and none when it writes none."""
        edge = self.cell(edge_id)
        style_word, point = _ENDS[side]
        card = edge.get(side)
        if card not in self.cells:
            return self._point_of(edge_id, point)
        (left, top), (width, height) = self.corner(card), self.size(card)
        joins = {axis: re.search(rf"(?:^|;){style_word}{axis}=(-?[\d.]+)", edge.get("style") or "") for axis in ("X", "Y")}
        if all(joins.values()):
            return (left + width * float(joins["X"].group(1)), top + height * float(joins["Y"].group(1)))
        middle = self._middle(card)
        towards = self._next_to(edge_id, side) or middle
        away = (towards[0] - middle[0], towards[1] - middle[1])
        reaches = [room / 2 / abs(by) for room, by in zip((width, height), away) if by]
        part = min([1.0, *reaches])
        return (middle[0] + away[0] * part, middle[1] + away[1] * part)

    def _next_to(self, edge_id: str, side: str) -> Optional[Tuple[float, float]]:
        """What the edge runs to from its end at side: its nearest bend, else the middle of the card at its other end,
        or the point it writes there."""
        other = "target" if side == "source" else "source"
        left, top = self.corner(self.parent_of(edge_id))
        bends = [(left + x, top + y) for x, y in map(_along, self.cell(edge_id).findall("mxGeometry/Array/mxPoint"))]
        if bends:
            return bends[0] if side == "source" else bends[-1]
        card = self.cell(edge_id).get(other)
        return self._middle(card) if card in self.cells else self._point_of(edge_id, _ENDS[other][1])

    def _point_of(self, edge_id: str, name: str) -> Optional[Tuple[float, float]]:
        """The point called name the edge writes, on the page."""
        point = self.cell(edge_id).find(f"mxGeometry/mxPoint[@as='{name}']")
        left, top = self.corner(self.parent_of(edge_id))
        return None if point is None else (left + _along(point)[0], top + _along(point)[1])

    def _middle(self, cell_id: str) -> Tuple[float, float]:
        (left, top), (width, height) = self.corner(cell_id), self.size(cell_id)
        return (left + width / 2, top + height / 2)

    def spot_on(self, cell_id: str) -> Tuple[float, float]:
        """Where a cell measured along its container stands on the page: words along an edge, from -1 at its source to 1
        at its target, or a part of a card, from 0 to 1 across and down it; moved by the offset it writes."""
        held, geometry = self.parent_of(cell_id), self.cell(cell_id).find("mxGeometry")
        across, down = _along(geometry)
        offset = geometry.find("mxPoint[@as='offset']")
        right, under = _along(offset) if offset is not None else (0.0, 0.0)
        container = self.cell(held)
        if container is None or container.get("edge") != "1":
            (left, top), (width, height) = self.corner(held), self.size(held)
            return (left + width * across + right, top + height * down + under)
        start, stop = (self.end(held, side) or self.corner(held) for side in _ENDS)
        part = (across + 1) / 2
        return (start[0] + (stop[0] - start[0]) * part + right, start[1] + (stop[1] - start[1]) * part + under)

    def to_back(self, cell_id: str) -> None:
        """Draw the cell behind every other cell of the page."""
        cell = self.cells[cell_id]
        self.root.remove(cell)
        layer = next((index for index, each in enumerate(self.root) if each.get("id") == _LAYER), -1)
        self.root.insert(layer + 1, cell)


class _CellsRejoined:
    """The cells a drawing keeps from the file, each on what stands of what it hung on there: the container and the cards
    drawn again in place of the file's own."""

    def __init__(self, held: _Page, drawn: _Page) -> None:
        self._held = held
        self._drawn = drawn
        self._new: Dict[str, List[str]] = {}
        for name, cell in drawn.cells.items():
            if _words_of(cell) and name not in held.cells:
                self._new.setdefault(_words_of(cell), []).append(name)

    def drawn_again_as(self, name: str) -> str:
        """The cell the render drew again in place of the file's cell called name, which says the same words; of several
        that do, such as the actor of each story, the one in the same container, then the nearest. Empty for none."""
        said = self._new.get(_words_of(self._held.cells[name]), []) if name in self._held.cells else []
        if len(said) < 2:
            return said[0] if said else ""
        container, corner = self._container_of(name), self._held.corner(name)
        return min(said, key=lambda each: (self._drawn.parent_of(each) != container, math.dist(self._drawn.corner(each), corner)))

    def rejoin(self, name: str) -> None:
        """Put the cell called name, kept from the file, in what stands of its container, and an edge on what stands of
        the cards it joins, each where the person sees it; an end whose card is gone stays where the card had it."""
        cell, container = self._drawn.cell(name), self._container_of(name)
        if container != self._held.parent_of(name):
            cell.set("parent", container)
            self._stand_in(name, container)
        for side, (_, point) in _ENDS.items():
            joined = cell.get(side)
            if not joined or (card := self._standing(joined)) == joined:
                continue
            if card:
                cell.set(side, card)
                continue
            del cell.attrib[side]
            if joined in self._held.cells:
                self._set_point(cell, point, self._measured_in(container, self._held.end(name, side)))

    def _standing(self, name: str) -> str:
        """The cell of the page that stands for the file's cell called name: itself, or the one drawn again in its place."""
        return name if name in _PAGE_CELLS or name in self._drawn.cells else self.drawn_again_as(name)

    def _container_of(self, name: str) -> str:
        """What stands of the container the file's cell called name is in, or of the nearest one round that; the page's
        layer when none does."""
        container = self._held.parent_of(name)
        while container in self._held.cells:
            if standing := self._standing(container):
                return standing
            container = self._held.parent_of(container)
        return container if container in _PAGE_CELLS else _LAYER

    def _stand_in(self, name: str, container: str) -> None:
        """Measure the cell from container's corner, so it stays where it stood on the page: an edge by its points, words
        along an arrow that is gone by where they stood. A cell measured along its container stays as it is on the one
        drawn again."""
        held_in, geometry = self._held.parent_of(name), self._drawn.cell(name).find("mxGeometry")
        if geometry is None:
            return
        if self._drawn.cell(name).get("edge") == "1":
            left, top = self._held.corner(held_in)
            for point in geometry.iter("mxPoint"):
                if point.get("as") != "offset":
                    x, y = _along(point)
                    self._write(point, self._measured_in(container, (left + x, top + y)))
        elif geometry.get("relative") != "1":
            self._write(geometry, self._measured_in(container, self._held.corner(name)))
        elif container != self._standing(held_in):
            del geometry.attrib["relative"]
            for point in geometry.findall("mxPoint"):
                geometry.remove(point)
            self._write(geometry, self._measured_in(container, self._held.spot_on(name)))

    def _measured_in(self, container: str, spot: Tuple[float, float]) -> Tuple[float, float]:
        """spot, a place on the page, measured from container's corner."""
        left, top = self._drawn.corner(container)
        return (spot[0] - left, spot[1] - top)

    def _set_point(self, edge: ET.Element, name: str, place: Tuple[float, float]) -> None:
        geometry = edge.find("mxGeometry")
        if geometry is None:
            geometry = ET.SubElement(edge, "mxGeometry", attrib={"relative": "1", "as": "geometry"})
        point = geometry.find(f"mxPoint[@as='{name}']")
        self._write(point if point is not None else ET.SubElement(geometry, "mxPoint", attrib={"as": name}), place)

    def _write(self, placed: ET.Element, place: Tuple[float, float]) -> None:
        for side, value in zip(_SIDES, place):
            placed.set(side, _number(value))


class _PageKept:
    """One page of the file kept on the page of the render that draws it."""

    def __init__(self, held: _Page, drawn: _Page, layout_kept: bool, taken_off: Collection[str]) -> None:
        self._held = held
        self._taken_off = taken_off
        self._drawn = drawn
        self._layout_kept = layout_kept
        self._by_name = dict(held.cells)
        self._rejoined = _CellsRejoined(held, drawn)
        self._keeps_names = held.mostly_drawn_by(drawn)
        self.kept: List[str] = []
        self.dropped: List[str] = []
        self.moved = False

    def keep(self) -> None:
        """Put back each cell only the file holds, name each left out, and keep the place of each both draw."""
        own_cells: Dict[str, ET.Element] = {}
        for name, cell in self._by_name.items():
            if name in self._drawn.cells:
                continue
            words = _words_of(cell)
            if why := self._left_out(name):
                kind = f" ({_kind_of(cell)})" if why != TAKEN_OFF and name in self._taken_off else ""
                self.dropped.append(f"{cell.get('id')} '{words}'{kind}, {why}")
            else:
                own_cells[name] = copy.deepcopy(cell)
                self._drawn.root.append(own_cells[name])
        if not self._layout_kept:
            self._keep_places()
        # Once each cell both draw stands where the file had it, since a cell kept is measured from its container; the
        # cards the render drew are told from the cells kept first.
        drawn_boxes = self._boxes_of(self._drawn, list(self._drawn.cells))
        second = self._second_cards
        self._drawn.cells.update(own_cells)
        for name in sorted(own_cells, key=self._held.depth):
            self._rejoined.rejoin(name)
        for name in own_cells:
            apart = self._set_apart(name, drawn_boxes, second) if name in self._taken_off else ""
            self.kept.append(f"{self._by_name[name].get('id')} '{_words_of(self._by_name[name])}'{apart}")

    def _set_apart(self, name: str, drawn_boxes: List[Tuple[float, float, float, float]], second: SecondCards) -> str:
        """What the answer adds for the cell called name, a person's card saying a story's words that the read took off
        and the page keeps: set apart below the map when it covers a cell the render drew, else where it stands."""
        if not second.drawn_as(name) or self._drawn.geometry(name) is None:
            return ""
        box = (*self._drawn.corner(name), *self._drawn.size(name))
        moved = set_apart(box, drawn_boxes)
        if moved is not None:
            self._drawn.place(name, moved[:2], moved[2:])
        return f", {second.why_kept(name, moved or box, moved is not None)}"

    def _boxes_of(self, page: _Page, names: List[str]) -> List[Tuple[float, float, float, float]]:
        return [(*page.corner(name), *page.size(name)) for name in names if page.geometry(name) is not None]

    def _left_out(self, name: str) -> str:
        """Why the cell called name, one only the file holds, is not put back on the page; empty when it is. A card the
        read took off that a person drew stays: a render deletes only what a render drew."""
        if name in self._taken_off and not is_drawn_by_a_person(name):
            return self._second_cards.why_taken_off(name)
        if is_drawn_by_a_person(name) or self._joins_cells_that_stay(name):
            return ""
        if again := self._rejoined.drawn_again_as(name):
            return f"drawn again as {again}"
        if _words_of(self._by_name[name]) or self._keeps_names:
            return ""
        return "with no words, on a page whose cells the render named anew"

    @cached_property
    def _second_cards(self) -> SecondCards:
        """The cards of the page with their words and where each stands, held and drawn, to tell a second card of a story
        the render takes off."""
        held = {name: _words_of(cell) for name, cell in self._by_name.items()}
        drawn = {name: _words_of(cell) for name, cell in self._drawn.cells.items()}
        return SecondCards(held, drawn, self._taken_off, self._placed_on(self._held, held), self._placed_on(self._drawn, drawn))

    def _placed_on(self, page: _Page, names: Dict[str, str]) -> Dict[str, Tuple[float, float, float, float]]:
        return {name: (*page.corner(name), *page.size(name)) for name in names if page.geometry(name) is not None}

    def _joins_cells_that_stay(self, name: str) -> bool:
        """Whether the cell called name is an arrow between two cells that stay on the page under their own names, with no
        arrow of the render's between them: the render names neither anew, so it did not draw the arrow again."""
        arrow = self._held.cell(name)
        ends = [arrow.get(side) or "" for side in _ENDS] if arrow is not None and arrow.get("edge") == "1" else []
        stay = [end in self._drawn.cells or (self._held.holds_vertex(end) and not self._left_out(end)) for end in ends]
        return len(stay) == len(_ENDS) and all(stay) and tuple(ends) not in self._arrows_drawn

    @cached_property
    def _arrows_drawn(self) -> set[Tuple[str, str]]:
        """The two ends of each arrow the render draws on the page."""
        cells = [_cell_in(cell) for cell in self._drawn.cells.values()]
        return {(cell.get("source") or "", cell.get("target") or "") for cell in cells if cell is not None and cell.get("edge") == "1"}

    def _keep_places(self) -> None:
        """Every cell both draw back where the file had it on the page; a new container round the cards it holds that
        the file placed. Containers go first, so each card is measured from where its container now stands."""
        placed = {name: self._held_box(name) for name in self._by_name if name in self._drawn.cells and self._drawn.geometry(name) is not None and self._held.geometry(self._by_name[name].get("id")) is not None}
        for name in sorted(self._drawn.cells, key=self._drawn.depth):
            if name in placed:
                self.moved |= self._drawn.place(name, *placed[name])
            elif self._drawn.geometry(name) is not None and (round_box := self._round(name, placed)) is not None:
                self.moved |= self._drawn.place(name, *round_box)
                self._drawn.to_back(name)

    def _held_box(self, name: str) -> Tuple[Tuple[float, float], Tuple[float, float]]:
        """Where the file placed the cell the render calls name, on the page, and its size: the person's when larger."""
        held_id = self._by_name[name].get("id")
        size = tuple(max(had, drew) for had, drew in zip(self._held.size(held_id), self._drawn.size(name)))
        return self._held.corner(held_id), size

    def _round(self, name: str, placed: Dict[str, tuple]) -> Optional[Tuple[Tuple[float, float], Tuple[float, float]]]:
        """The box of a container the file does not hold, round the cards in it the file placed, with the room the
        render leaves between its edges and its cards; none for a cell that holds no card the file placed."""
        inside = [child for child in placed if self._drawn.parent_of(child) == name]
        if not inside:
            return None
        drawn = [(self._drawn.geometry(child), self._drawn.size(child)) for child in inside]
        width, height = self._drawn.size(name)
        before = (min(float(geometry.get("x") or 0) for geometry, _size in drawn), min(float(geometry.get("y") or 0) for geometry, _size in drawn))
        after = (width - max(float(geometry.get("x") or 0) + size[0] for geometry, size in drawn), height - max(float(geometry.get("y") or 0) + size[1] for geometry, size in drawn))
        left = min(placed[child][0][0] for child in inside)
        top = min(placed[child][0][1] for child in inside)
        right = max(placed[child][0][0] + placed[child][1][0] for child in inside)
        bottom = max(placed[child][0][1] + placed[child][1][1] for child in inside)
        return (left - before[0], top - before[1]), (right - left + before[0] + after[0], bottom - top + before[1] + after[1])


class KeptDrawing:
    """A draw.io drawing rendered onto the drawing a file already holds, with what only the file held put back, page by
    page, and what it left out named."""

    def __init__(self, existing: str, rendered: str, layout_kept: bool = False, taken_off: Collection[str] = ()) -> None:
        self._rendered = rendered
        self._before = ET.fromstring(existing)
        self._after = ET.fromstring(rendered)
        self._layout_kept = layout_kept
        self._taken_off = taken_off

    def reshaped(self) -> Reshaped:
        drawn = [_Page(diagram) for diagram in self._after.iter("diagram")]
        held = [_Page(diagram) for diagram in self._held_pages()]
        onto_of = self._drawings_of(held, drawn)
        kept: List[str] = []
        dropped: List[str] = []
        moved = False
        for index, page in enumerate(held):
            onto = onto_of.get(index)
            if onto is None:
                kept += [f"{name} '{_words_of(cell)}'" for name, cell in page.cells.items()]
                continue
            keeping = _PageKept(page, onto, self._layout_kept, self._taken_off)
            keeping.keep()
            kept += keeping.kept
            dropped += keeping.dropped
            moved |= keeping.moved
        own = len(onto_of) < len(held)
        if not kept and not dropped and not moved and not own:
            return Reshaped(self._rendered, [], [])
        self._put_back_own_pages(held, onto_of)
        added = self._drawn_new(held, drawn) if kept else []
        return Reshaped(ET.tostring(self._after, encoding="unicode"), kept, added, dropped=dropped)

    def _drawings_of(self, held: List[_Page], drawn: List[_Page]) -> Dict[int, _Page]:
        """The page of the render that draws each page of the file, by the page's place in the file: each render page
        draws one page of the file at most, the page with its id first, then a page it draws more than half the cards
        of. A page the render draws none of is a page of a person's own, or one an earlier render left beside it, as
        tools-model.drawio kept a "CleanEngineering Model" page in front of its "tools" page: matched to the render's page
        too, it was folded into it, its places winning over the module page's (card 738d3fbb5159)."""
        onto_of: Dict[int, _Page] = {}
        for index, page in enumerate(held):
            same = next((each for each in drawn if page.id and each.id == page.id), None)
            if same is not None:
                onto_of[index] = same
        for index, page in enumerate(held):
            if index in onto_of:
                continue
            taken = [id(each) for each in onto_of.values()]
            mostly = next((each for each in drawn if id(each) not in taken and page.mostly_drawn_by(each)), None)
            if mostly is not None:
                onto_of[index] = mostly
        return onto_of

    def _put_back_own_pages(self, held: List[_Page], onto_of: Dict[int, _Page]) -> None:
        """Put each page of the file the render draws none of back as it was, where the file had it: before the render's
        page of the next page of the file the render draws, or after every page of the render when none comes after it."""
        pages = list(self._after)
        for index, page in enumerate(held):
            if index in onto_of:
                continue
            after = next((onto_of[later].diagram for later in range(index + 1, len(held)) if later in onto_of), None)
            own = copy.deepcopy(page.diagram)
            if after is not None and after in pages:
                self._after.insert(list(self._after).index(after), own)
            else:
                self._after.append(own)

    def _held_pages(self) -> List[ET.Element]:
        """The file's pages; a bare graph model read as one page."""
        if self._before.tag != "mxGraphModel":
            return self._before.findall("diagram")
        page = ET.Element("diagram", attrib={"name": "Page-1", "id": "page-1"})
        page.append(self._before)
        return [page]

    def _drawn_new(self, held: List[_Page], drawn: List[_Page]) -> List[str]:
        """Each cell the render drew whose words no cell of the file says, by its id and words: what may have replaced
        a cell kept."""
        before = {_words_of(cell) for page in held for cell in page.cells.values()}
        return [f"{name} '{_words_of(cell)}'" for page in drawn for name, cell in page.cells.items() if _words_of(cell) and _words_of(cell) not in before]
