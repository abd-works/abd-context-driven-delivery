"""DrawIO format story nodes - all seven StoryNode subtypes plus I/O.

Two views:
- story-map  render(canonical)            - Epic -> Epic -> Story grid
- thin-slice DrawIOStoryMap.save_thin_slice / load_thin_slice - increment rows across epic columns
"""

from __future__ import annotations

import copy
import re
from collections.abc import Collection
from html import unescape
from pathlib import Path
from xml.etree import ElementTree as ET
from typing import Dict, FrozenSet, Iterable, Iterator, List, Optional, Set, Tuple

from cdd_guidance.practices.stories.model.diagram_story_map import (
    DiagramEpic,
    DiagramIncrement,
    DiagramStory,
    DiagramStoryCell,
    DiagramStoryMap,
    LaidOutEpic,
    LaidOutStory,
    ThinSliceColumn,
    ThinSliceLane,
    BarsInColumns,
    CardSpacing,
    KeptSlice,
    ThinSliceLayout,
    ThinSliceSurface,
    drawn_shape,
)
from cdd_guidance.practices.stories.model.markdown.links import StoryMapLinks
from harness.guidance.link_target import LinkTarget
from cdd_guidance.practices.stories.model.story_map import Epic, Increment, Story, StoryMap
from cdd_guidance.practices.stories.model.story_map_places import HeldStoryMap, RoomMade, StoryMapDrawnAgain, WordsDrawn
from cdd_guidance.practices.stories.model.thin_slice_places import ThinSlicePlaces
from harness.annotations.name import Name
from harness.graph.drawn_ids import DrawnPaths
from harness.drawio import CellStyle, DrawioCell, DrawioFile, DrawioPage, KeepsDocumentInDrawing, UnreadableDrawio
from harness.guidance.kept_drawing import is_drawn_by_a_person
from harness.guidance.practice_formats import Written
from harness.guidance.rewritten_lines import RewrittenLines
from harness.whiteboard import Box

# A sub-epic's estimate is never drawn narrower than this, however little room its bar leaves.
_ESTIMATE_MIN_WIDTH = 80
# The size draw.io sets words in when a style says none, how much of it a letter takes across, and a line down.
_FONT_SIZE, _LETTER_WIDTH, _LINE_HEIGHT = 12, 0.6, 1.5
_LINE_BREAK, _TAG = re.compile(r"<(?:br|/?div|/?p)\b[^>]*>|\n", re.IGNORECASE), re.compile(r"<[^>]*>")
# An epic's estimate is never drawn wider than this, however wide the epic.
_EPIC_ESTIMATE_MAX_WIDTH = 160


class DrawIOIncrement(DiagramIncrement):
    width = 480
    lane_style = (
        "inc-lane;whiteSpace=wrap;html=1;overflow=hidden;"
        f"fillColor={DiagramIncrement.fill};strokeColor={DiagramIncrement.stroke};"
        "fontColor=#000000;fontSize=11;fontStyle=1;"
    )
    label_style = (
        "inc-lane-label;whiteSpace=wrap;html=1;overflow=hidden;"
        "fillColor=#e8e8e8;strokeColor=#666666;fontColor=#000000;fontSize=10;fontStyle=1;"
        "align=right;spacingRight=8;verticalAlign=middle;"
    )
    story_style = (
        "increment-story;whiteSpace=wrap;html=1;overflow=hidden;"
        f"fillColor={DiagramStory.fill};strokeColor={DiagramStory.stroke};"
        "fontColor=#000000;fontSize=8;"
    )

    # A story a later increment retires stands out in its lane, so the stories a change replaces show on the spine.
    retired_fill = "#f8cecc"
    retired_story_style = (
        "increment-story;whiteSpace=wrap;html=1;overflow=hidden;"
        f"fillColor={retired_fill};strokeColor=#b85450;"
        "fontColor=#000000;fontSize=8;"
    )

    # The first lane starts this far below the lowest epic or sub-epic header drawn above it.
    header_gap = 10
    # The gap between story cards in a thin slice's lane, and around them.
    card_gap = 6


class DrawIOStory(LaidOutStory):
    shaping_row_y = 275
    inset = 10
    actor_style = (
        "actor;whiteSpace=wrap;html=1;overflow=hidden;"
        f"fillColor={DiagramStory.actor_fill};strokeColor={DiagramStory.actor_stroke};"
        "fontColor=#000000;fontSize=7;"
    )
    style = (
        "story:{role};whiteSpace=wrap;html=1;overflow=hidden;aspect=fixed;"
        f"fillColor={DiagramStory.fill};strokeColor={DiagramStory.stroke};"
        "fontColor=#000000;fontSize=8;"
    )
    # A screen the story is shown on is a small cell under it; reading the map back passes over its role.
    screen_style = (
        "screen;whiteSpace=wrap;html=1;overflow=hidden;"
        "fillColor=#f5f5f5;strokeColor=#666666;fontColor=#333333;fontSize=6;"
    )
    screen_height = 16
    screen_gap = 4

    @property
    def cell_slug(self) -> str:
        parent = self.parent
        if not isinstance(parent, Epic):
            return self.slug
        seen = 0
        for story in parent.stories:
            if story is self:
                break
            if story.slug == self.slug:
                seen += 1
        return self.slug if seen == 0 else f"{self.slug}-{seen + 1}"

    def cells_taken_off(self, parent_id: str) -> Iterator[str]:
        """The id its actors' cell has while it points from any, when it points from none."""
        if not self.actors:
            yield f"{parent_id}/{self.cell_slug}/actor"

    @property
    def drawn_id(self) -> str:
        return f"{self.parent.cell_id}/{self.cell_slug}"

    @property
    def drawn_ids(self) -> List[str]:
        return [str(vertex.cell_id) for vertex in self.cells(self.parent.cell_id)]

    def reach_at(self, card: Box) -> Box:
        above = self.actor_height + self.actor_gap
        links = self.story_map.links
        screens = len(links.screen_files(self)) if links is not None else 0
        return Box(card.x, card.y - above, card.w, above + card.h + screens * (self.screen_height + self.screen_gap))

    def cells(self, parent_id: str) -> List["DrawIOStoryMap.Vertex"]:
        actor = self.actor
        cell_id = f"{parent_id}/{self.cell_slug}"
        drawn: List[DrawIOStoryMap.Vertex] = []
        if actor:
            drawn.append(DrawIOStoryMap.Vertex.make(
                f"{cell_id}/actor", actor, self.x,
                self.y - self.actor_height - self.actor_gap,
                self.size, self.actor_height, self.actor_style,
            ))
        drawn.append(DrawIOStoryMap.Vertex.make(
            cell_id, self.name, self.x, self.y, self.size, self.size,
            self.style.format(role=self.story_type.value),
        ).linked(self))
        return drawn + self._screen_cells(cell_id)

    def _screen_cells(self, cell_id: str) -> List["DrawIOStoryMap.Vertex"]:
        """One small cell under the story for each screen it is shown on whose prototype is a file, linked to that
        file, since the story's own cell links to its scenarios; none while its map is placed in no folder."""
        links = self.story_map.links
        if links is None:
            return []
        drawn: List[DrawIOStoryMap.Vertex] = []
        for order, (name, path) in enumerate(links.screen_files(self)):
            top = self.y + self.size + self.screen_gap + order * (self.screen_height + self.screen_gap)
            vertex = DrawIOStoryMap.Vertex.make(f"{cell_id}/screen/{Name(name).title_slug}", name, self.x, top, self.size, self.screen_height, self.screen_style)
            target = LinkTarget(path)
            vertex.link = links.written(target)
            vertex.code_link = links.code_link(target)
            drawn.append(vertex)
        return drawn


class DrawIOEpic(LaidOutEpic):
    story_class = DrawIOStory
    # A draw.io epic starts at the map's margin, its sub-epics after the stories it holds itself.
    first_x = DiagramEpic.left_margin
    epic_spacing = DiagramEpic.gap
    story_pitch = DrawIOStory.pitch
    shaping_row_y = 200
    estimate_gap = 5
    # Two story columns hold an estimate at its least width, with its gap (_ESTIMATE_MIN_WIDTH).
    estimate_columns = 2
    estimate_row_y = DiagramEpic.row_y - 20
    estimate_height = 40
    epic_estimate_style = "text;whiteSpace=wrap;html=1;"
    estimate_style = (
        "estimate;whiteSpace=wrap;html=1;overflow=hidden;"
        "fillColor=none;strokeColor=none;fontColor=#333333;fontSize=8;"
        "align=left;spacingLeft=4;"
    )

    @property
    def cell_id(self) -> str:
        parent = self.parent
        if isinstance(parent, DrawIOEpic):
            return f"{parent.cell_id}/{self.slug}"
        return self.slug

    @property
    def drawn_id(self) -> str:
        return self.cell_id

    @property
    def estimate_id(self) -> str:
        return f"{self.cell_id}/{'estimate' if isinstance(self.parent, Epic) else 'epic-estimate'}"

    @property
    def bar_width(self) -> int:
        return self.width - self.tighten * 2

    @property
    def laid_bar(self) -> Box:
        return Box(self.x, self.y, self.bar_width if isinstance(self.parent, Epic) else self.width, self.height)

    @property
    def style(self) -> str:
        if isinstance(self.parent, Epic):
            return (
                f"subepic:{self.depth};rounded=1;whiteSpace=wrap;html=1;overflow=hidden;"
                f"fillColor={self.nested_fill};strokeColor={self.nested_stroke};"
                "fontColor=#000000;fontSize=10;"
            )
        return (
            "epic;rounded=1;whiteSpace=wrap;html=1;overflow=hidden;"
            f"fillColor={DiagramEpic.fill};strokeColor={DiagramEpic.stroke};"
            "fontColor=#000000;fontSize=11;"
        )

    def cells(self) -> List["DrawIOStoryMap.Vertex"]:
        if not isinstance(self.parent, Epic):
            return self._epic_cells()
        drawn = [DrawIOStoryMap.Vertex.in_box(
            self.cell_id, self.name, self.bar_box, self.style,
        ).linked(self)]
        for story in self.stories:
            drawn.extend(story.cells(self.cell_id))
        for child in self.epics:
            drawn.extend(child.cells())
        if (self.estimate or "").strip():
            drawn.append(self._estimate_cell())
        return drawn

    def cells_taken_off(self) -> Iterator[str]:
        """The id of each cell an earlier render drew for a fact the epic, or an epic or a story under it, no longer has:
        an estimate, and a story's actors."""
        if not (self.estimate or "").strip():
            yield self.estimate_id
        for story in self.stories:
            yield from story.cells_taken_off(self.cell_id)
        for child in self.epics:
            yield from child.cells_taken_off()

    @property
    def estimate_box(self) -> Box:
        """Above its bar, or, for a sub-epic, on the story line after its last story and sub-epic."""
        if not isinstance(self.parent, Epic):
            return Box(self.x, self.estimate_row_y, min(_EPIC_ESTIMATE_MAX_WIDTH, self.width), self.estimate_height)
        filled = self.columns.filled()
        left = self.x + self.tighten + filled * self.story_pitch + (self.estimate_gap if filled else 0)
        return Box(left, self._story_line_y(), max(self.bar_width - (left - self.x) - self.tighten, _ESTIMATE_MIN_WIDTH), DiagramStory.size)

    def _estimate_cell(self) -> "DrawIOStoryMap.Vertex":
        style = self.estimate_style if isinstance(self.parent, Epic) else self.epic_estimate_style
        return DrawIOStoryMap.Vertex.in_box(self.estimate_id, self.columns.estimate_label(), self.placed_estimate or self.estimate_box, style)

    def _epic_cells(self) -> List["DrawIOStoryMap.Vertex"]:
        drawn = [DrawIOStoryMap.Vertex.in_box(
            self.cell_id, self.name, self.bar_box, self.style,
        ).linked(self)]
        for story in self.stories:
            drawn.extend(story.cells(self.cell_id))
        if (self.estimate or "").strip():
            drawn.append(self._estimate_cell())
        for child in self.epics:
            drawn.extend(child.cells())
        return drawn


# -- Root node + I/O -----------------------------------------------------------

class _PlacedCell(DiagramStoryCell):
    """One vertex of a story map diagram as it sits on screen: its role from the style, its bar depth, and its box."""

    DRAWN_ROLES = ("epic", "subepic", "story", "actor", "estimate")

    def __init__(self, cell: DrawioCell) -> None:
        super().__init__()
        style = cell.style
        self.style = style.text
        self.text = cell.label
        self.cell_id = cell.id
        self.role = style.role
        self.depth = int(style.role_detail) if self.role == "subepic" and style.role_detail else -1
        self.kind = style.role_detail if self.role == "story" else ""
        box = cell.box or Box(0, 0, 0, 0)
        self.x, self.y, self.width, self.height = box.x, box.y, box.w, box.h

    @property
    def is_epic_estimate(self) -> bool:
        return self.cell_id.endswith("/epic-estimate") or (self.cell_id.endswith("/estimate") and self.cell_id.count("/") == 1)

    @property
    def is_outline_estimate(self) -> bool:
        """A text cell a shaping outline writes an epic's estimate in: one that says approx, or starts with `*`."""
        return self.role == "text" and bool(self.estimate) and ("approx" in self.estimate.lower() or self.text.strip().startswith("*"))

    def estimate_owner(self, owners: BarsInColumns) -> Optional[DiagramStoryCell]:
        """The epic or sub-epic among owners whose estimate this cell is; none for a cell that is no estimate."""
        if self.role != "estimate" and not self.is_outline_estimate:
            return None
        if self.role == "estimate" and not self.is_epic_estimate:
            return self.owner_among(owners, across=self.x)
        epics = [owner for owner in owners.cells if owner.depth < 0]
        return self.beneath(epics, across=self.x if self.role == "estimate" else None)


def _is_thin_slice_card(cell_id: str) -> bool:
    """Whether cell_id names a story card in a thin slice's lane, `inc-lane/{increment}/{story}`, rather than a lane's
    background or label."""
    return cell_id.startswith("inc-lane/") and cell_id.count("/") == 2 and not cell_id.endswith("/bg")


def _measure(written: str | float) -> float | int:
    """A geometry value as the drawing wrote it, read as a number: whole numbers stay whole, so a cell drawn again is
    written as it was, `928` and not `928.0`."""
    value = float(written or 0)
    return int(value) if value.is_integer() else value


class _KeptPlaces:
    """Where each cell of a story map drawn before stands, by its cell id: the drawing a person may have moved cards on,
    which the next render keeps them where they put them."""

    def __init__(self) -> None:
        self._places: Dict[str, Dict[str, str]] = {}

    @classmethod
    def from_text(cls, drawio: Optional[str]) -> "_KeptPlaces":
        """The places a draw.io file holds; none for no file, or text that is no draw.io file."""
        kept = cls()
        if not drawio:
            return kept
        try:
            drawn = DrawioFile.from_text(drawio).whole
        except UnreadableDrawio:
            return kept
        kept._places = {cell.id: cell.geometry for cell in drawn.cells if cell.id and cell.geometry}
        return kept

    def without(self, cells: Collection[str]) -> "_KeptPlaces":
        """These places but those of cells, by their ids, which are placed anew."""
        kept = _KeptPlaces()
        kept._places = self._places
        kept._dropped = frozenset(cells)
        return kept

    def with_room(self, room: RoomMade) -> "_KeptPlaces":
        """These places once room is made on the drawing that held them."""
        kept = _KeptPlaces()
        kept._places = dict(self._places)
        for cell_id in room.changed & set(self._places):
            kept._places[cell_id] = geometry_with_room(self._places[cell_id], *room.of(cell_id))
        return kept

    # The ids of the cells placed anew.
    _dropped: frozenset[str] = frozenset()

    def box_of(self, cell_id: str) -> Optional[Box]:
        """The box the cell named cell_id stood in; none for a cell the drawing did not hold."""
        kept = self._places.get(cell_id)
        if kept is None:
            return None
        return Box(*(_measure(kept.get(side, 0)) for side in ("x", "y", "width", "height")))

    def holds(self, cell_id: str) -> bool:
        """Whether the drawing held the cell named cell_id."""
        return cell_id in self._places

    def keeps(self, cell_id: str) -> bool:
        """Whether the cell named cell_id stands where the drawing held it, rather than where it is laid out."""
        return self.holds(cell_id) and cell_id not in self._dropped

    def thin_slice(self) -> KeptSlice:
        """The headers, lanes and story cards a thin slice drawing held."""
        lanes = [name for name in self._places if name.startswith("inc-lane/")]
        return KeptSlice({name: self.box_of(name) for name in self._places}, lanes, [name for name in lanes if _is_thin_slice_card(name)])

    def place_all(self, vertices: List["DrawIOStoryMap.Vertex"]) -> None:
        """Put each of vertices where its cell stood before (``place``), and a cell new to the drawing that is drawn for
        a story, its actor or a screen, as far from where it is laid out as the story's card moved: an actor given to a
        story a person moved stood over the card laid out there, so the drawing read back with another story's actor and
        the whole map was laid out again (card c682c9808a5b)."""
        moved: Dict[str, Tuple[float, float]] = {}
        for vertex in vertices:
            laid = (float(vertex.x), float(vertex.y))
            self.place(vertex)
            if vertex.is_card:
                moved[str(vertex.cell_id)] = (float(vertex.x) - laid[0], float(vertex.y) - laid[1])
        for vertex in vertices:
            card = _card_drawn_for(str(vertex.cell_id))
            if card in moved and not self.keeps(str(vertex.cell_id)):
                vertex.x, vertex.y = float(vertex.x) + moved[card][0], float(vertex.y) + moved[card][1]

    def place(self, vertex: "DrawIOStoryMap.Vertex") -> None:
        """Put vertex where its cell stood before, at the size it had, found by its cell id, the path of names of the
        node it draws: a rename or move made through the Stories tools draws the
        node again under its new path, so the card keeps its place; a cell new to the map stays where it was laid out.
        An epic or sub-epic that has grown since is drawn as wide as it is laid out now, so it still covers every story
        it holds."""
        if not self.keeps(str(vertex.cell_id)):
            return
        kept = self._places[str(vertex.cell_id)]
        vertex.x = kept.get("x", vertex.x)
        vertex.y = kept.get("y", vertex.y)
        vertex.height = kept.get("height", vertex.height)
        kept_width = kept.get("width", vertex.width)
        if not (isinstance(vertex.node, Epic) and float(kept_width) < float(vertex.width)):
            vertex.width = kept_width


def _card_drawn_for(cell_id: str) -> str:
    """The id of the story card a cell is drawn for, its actor's or a screen's under it; empty for any other cell."""
    for marker in ("/actor", "/screen/"):
        if marker in cell_id:
            return cell_id.split(marker, 1)[0]
    return ""


def geometry_with_room(geometry: Dict[str, str], rightward: float, wider: float) -> Dict[str, str]:
    """A cell's mxGeometry fields once the cell moved rightward and grew wider."""
    changed = {"x": rightward, "width": wider}
    return {**geometry, **{side: str(_measure(float(geometry.get(side) or 0) + by)) for side, by in changed.items() if by}}


class _OwnCells:
    """The cells on the page of a drawing that holds its story map that are none of the map's, a person's and those an
    earlier render kept, each where the room made for new bars puts it, an arrow's bends and loose ends too. A render
    draws them itself when one of them moved or grew, since the save puts back as it stood each cell the render does not
    draw. One the save leaves out is left to it: a cell the render takes off, and an earlier render's card that the
    render draws again under another name."""

    def __init__(self, drawing: str, room: RoomMade, taken_off: FrozenSet[str]) -> None:
        self._page = story_map_page(DrawioFile.from_text(drawing))
        self._room = room
        self._taken_off = taken_off

    def draw_on(self, page: DrawioPage) -> bool:
        """Put each on page after the cells it has, in the order the drawing held them; none when none of them changed.
        Whether it put any."""
        drawn, held = {cell.id: cell.label for cell in page.cells}, {cell.id for cell in self._page.cells}
        again = {words for name, words in drawn.items() if words and name not in held}
        own = [cell for cell in self._page.cells if cell.id not in drawn and cell.id not in self._taken_off and (is_drawn_by_a_person(cell.id) or cell.label not in again)]
        moved = [self._moved(cell) for cell in own]
        if all(ET.tostring(now) == ET.tostring(cell.holder) for now, cell in zip(moved, own)):
            return False
        page.element.extend(moved)
        return True

    def _moved(self, cell: DrawioCell) -> ET.Element:
        element = copy.deepcopy(cell.holder)
        geometry = next(element.iter("mxGeometry"), None)
        if geometry is None:
            return element
        if cell.id in self._room.changed:
            geometry.attrib.update(geometry_with_room(dict(geometry.attrib), *self._room.of(cell.id)))
        # An arrow's bends and the ends it joins to no cell; an offset is measured from the arrow itself.
        for point in (point for point in geometry.iter("mxPoint") if cell.is_edge and point.get("as") != "offset"):
            across = float(point.get("x") or 0)
            now = self._room.point_at(across, cell.parent)
            if now != across:
                point.set("x", str(_measure(now)))
        return element


def _words_drawn(cell: DrawioCell) -> Optional[WordsDrawn]:
    """How draw.io sets the words of a cell a person drew: in its middle unless its style says its top or its bottom, and
    a container's at its top; none for a cell with no words, or whose words stand beside it."""
    style = cell.style
    lines = [unescape(_TAG.sub("", line)).strip() for line in _LINE_BREAK.split(cell.label)]
    lines = [line for line in lines if line]
    beside = style.value("verticalLabelPosition") in ("top", "bottom") or style.value("labelPosition") in ("left", "right")
    if not lines or beside:
        return None
    size = style.number("fontSize") or _FONT_SIZE
    return WordsDrawn(len(lines) * size * _LINE_HEIGHT, max(map(len, lines)) * size * _LETTER_WIDTH, (_words_set_at(style),))


def _cells_of_map(vertices: Dict[str, DrawioCell]) -> "Dict[str, _PlacedCell]":
    """Those of vertices that are drawn as a bar, a card, an actor or an estimate is, by their ids."""
    placed = {name: _PlacedCell(cell) for name, cell in vertices.items()}
    return {name: cell for name, cell in placed.items() if cell.role in _PlacedCell.DRAWN_ROLES}


def _words_of(cells: Iterable[DrawioCell]) -> Dict[str, WordsDrawn]:
    """How the words of each of cells that has some on it are set, by its id."""
    return {cell.id: said for cell in cells if (said := _words_drawn(cell)) is not None}


def _words_set_at(style: CellStyle) -> str:
    """Whether a cell of this style sets its words at its top, its middle or its bottom."""
    at = "top" if style.role == "swimlane" else style.value("verticalAlign")
    return at if at in ("top", "bottom") else "middle"


def story_map_page(drawing: DrawioFile) -> DrawioPage:
    """The page of drawing that holds its story map: the first with an epic on it; the whole of a drawing with none."""
    return next((page for page in drawing.pages if any(_PlacedCell(cell).role == "epic" for cell in page.cells if cell.is_vertex)), drawing.whole)


class DrawIOStoryMap(KeepsDocumentInDrawing, DiagramStoryMap):
    # Its story map (*_KeptPlaces*) and thin slice (*ThinSlicePlaces*) place the cells of the drawing they are drawn
    # over themselves.
    keeps_story_map_layout = True
    keeps_thin_slice_layout = True
    suffixes = (".drawio",)
    epic_class = DrawIOEpic
    increment_class = DrawIOIncrement
    """DrawIO story-map I/O. IS the format-typed tree root.

    parse reads a file into these nodes. save writes the nodes you edited.
    The thin-slice view is save_thin_slice and load_thin_slice, over this map's own increments.
    """

    class Vertex:
        def __init__(self) -> None:
            self.cell_id = ""
            self.label = ""
            self.x = 0
            self.y = 0
            self.width = 0
            self.height = 0
            self.style = ""
            self.link = ""
            self.entry = ""
            self.code_link: dict = {}
            self.node = None

        @classmethod
        def make(cls, cell_id, label, x, y, width, height, style) -> "DrawIOStoryMap.Vertex":
            vertex = cls()
            vertex.cell_id = cell_id
            vertex.label = label
            vertex.x = x
            vertex.y = y
            vertex.width = width
            vertex.height = height
            vertex.style = style
            return vertex

        @classmethod
        def in_box(cls, cell_id: str, label: str, box: Box, style: str) -> "DrawIOStoryMap.Vertex":
            return cls.make(cell_id, label, box.x, box.y, box.w, box.h, style)

        def linked(self, node) -> "DrawIOStoryMap.Vertex":
            """Draw this cell for *node*, so it can carry that node's links."""
            self.node = node
            return self

        def take_links(self, links: StoryMapLinks) -> None:
            """``link`` opens the story's own file when it has one, otherwise its ``story-map.md`` entry;
            ``entry`` keeps the story-map entry; ``code_link`` opens ``link`` in the draw.io editor of VS Code and
            Cursor, which does not follow ``link`` to a file."""
            if self.node is None:
                return
            self.entry = links.entry_for(self.node)
            target = links.target(self.node)
            self.link = links.written(target)
            self.code_link = links.code_link(target)

        def draw_on(self, page: DrawioPage) -> None:
            """This vertex as a cell of page; a linked one inside the UserObject that carries its links. A cell drawn
            for a node is said to draw it, at its path (*DrawnPaths*)."""
            if self.node is not None:
                DrawnPaths.drawn(str(self.cell_id), self.node.read_path)
            link = None
            if self.link:
                link = {"link": self.link, **({"entry": self.entry} if self.entry and self.entry != self.link else {}), **self.code_link}
            page.add(str(self.cell_id), self.label, self.style, Box(self.x, self.y, self.width, self.height), link)

        @property
        def is_card(self) -> bool:
            """Whether this is a story's card or a sub-epic's estimate, which stand side by side on the story line."""
            return isinstance(self.node, Story) or str(self.style).startswith("estimate;")

        @property
        def box(self) -> Box:
            return Box(*(_measure(side) for side in (self.x, self.y, self.width, self.height)))

    # -- Uniform Callable Surface ----------------------------------------------

    @property
    def has_outline_estimates(self) -> bool:
        return any(epic.columns.has_estimate() for epic in self.epics)

    @property
    def sub_epic_top(self) -> int:
        """A shaping outline drops its sub-epics lower, leaving room for the epic estimate above them."""
        return DrawIOEpic.shaping_row_y if self.has_outline_estimates else DrawIOEpic.nested_row_y

    @property
    def story_floor(self) -> int:
        return DrawIOStory.shaping_row_y if self.has_outline_estimates else DrawIOStory.row_y

    def draws_links_from(self, files: List[Path]) -> bool:
        """A drawing links each cell of a map, whichever story files it is drawn from."""
        return True

    def draws_links_of(self, model: StoryMap) -> bool:
        return True

    def render(self, canonical: StoryMap, written: Written = Written()) -> str:
        """Draw the story map. Written in a folder, each epic, sub-epic, and story cell links to its ``story-map.md``
        entry there, and a story to its own file when one exists. With no target file, the cell has no link. Each cell
        the previous drawing held stays where it stood there, so the cards a person moved stay put."""
        return self._drawn_from(canonical, written, "")

    def render_alone(self, canonical: StoryMap, path: str, written: Written = Written()) -> str:
        return self._drawn_from(canonical, written, path)

    def _drawn_from(self, canonical: StoryMap, written: Written, alone: str) -> str:
        """canonical drawn over the drawing written holds, only its epic at alone when alone names one."""
        drawn = self.copy_of(canonical)
        drawn.alone = alone
        if written.folder is not None:
            drawn.links = StoryMapLinks(written.folder)
        drawn.kept_places = _KeptPlaces.from_text(written.previous or None)
        # An actor or an estimate taken out leaves no cell to draw, and the save would put its old one back.
        drawn.taken_off = frozenset(cell_id for epic in drawn.drawn_epics for cell_id in epic.cells_taken_off() if drawn.kept_places.holds(cell_id))
        for cell_id in sorted(drawn.taken_off):
            RewrittenLines.note(cell_id)
        if not written.previous:
            return drawn.save()
        drawn.previous = str(written.previous)
        held = self.held_in(drawn.previous)
        return StoryMapDrawnAgain(drawn, held).text() if held.cells else drawn.save()

    @classmethod
    def held_in(cls, text: str) -> HeldStoryMap:
        """The story map the drawing text holds, as a render drawn over it finds it; an empty one for text that is no
        draw.io file. A cell of the person's put in a container is held where it stands on the page."""
        try:
            page = story_map_page(DrawioFile.from_text(text))
        except UnreadableDrawio:
            return HeldStoryMap({}, {}, lambda: cls.held_in(cls().save()))
        vertices = {cell.id: cell for cell in page.cells if cell.is_vertex and cell.box is not None}
        cells = _cells_of_map(vertices)
        words = _words_of(cell for name, cell in vertices.items() if name not in cells)
        containers = {name: cell.parent for name, cell in vertices.items() if name not in cells and cell.parent in vertices}
        boxes = {name: cell.box for name, cell in vertices.items()}
        for name in containers:
            holder = containers[name]
            while holder:
                boxes[name] = boxes[name].shifted(vertices[holder].box.x, vertices[holder].box.y)
                holder = containers.get(holder, "")
        return HeldStoryMap(cells, boxes, lambda: cls.held_in(cls().parse(text).save()), containers, words, any(cell.is_edge for cell in page.cells))

    # Where the cells of the drawing this one replaces stood; none while the map is drawn afresh.
    kept_places: Optional[_KeptPlaces] = None
    previous = ""
    """The drawing this one replaces, as it stood; empty while the map is drawn afresh."""
    taken_off: FrozenSet[str] = frozenset()
    """The cells of that drawing this one takes off, such as the actor of a story that has none now."""
    room: Optional[RoomMade] = None
    """The room made on that drawing for new bars; none while it stands as it was."""

    def take_room(self, room: Optional[RoomMade]) -> None:
        self.room = room

    def save(self) -> str:
        """Draw this story map, laid out with no drawing before it; each cell links where the links of the folder it was
        placed in say."""
        return self._drawn_with(None)[0]

    def drawn_keeping(self, fresh: Collection[str]) -> Tuple[str, List[Epic]]:
        kept = self.kept_places or _KeptPlaces()
        drawn, misplaced = self._drawn_with((kept.with_room(self.room) if self.room else kept).without(fresh))
        return drawn, [epic for epic in self.drawn_epics if epic.cell_id in misplaced]

    def element_ids(self, epics: List[Epic]) -> frozenset[str]:
        return frozenset(str(vertex.cell_id) for epic in epics for vertex in epic.cells())

    def _drawn_with(self, kept: Optional[_KeptPlaces]) -> Tuple[str, Set[str]]:
        """This story map drawn with each cell where kept places it, with the cell id of each top epic that has to be
        laid out afresh: one the drawing reads back otherwise, or one of whose new cards stands over another; laid out
        afresh with none."""
        drawing = DrawioFile()
        page = drawing.add_page("Story Map", "story-map")
        cards: Dict[str, Dict[str, Box]] = {}
        for epic in self.drawn_epics:
            cards[epic.cell_id] = {}
            vertices = epic.cells()
            if kept is not None:
                kept.place_all(vertices)
            for vertex in vertices:
                if self.links is not None:
                    vertex.take_links(self.links)
                if vertex.is_card:
                    cards[epic.cell_id][str(vertex.cell_id)] = vertex.box
                vertex.draw_on(page)
        drawn = drawing.save()
        misplaced = set() if kept is None else self._epics_read_otherwise(drawn) | self._epics_overlaid(cards, kept.keeps)
        # Put on the page once the map is read back from it, since a card the map no longer has is no story of it.
        if self.room is not None and _OwnCells(self.previous, self.room, self.taken_off).draw_on(page):
            drawn = drawing.save()
        return drawn, misplaced

    def _epics_read_otherwise(self, drawn: str) -> Set[str]:
        """The cell id of each top epic of this map that drawn reads back with other stories, sub-epics, order or
        actors; every top epic when drawn reads back with other top epics."""
        read, epics = DrawIOStoryMap().parse(drawn).epics, self.drawn_epics
        if [drawn_shape(epic) for epic in read] == [drawn_shape(epic) for epic in epics]:
            return set()
        if len(read) != len(epics):
            return {epic.cell_id for epic in epics}
        return {epic.cell_id for epic, back in zip(epics, read) if drawn_shape(epic) != drawn_shape(back)}

    def parse(self, text: str, file: str = "") -> "DrawIOStoryMap":
        """Read the story map by where its cells sit, not their order in the file: draw.io saves cells back to
        front, so bringing a cell forward or sending it back moves it in the file but not on screen."""
        cells = self._placed_cells(text)
        story_map = DrawIOStoryMap()
        owners = BarsInColumns(story_map.place_cells(cells))
        for cell in cells:
            owner = cell.estimate_owner(owners)
            if owner is not None and (cell.role == "estimate" or cell.estimate):
                owner.node.estimate = cell.estimate
        return story_map

    def _placed_cells(self, text: str) -> List[_PlacedCell]:
        """Each vertex a draw.io story map draws, as it sits on screen; a linked one read with its UserObject's id and
        words."""
        return [_PlacedCell(cell) for cell in DrawioFile.from_text(text).whole.cells if cell.is_vertex]

    # -- Thin-slice view -------------------------------------------------------

    def save_thin_slice(self) -> str:
        """This map's increments as a swim-lane grid: epic/sub-epic columns x increment rows.

        Row 1: Epic headers (same positions as story-map view).
        Row 2: Sub-epic headers.
        Rows 3+: One horizontal lane per increment; story cells placed in their
                 epic-column position within the lane.
        """
        return self._slice_over((self.kept_places or _KeptPlaces()).thin_slice()).text()

    def _slice_over(self, kept: KeptSlice) -> "_ThinSliceDrawing":
        return _ThinSliceDrawing(self, DrawioFile(), kept)

    def render_thin_slice(self, written: Written = Written()) -> str:
        """This map's increments drawn as its thin slice over the drawing written holds: each lane, card and bar stands
        where that drawing had it, so the layout a person gave the thin slice stays. A lane or card that drawing held and
        the increments no longer have is noted as taken off, so the save leaves it out."""
        self.kept_places = _KeptPlaces.from_text(written.previous or None)
        drawing = self._slice_over(self.kept_places.thin_slice())
        drawing.places.note_placed(lambda headed_as_held: headed_as_held(self.copy_of(self).load_thin_slice(str(written.previous)))._slice_over(_KeptPlaces().thin_slice()).places)
        return drawing.text()

    def load_thin_slice(self, text: str) -> "DrawIOStoryMap":
        """Read a thin-slicing.drawio document into this map's increments, each delivering the map's own stories
        that its lane names, and return this map."""
        names, lanes = self._lanes_in(DrawioFile.from_text(text).whole)
        self.increments.refill([
            DrawIOIncrement(names[slug], order, lanes[slug]) for order, slug in enumerate((slug for slug in lanes if slug in names), start=1)
        ])
        return self

    def _lanes_in(self, page: DrawioPage) -> Tuple[Dict[str, str], Dict[str, List[Story]]]:
        """Each lane's name and the map's stories it holds, by the increment slug its cells are named with. Cells are
        read in document order, so a lane's stories may come before its label."""
        lanes: Dict[str, List[Story]] = {}
        names: Dict[str, str] = {}
        for cell in (cell for cell in page.cells if cell.is_vertex and not cell.link):
            style = cell.style.text
            parts = cell.id.split("/", 2)
            if len(parts) < 2:
                continue
            if style.startswith("inc-lane-label;"):
                names[parts[1]] = cell.label.strip()
                lanes.setdefault(parts[1], [])
            elif style.startswith("increment-story;") and len(parts) >= 3:
                lanes.setdefault(parts[1], []).extend(self.descendants.stories_named([cell.label.strip()]))
        return names, lanes


class _ThinSliceDrawing(ThinSliceSurface):
    """The draw.io page a story map's thin slice is drawn on: its epics and sub-epics as column headers, a nested
    sub-epic one row lower for each level, and one lane per increment holding its stories under their epics' columns,
    each where *ThinSlicePlaces* puts it."""

    card_size = DiagramStory.size
    lanes_left = DiagramEpic.left_margin - DrawIOIncrement.label_width
    lane_height = DrawIOIncrement.lane_height
    lane_gap = DrawIOIncrement.lane_gap
    header_gap = DrawIOIncrement.header_gap
    header_inset = 4

    def __init__(self, story_map: DrawIOStoryMap, drawing: DrawioFile, kept: KeptSlice) -> None:
        self.drawing = drawing
        self.page = drawing.add_page("Thin Slicing", "thin-slicing")
        self.layout = ThinSliceLayout(story_map, CardSpacing(DiagramStory.size + DrawIOIncrement.card_gap, DrawIOIncrement.card_gap, DiagramEpic.left_margin))
        self.places = ThinSlicePlaces(self.layout, kept, self)
        self.width = DrawIOIncrement.label_width + self.places.right - DiagramEpic.left_margin
        self._kept = kept
        self._drawn: Set[str] = set()
        self._lanes_drawn = 0
        self._retired = {story.name for increment in story_map.increments for story in increment.retires}

    def header_cell(self, epic: Epic) -> str:
        return epic.cell_id

    def lane_cell(self, increment: Increment) -> str:
        return f"inc-lane/{increment.slug}/bg"

    def card_cell(self, increment: Increment, story: Story) -> str:
        return f"inc-lane/{increment.slug}/{story.slug}"

    def _draw(self, vertex: "DrawIOStoryMap.Vertex") -> None:
        self._drawn.add(str(vertex.cell_id))
        vertex.draw_on(self.page)

    def text(self) -> str:
        self.layout.draw_on(self)
        self._kept.note_taken_off(self._drawn)
        return self.drawing.save()

    def epic_header(self, epic: Epic, columns: List[ThinSliceColumn]) -> None:
        bar = self.places.header(columns, DiagramEpic.row_y)
        self._header_drawn(epic.slug, epic)
        self._draw(DrawIOStoryMap.Vertex.make(epic.slug, epic.name, bar.x, bar.y, bar.w, bar.h, epic.style))

    def sub_epic_header(self, sub: Epic, columns: List[ThinSliceColumn]) -> None:
        bar = self.places.header(columns, self.layout.header_y(sub.depth))
        self._header_drawn(sub.cell_id, sub)
        self._draw(DrawIOStoryMap.Vertex.make(sub.cell_id, sub.name, bar.x, bar.y, bar.w, bar.h, sub.style))

    def _header_drawn(self, cell_id: str, epic: Epic) -> None:
        """Say that the header cell cell_id draws epic, at its path (*DrawnPaths*), so a rename of the epic pairs the
        header the render before drew with the one the render after draws, and a removal finds it by path (card
        de297ab137fd)."""
        if epic.read_path:
            DrawnPaths.drawn(str(cell_id), epic.read_path, part="header")

    def lane(self, lane: ThinSliceLane, layout: ThinSliceLayout) -> None:
        """One increment's lane: its label at the left and its stories where the places put them."""
        index = self._lanes_drawn
        self._lanes_drawn += 1
        increment, box = lane.increment, self.places.lanes[index]
        background, label = self.lane_cell(increment), f"inc-lane/{increment.slug}"
        # A lane and its label draw the increment, and a lane card its story in it, each at its path (*DrawnPaths*), so a
        # rename of either keeps each card where a person put it, and a removal takes its cells off.
        DrawnPaths.drawn(background, increment.read_path, part="lane")
        DrawnPaths.drawn(label, increment.read_path, part="lane-label")
        self._draw(DrawIOStoryMap.Vertex.make(background, "", box.x, box.y, self.width, box.h, DrawIOIncrement.lane_style))
        self._draw(DrawIOStoryMap.Vertex.make(label, increment.name, box.x, box.y, DrawIOIncrement.label_width - self.header_inset, box.h, DrawIOIncrement.label_style))
        for cell_id, story, card in self.places.cards[index]:
            style = DrawIOIncrement.retired_story_style if story.name in self._retired else DrawIOIncrement.story_style
            DrawnPaths.drawn(cell_id, story.read_path, increment.read_path, part="lane-card")
            self._draw(DrawIOStoryMap.Vertex.make(cell_id, story.name, card.x, card.y, card.w, card.h, style))
