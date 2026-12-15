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
named as dropped, unless a person drew it in the draw.io editor, which gives its cells ids of a form of its own. A cell the render names as one it takes off (``taken_off``), by its exact id, such as the actor of a
story that has none now, is left out wherever the person put it, and named as dropped; a person's own cell that says the
same words has another id, and stays. Unless the render placed the file's cells itself (``layout_kept``), when each stays
where it put it.
"""

from __future__ import annotations

import copy
import re
import xml.etree.ElementTree as ET
from collections.abc import Collection
from typing import Dict, List, Optional, Tuple

from harness.guidance.practice_formats import Reshaped

# The two cells every draw.io page holds, which no one draws.
_PAGE_CELLS = frozenset({"0", "1"})
_LAYER = "1"
_SIDES = ("x", "y")
_SIZES = ("width", "height")
# The id the draw.io editor gives a cell a person draws: twenty random characters, then a number. A render's is a number
# or the words of what it draws. A person's cell with an id of a render's form cannot be told from an earlier render's,
# and is left out as one on purpose: kept, every old arrow of a class diagram, numbered by its render, would come back.
_EDITOR_ID = re.compile(r"[A-Za-z0-9_-]{20}-\d+")


def _words_of(cell: ET.Element) -> str:
    return cell.get("value") or cell.get("label") or ""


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

    def geometry(self, cell_id: str) -> Optional[ET.Element]:
        """The mxGeometry of the cell called cell_id, when it places a vertex on the page; none for an edge's, or a label's
        measured along its edge."""
        cell = self.cells.get(cell_id)
        held = cell if cell is None or cell.tag == "mxCell" else cell.find("mxCell")
        geometry = held.find("mxGeometry") if held is not None else None
        return None if geometry is None or geometry.get("relative") == "1" else geometry

    def parent_of(self, cell_id: str) -> str:
        cell = self.cells.get(cell_id)
        held = cell if cell is None or cell.tag == "mxCell" else cell.find("mxCell")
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

    def _is_vertex(self, cell: ET.Element) -> bool:
        held = cell if cell.tag == "mxCell" else cell.find("mxCell")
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

    def to_back(self, cell_id: str) -> None:
        """Draw the cell behind every other cell of the page."""
        cell = self.cells[cell_id]
        self.root.remove(cell)
        layer = next((index for index, each in enumerate(self.root) if each.get("id") == _LAYER), -1)
        self.root.insert(layer + 1, cell)


class _PageKept:
    """One page of the file kept on the page of the render that draws it."""

    def __init__(self, held: _Page, drawn: _Page, layout_kept: bool, taken_off: Collection[str]) -> None:
        self._held = held
        self._taken_off = taken_off
        self._drawn = drawn
        self._layout_kept = layout_kept
        self._by_name = dict(held.cells)
        # A cell drawn again under another name is one of the cells the file does not hold: a cell the file holds is
        # its own, never the redrawing of another that says the same words, such as one story's actor for another's.
        self._said = {_words_of(cell): name for name, cell in drawn.cells.items() if _words_of(cell) and name not in self._by_name}
        self._keeps_names = held.mostly_drawn_by(drawn)
        self.kept: List[str] = []
        self.dropped: List[str] = []
        self.moved = False

    def keep(self) -> None:
        """Put back each cell only the file holds, name each left out, and keep the place of each both draw."""
        for name, cell in self._by_name.items():
            if name in self._drawn.cells:
                continue
            words = _words_of(cell)
            own = _EDITOR_ID.fullmatch(name) is not None
            if name in self._taken_off:
                self.dropped.append(f"{name} '{words}', taken off by the render")
            elif not own and words and words in self._said:
                self.dropped.append(f"{cell.get('id')} '{words}', drawn again as {self._said[words]}")
            elif not own and not words and not self._keeps_names:
                self.dropped.append(f"{cell.get('id')} '', with no words, on a page whose cells the render named anew")
            else:
                self._drawn.root.append(copy.deepcopy(cell))
                self.kept.append(f"{cell.get('id')} '{words}'")
        if not self._layout_kept:
            self._keep_places()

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
