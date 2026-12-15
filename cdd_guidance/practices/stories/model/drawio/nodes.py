"""DrawIO format story nodes - all seven StoryNode subtypes plus I/O.

Two views:
- story-map  render(canonical)            - Epic -> Epic -> Story grid
- thin-slice DrawIOStoryMap.save_thin_slice / load_thin_slice - increment rows across epic columns
"""

from __future__ import annotations

import itertools
import math
import re
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, NamedTuple, Optional, Set, Tuple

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
    CardSpacing,
    ThinSliceLayout,
    ThinSliceSurface,
    drawn_shape,
)
from cdd_guidance.practices.stories.model.markdown.links import StoryMapLinks
from harness.guidance.link_target import LinkTarget
from cdd_guidance.practices.stories.model.story_map import Epic, Story, StoryMap, StoryType
from harness.annotations.name import Name
from harness.graph.drawn_ids import DrawnPaths
from harness.drawio import DrawioCell, DrawioFile, DrawioPage, KeepsDocumentInDrawing, UnreadableDrawio
from harness.guidance.practice_formats import PartDrawnWhole, Written
from harness.guidance.rewritten_lines import RewrittenLines
from harness.whiteboard import Box

# A sub-epic's estimate is never drawn narrower than this, however little room its bar leaves.
_ESTIMATE_MIN_WIDTH = 80
# An epic's estimate is never drawn wider than this, however wide the epic.
_EPIC_ESTIMATE_MAX_WIDTH = 160
# A thin slice's header and lane label stop this far short of the next column, so neighbours do not touch.
_HEADER_INSET = 4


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
    estimate_gap = 15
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
    def bar_width(self) -> int:
        return self.width - self.tighten * 2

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
        drawn = [DrawIOStoryMap.Vertex.make(
            self.cell_id, self.name, self.x, self.y, self.bar_width, self.bar_height, self.style,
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
            yield f"{self.cell_id}/{'estimate' if isinstance(self.parent, Epic) else 'epic-estimate'}"
        for story in self.stories:
            yield from story.cells_taken_off(self.cell_id)
        for child in self.epics:
            yield from child.cells_taken_off()

    def _estimate_cell(self) -> "DrawIOStoryMap.Vertex":
        """A sub-epic's estimate, written on its story line after its last story."""
        estimate = self.estimate.strip()
        label = estimate if estimate.startswith("*") else f"* {estimate}"
        if self.stories:
            last_story_x = self.x + self.tighten + (len(self.stories) - 1) * DiagramStory.pitch
            estimate_x = last_story_x + DiagramStory.size + self.estimate_gap
        else:
            estimate_x = self.x + self.tighten
        return DrawIOStoryMap.Vertex.make(
            f"{self.cell_id}/estimate", label, estimate_x, self._story_line_y(),
            max(self.bar_width - (estimate_x - self.x) - self.tighten, _ESTIMATE_MIN_WIDTH),
            DiagramStory.size, self.estimate_style,
        )

    def _epic_cells(self) -> List["DrawIOStoryMap.Vertex"]:
        drawn = [DrawIOStoryMap.Vertex.make(
            self.cell_id, self.name, self.x, self.y, self.width, self.height, self.style,
        ).linked(self)]
        for story in self.stories:
            drawn.extend(story.cells(self.cell_id))
        estimate = (self.estimate or "").strip()
        if estimate:
            label = self.columns.estimate_label()
            drawn.append(DrawIOStoryMap.Vertex.make(
                f"{self.cell_id}/epic-estimate", label, self.x, self.estimate_row_y,
                min(_EPIC_ESTIMATE_MAX_WIDTH, self.width), self.estimate_height, self.epic_estimate_style,
            ))
        for child in self.epics:
            drawn.extend(child.cells())
        return drawn


# -- Root node + I/O -----------------------------------------------------------

class _PlacedCell(DiagramStoryCell):
    """One vertex of a story map diagram as it sits on screen: its role from the style, its bar depth, and its box."""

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
    def estimate(self) -> str:
        """The estimate the cell's text says, without its markup and the `*` it is written after."""
        plain = re.sub(r"<[^>]+>", "", self.text)
        return plain.strip().removeprefix("*").strip()

    @property
    def is_outline_estimate(self) -> bool:
        """A text cell a shaping outline writes an epic's estimate in: one that says approx, or starts with `*`."""
        return self.role == "text" and bool(self.estimate) and ("approx" in self.estimate.lower() or self.text.strip().startswith("*"))

    def estimate_owner(self, owners: List["_PlacedCell"]) -> Optional["_PlacedCell"]:
        """The epic or sub-epic among owners whose estimate this cell is; none for a cell that is no estimate."""
        epics = [owner for owner in owners if owner.depth < 0]
        if self.is_outline_estimate:
            return self.beneath(epics)
        if self.role == "estimate":
            return self.beneath(epics if self.is_epic_estimate else owners, across=self.x)
        return None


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

    def without(self, epics: Set[str]) -> "_KeptPlaces":
        """These places but those of every cell drawn under one of epics, the cell ids of top epics, which are laid
        out afresh."""
        kept = _KeptPlaces()
        kept._places = self._places
        kept._dropped = set(epics)
        return kept

    # The top epics whose cells are laid out afresh, by their cell id now.
    _dropped: Set[str] = frozenset()

    def box_of(self, cell_id: str) -> Optional[Box]:
        """The box the cell named cell_id stood in; none for a cell the drawing did not hold."""
        kept = self._places.get(cell_id)
        if kept is None:
            return None
        return Box(*(_measure(kept.get(side, 0)) for side in ("x", "y", "width", "height")))

    def holds(self, cell_id: str) -> bool:
        """Whether the drawing held the cell named cell_id."""
        return cell_id in self._places

    def thin_slice_cards(self) -> Dict[str, Box]:
        """The box of every story card a thin slice drawing held, in any lane, by its cell id."""
        return {name: self.box_of(name) for name in self._places if _is_thin_slice_card(name)}

    def place(self, vertex: "DrawIOStoryMap.Vertex") -> None:
        """Put vertex where its cell stood before, at the size it had, found by its cell id, the path of names of the
        node it draws: a rename or move made through the Stories tools rewrites the drawing's cell ids with the node's
        new path (*LinksFollowed*), so the card keeps its place; a cell new to the map stays where it was laid out.
        An epic or sub-epic that has grown since is drawn as wide as it is laid out now, so it still covers every story
        it holds."""
        if str(vertex.cell_id).split("/")[0] in self._dropped:
            return
        kept = self._places.get(str(vertex.cell_id))
        if kept is None:
            return
        vertex.x = kept.get("x", vertex.x)
        vertex.y = kept.get("y", vertex.y)
        vertex.height = kept.get("height", vertex.height)
        kept_width = kept.get("width", vertex.width)
        if not (isinstance(vertex.node, Epic) and float(kept_width) < float(vertex.width)):
            vertex.width = kept_width


class DrawIOStoryMap(KeepsDocumentInDrawing, DiagramStoryMap):
    # Its story map (*_KeptPlaces*) and thin slice (*_ThinSlicePlaces*) place the cells of the drawing they are drawn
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
        for cell_id in (cell_id for epic in drawn.drawn_epics for cell_id in epic.cells_taken_off() if drawn.kept_places.holds(cell_id)):
            RewrittenLines.note(cell_id)
        return drawn.save()

    # Where the cells of the drawing this one replaces stood; none while the map is drawn afresh.
    kept_places: Optional[_KeptPlaces] = None

    def save(self) -> str:
        """Draw this story map; each cell links where the links of the folder it was placed in say, and stands where
        the drawing it replaces had it, while the drawing still reads back as this map. A drawing is read by where its
        cards sit, so a card kept where it stood when the map held it under another sub-epic, in another order, or
        below another actor would read back as that older map (quill-04): each top epic the kept places would read
        back otherwise is laid out afresh, and the whole map is when that still reads back otherwise."""
        drawn = self._drawn_with(self.kept_places)
        if self.kept_places is None:
            return drawn
        misread = self._epics_read_otherwise(drawn)
        if not misread:
            return drawn
        drawn = self._drawn_with(self.kept_places.without(misread))
        if not self._epics_read_otherwise(drawn):
            return drawn
        if self.alone:
            raise PartDrawnWhole(f"the epic at {self.alone} reads back otherwise once laid out afresh")
        return self._drawn_with(None)

    def _drawn_with(self, kept: Optional[_KeptPlaces]) -> str:
        """This story map drawn with each cell where kept places it; laid out afresh with none."""
        vertices = [vertex for epic in self.drawn_epics for vertex in epic.cells()]
        drawing = DrawioFile()
        page = drawing.add_page("Story Map", "story-map")
        for vertex in vertices:
            if self.links is not None:
                vertex.take_links(self.links)
            if kept is not None:
                kept.place(vertex)
            vertex.draw_on(page)
        return drawing.save()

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
        owners = story_map.place_cells(cells)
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
        return _ThinSliceDrawing(self, DrawioFile(), self.kept_places or _KeptPlaces()).text()

    def render_thin_slice(self, written: Written = Written()) -> str:
        """This map's increments drawn as its thin slice over the drawing written holds: each lane, card and bar stands
        where that drawing had it, so the layout a person gave the thin slice stays."""
        self.kept_places = _KeptPlaces.from_text(written.previous or None)
        return self.save_thin_slice()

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


class _ColumnAt(NamedTuple):
    """Where a thin slice's column is laid out: its index among the layout's columns, where it starts, and how wide the
    layout makes it."""

    index: int
    x: float
    width: float


class _ThinSlicePlaces:
    """Where each header, lane and story card of a thin slice is drawn, over the thin slice drawing it replaces. The
    headers always follow the layout, column after column left to right, so a header the drawing held where the map no
    longer puts it never overlaps another or stretches past its stories. A lane the drawing held keeps its height and
    stands where it stood, moved down only as far as the header rows above it need, and is as wide as the columns. A
    card the drawing held inside its column and lane keeps its place in them, since a person may have stacked the cards
    of a lane made taller by hand, so long as it still stands inside its column as laid out now; any other card takes
    the first free place in its column in its lane. With no drawing before it, this is the layout's own: one row of
    cards in each lane, each column as wide as its fullest lane."""

    def __init__(self, layout: ThinSliceLayout, kept: _KeptPlaces, lane_top: float) -> None:
        self._layout = layout
        self._kept = kept
        self._pitch = DiagramStory.size + DrawIOIncrement.card_gap
        self._counted: Dict[str, Dict[str, int]] = {}
        self._kept_lanes: List[Optional[Box]] = [kept.box_of(f"inc-lane/{lane.increment.slug}/bg") for lane in layout.lanes]
        self.lanes: List[Box] = self._laid_lanes(lane_top)
        self._named = [self._named_cards(column) for column in range(len(layout.columns))]
        drawn = {cell_id for named in self._named for _, cell_id, _ in named}
        # Every place a card stands in: the drawing's cards that are not drawn again, which the save puts back where
        # they stood, and each card placed since.
        self._taken = _TakenPlaces(self._pitch, [box for name, box in kept.thin_slice_cards().items() if name not in drawn])
        self.cards: List[List[Tuple[str, Story, Box]]] = [[] for _ in layout.lanes]
        self.columns: List[Box] = self._laid_columns()

    @property
    def right(self) -> float:
        """Where the last column ends."""
        return max((column.x + column.w for column in self.columns), default=DiagramEpic.left_margin)

    def header(self, columns: List[ThinSliceColumn], y: float) -> Box:
        """The header over columns, at y: from the first one's start to the last one's end, short of the next."""
        boxes = [self.columns[self._layout.columns.index(column)] for column in columns]
        return Box(boxes[0].x, y, boxes[-1].x + boxes[-1].w - _HEADER_INSET - boxes[0].x, DiagramEpic.bar_height)

    def _laid_lanes(self, top: float) -> List[Box]:
        """Each lane's box: where the drawing had its background, at the height it had, else below the lane before
        it; never above the lane before it or the header rows. Every lane is drawn as wide as the columns."""
        lanes: List[Box] = []
        left = DiagramEpic.left_margin - DrawIOIncrement.label_width
        for kept in self._kept_lanes:
            box = Box(left, max(kept.y, top), 0, kept.h) if kept else Box(left, top, 0, DrawIOIncrement.lane_height)
            lanes.append(box)
            top = box.y + box.h + DrawIOIncrement.lane_gap
        return lanes

    def _named_cards(self, column: int) -> List[Tuple[int, str, Story]]:
        """Each card the lanes put in the column: its lane's index, its cell id, and its story."""
        return [(index, self._card_id(lane.increment.slug, story.slug), story)
                for index, lane in enumerate(self._layout.lanes) for story in lane.stories.get(column, [])]

    def _laid_columns(self) -> List[Box]:
        """Each column's box, left to right, each straight after the one before, as wide as the layout makes it or
        wider when the cards it holds need it."""
        columns: List[Box] = []
        x = DiagramEpic.left_margin
        for index, column in enumerate(self._layout.columns):
            width = max(column.width, self._placed_cards(_ColumnAt(index, x, column.width)) - x)
            columns.append(Box(x, DiagramEpic.nested_row_y, width, DiagramEpic.bar_height))
            x += width
        return columns

    def _placed_cards(self, at: _ColumnAt) -> float:
        """Place the cards the lanes put in the column where at lays it out: the drawing's own cards first, where they
        stood in their column and lane, then each other card in a free place; answer where the column must end to hold
        them."""
        named = self._named[at.index]
        kept = {cell_id: self._kept_card(cell_id, lane, at) for lane, cell_id, _ in named}
        placed = [(lane, cell_id, story, kept[cell_id]) for lane, cell_id, story in named if kept[cell_id] is not None]
        self._taken.extend(box for *_, box in placed)
        for lane, cell_id, story in named:
            if kept[cell_id] is None:
                placed.append((lane, cell_id, story, self._free_place(at, self.lanes[lane])))
                self._taken.append(placed[-1][3])
        for lane, cell_id, story, box in placed:
            self.cards[lane].append((cell_id, story, box))
        return max([at.x + at.width] + [box.x + box.w + DrawIOIncrement.card_gap for *_, box in placed])

    def _kept_card(self, cell_id: str, lane: int, at: _ColumnAt) -> Optional[Box]:
        """Where the card the drawing held as cell_id stands now: as far into its column, now where at lays it out, and
        its lane as it stood in the drawing's; none for a card the drawing did not hold, held outside its column or
        lane, or that would stand past the column's width now, which the layout sets and a card never stretches."""
        x, width = at.x, at.width
        card, start, before = self._kept.box_of(cell_id), self._kept_start(self._layout.columns[at.index]), self._kept_lanes[lane]
        if card is None or start is None or before is None:
            return None
        if not (start <= card.x and before.y <= card.y and card.y + card.h <= before.y + before.h):
            return None
        place = Box(x + card.x - start, self.lanes[lane].y + card.y - before.y, card.w, card.h)
        return place if place.x + place.w <= x + width and place.y + place.h <= self.lanes[lane].y + self.lanes[lane].h else None

    def _kept_start(self, column: ThinSliceColumn) -> Optional[float]:
        """Where the column started in the drawing: at its epic's header; none when the drawing held no header of that
        epic."""
        header = self._kept.box_of(column.node.cell_id)
        return None if header is None else header.x

    def _card_id(self, increment: str, story: str) -> str:
        """The id of a story's card in an increment's lane; a story the lane holds again takes the next number."""
        counted = self._counted.setdefault(increment, {})
        count = counted[story] = counted.get(story, 0) + 1
        return f"inc-lane/{increment}/{story}" + (f"-{count}" if count > 1 else "")

    def _free_place(self, at: _ColumnAt, lane: Box) -> Box:
        """The first place in the column where at lays it out, within lane, that no card stands in: along each row the
        lane is tall enough for, then on along its first row past the column's right edge, which the column then grows
        to."""
        top = lane.y + (DrawIOIncrement.lane_height - DiagramStory.size) // 2
        first = Box(at.x + DrawIOIncrement.card_gap, top, DiagramStory.size, DiagramStory.size)
        rows = max(1, int((lane.y + lane.h - top - DiagramStory.size) // self._pitch) + 1)
        across = max(1, int((at.width - DrawIOIncrement.card_gap - DiagramStory.size) // self._pitch) + 1)
        inside = (self._place(first, row, slot) for row in range(rows) for slot in range(across))
        beyond = (self._place(first, 0, slot) for slot in itertools.count(across))
        return next(place for place in itertools.chain(inside, beyond) if not self._taken.overlaps(place))

    def _place(self, first: Box, row: int, slot: int) -> Box:
        """The card place slot steps along row of the column whose first card place is first."""
        return Box(first.x + slot * self._pitch, first.y + row * self._pitch, first.w, first.h)



class _TakenPlaces:
    """The places cards stand in on a thin slice drawing, each kept in every square of a grid, pitch on a side, that it
    reaches, so a place is checked against the cards in its own squares rather than against every card drawn: on this
    repository's thin slice that check, asked for every free place tried, was asked about four million times a render
    (card 2f5349326f11)."""

    # A card reaching more squares than this, along either side, is checked against every place instead.
    _MOST_SQUARES = 64

    def __init__(self, pitch: float, cards: List[Box]) -> None:
        self._pitch = pitch
        self._squares: Dict[Tuple[int, int], List[Box]] = {}
        self._wide: List[Box] = []
        self.extend(cards)

    def append(self, card: Box) -> None:
        """Note card as standing where its box is."""
        columns, rows = self._reach(card.x, card.w), self._reach(card.y, card.h)
        if len(columns) > self._MOST_SQUARES or len(rows) > self._MOST_SQUARES:
            self._wide.append(card)
            return
        for column in columns:
            for row in rows:
                self._squares.setdefault((column, row), []).append(card)

    def extend(self, cards: Iterable[Box]) -> None:
        for card in cards:
            self.append(card)

    def overlaps(self, place: Box) -> bool:
        """Whether a card stands anywhere inside place, edges touching not counted."""
        near = [card for column in self._reach(place.x, place.w) for row in self._reach(place.y, place.h) for card in self._squares.get((column, row), ())]
        return any(_overlapping(place, card) for card in itertools.chain(near, self._wide))

    def _reach(self, start: float, length: float) -> range:
        """The squares along one side from start to start and length, whichever way length runs."""
        low, high = min(start, start + length), max(start, start + length)
        return range(math.floor(low / self._pitch), math.floor(high / self._pitch) + 1)


def _overlapping(place: Box, card: Box) -> bool:
    return place.x < card.x + card.w and card.x < place.x + place.w and place.y < card.y + card.h and card.y < place.y + place.h


class _ThinSliceDrawing(ThinSliceSurface):
    """The draw.io page a story map's thin slice is drawn on: its epics and sub-epics as column headers, a nested
    sub-epic one row lower for each level, and one lane per increment holding its stories under their epics' columns,
    each where *_ThinSlicePlaces* puts it."""

    def __init__(self, story_map: DrawIOStoryMap, drawing: DrawioFile, kept: _KeptPlaces) -> None:
        self.drawing = drawing
        self.page = drawing.add_page("Thin Slicing", "thin-slicing")
        self.layout = ThinSliceLayout(story_map, CardSpacing(DiagramStory.size + DrawIOIncrement.card_gap, DrawIOIncrement.card_gap, DiagramEpic.left_margin))
        self.places = _ThinSlicePlaces(self.layout, kept, self.layout.headers_bottom + DrawIOIncrement.header_gap)
        self.width = DrawIOIncrement.label_width + self.places.right - DiagramEpic.left_margin
        self._lanes_drawn = 0
        self._retired = {story.name for increment in story_map.increments for story in increment.retires}

    def _draw(self, vertex: "DrawIOStoryMap.Vertex") -> None:
        vertex.draw_on(self.page)

    def text(self) -> str:
        self.layout.draw_on(self)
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
        self._draw(DrawIOStoryMap.Vertex.make(f"inc-lane/{increment.slug}/bg", "", box.x, box.y, self.width, box.h, DrawIOIncrement.lane_style))
        self._draw(DrawIOStoryMap.Vertex.make(f"inc-lane/{increment.slug}", increment.name, box.x, box.y, DrawIOIncrement.label_width - _HEADER_INSET, box.h, DrawIOIncrement.label_style))
        for cell_id, story, card in self.places.cards[index]:
            style = DrawIOIncrement.retired_story_style if story.name in self._retired else DrawIOIncrement.story_style
            # A lane card draws its story, at the story's path (*DrawnPaths*), so a rename or removal finds it by path.
            DrawnPaths.drawn(cell_id, story.read_path, part="lane-card")
            self._draw(DrawIOStoryMap.Vertex.make(cell_id, story.name, card.x, card.y, card.w, card.h, style))
