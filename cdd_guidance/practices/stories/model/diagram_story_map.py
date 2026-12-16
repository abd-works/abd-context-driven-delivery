"""Diagram epic and story. A nested epic is an epic whose parent is an epic."""

from __future__ import annotations

import math
import re
from collections.abc import Collection
from functools import cached_property
from typing import TYPE_CHECKING, Any, Callable, Dict, List, NamedTuple, Optional, Tuple

from cdd_guidance.practices.stories.model.story_map import Epic, Increment, Story, StoryMap, StoryType, actors_in
from cdd_guidance.practices.stories.model.taken_places import TakenPlaces
from harness.guidance.practice_formats import Written
from harness.guidance.rewritten_lines import RewrittenLines
from harness.whiteboard import Box

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_map_places import RoomMade


def drawn_shape(epic: Epic) -> tuple:
    """What a drawing shows of epic and reads back by where its cards sit: its name, whether it has an estimate, each
    story's name and actors in order, and each sub-epic's shape in order. A drawing whose kept places read back with another shape is laid out
    afresh where it differs, so a moved story is drawn where the map now puts it."""
    return (epic.name, bool((epic.estimate or "").strip()), [(story.name, list(story.actors)) for story in epic.stories], [drawn_shape(child) for child in epic.epics])


# A sub-epic with an estimate widens by a column for about this many characters of the estimate: wider for one that has
# stories or sub-epics beside it, as its estimate shares their columns.
_ESTIMATE_CHARACTERS_PER_COLUMN = 18
_ESTIMATE_CHARACTERS_PER_EXTRA_COLUMN = 22
_ESTIMATE_LEAD_CHARACTERS = 12
_ESTIMATE_EXTRA_LEAD_CHARACTERS = 15
_EMPTY_EPIC_COLUMNS = (2, 8)
_EXTRA_EPIC_COLUMNS = (1, 5)


class DiagramStoryNode:
    """Placement shared by a diagram epic, story, and increment."""

    first_x = 0
    """Where the first top-level epic starts: a format draws its epics from the map's margin."""
    epic_spacing = 0
    """The space a format leaves between two top-level epics."""
    story_pitch = 0
    """How far each story an epic holds itself pushes its sub-epics right; a format whose sub-epics sit after the
    epic's own stories gives its story pitch."""

    def _owning_map(self) -> Optional[StoryMap]:
        node = self.parent
        while node is not None and not isinstance(node, StoryMap):
            node = node.parent
        return node

    def _story_line_y(self) -> int:
        """Top of the story line on the diagram map this node is drawn on; on no map yet, the line of a map with no
        sub-epics."""
        story_map = self._owning_map()
        if isinstance(story_map, DiagramStoryMap):
            return story_map.story_y
        return DiagramStoryMap().story_y

    def _sub_epic_bar_y(self, depth: int) -> int:
        """Top of this node's sub-epic bar at *depth* on the map it is drawn on."""
        story_map = self._owning_map()
        if isinstance(story_map, DiagramStoryMap):
            return story_map.sub_epic_y(depth)
        return DiagramStoryMap().sub_epic_y(depth)

    @property
    def width(self) -> int:
        if isinstance(self, Story):
            return self.pitch
        if not isinstance(self, Epic):
            return 0
        if isinstance(self.parent, Epic):
            return DiagramStoryMap.base_width * max(self.columns.diagram_span(), 1)
        return DiagramStoryMap.base_width * self.columns.span()

    @property
    def height(self) -> int:
        if isinstance(self, Story):
            return self.size
        if isinstance(self, Epic):
            return DiagramStoryMap.row_height
        return 0

    @property
    def y(self) -> int:
        if isinstance(self, Story):
            story_map = self._owning_map()
            if story_map is None:
                return 0
            return story_map.actor_y + DiagramStoryMap.row_height
        if isinstance(self, Epic) and isinstance(self.parent, Epic):
            return (self.depth + 1) * DiagramStoryMap.row_height
        return 0

    @property
    def x(self) -> int:
        """A story sits at its epic's left edge. A sub-epic sits after the epic's own stories and the sub-epics before
        it; a top-level epic after the format's margin and the epics before it, each with the format's spacing."""
        parent = self.parent
        if isinstance(self, Story):
            return parent.x if isinstance(parent, Epic) else 0
        if isinstance(parent, Epic):
            return self._after(parent.epics, parent.x + len(parent.stories) * self.story_pitch, 0)
        if isinstance(parent, StoryMap):
            return self._after(parent.epics, self.first_x, self.epic_spacing)
        return self.first_x

    def _after(self, siblings: list, offset: int, spacing: int) -> int:
        """Where this node starts along siblings, from offset, each sibling before it taking its width and spacing."""
        for sibling in siblings:
            if sibling is self:
                return offset
            offset += sibling.width + spacing
        return offset


class DiagramStoryCell:
    """One story-map element as it sits on a drawn map: its role (``epic``, ``subepic``, ``story`` or ``actor``), its
    bar depth, its story kind, its words, and its box. Each diagram format reads its own elements into cells; the map
    places them by where they sit, not by their order in the file, because people restack elements on a drawing."""

    def __init__(self) -> None:
        self.role = ""
        self.depth = -1
        self.kind = ""
        self.text = ""
        # The id a format gave the cell when it drew it: the ids of the bars over it, then its own, joined by "/".
        self.cell_id = ""
        # The actor a story cell names on itself, for a format that writes it on the card rather than in a cell above.
        self.actor = ""
        self.x = self.y = self.width = self.height = 0.0
        self.node: Optional[Epic] = None

    @property
    def center(self) -> float:
        return self.x + self.width / 2

    @property
    def story_type(self) -> StoryType:
        return StoryType.from_mark(self.kind or None)

    @property
    def box(self) -> Box:
        return Box(self.x, self.y, self.width, self.height)

    def spans(self, across: float) -> bool:
        return self.x <= across < self.x + self.width

    def beneath(self, bars: List["DiagramStoryCell"], across: Optional[float] = None) -> Optional["DiagramStoryCell"]:
        """The deepest bar spanning this cell's center, or ``across`` when given; the bar whose edge is nearest, the
        deepest of those, when the cell was dragged past every bar's edge."""
        where = self.center if across is None else across
        spanning = [bar for bar in bars if bar.spans(where)]
        if spanning:
            return max(spanning, key=lambda bar: bar.depth)
        return min(bars, key=lambda bar: (max(bar.x - where, where - bar.x - bar.width), -bar.depth), default=None)

    @property
    def estimate(self) -> str:
        """The estimate the cell's words say, without its markup and the `*` it is written after."""
        return re.sub(r"<[^>]+>", "", self.text).strip().removeprefix("*").strip()

    def owner_among(self, bars: "BarsInColumns", across: Optional[float] = None) -> Optional["DiagramStoryCell"]:
        """The bar that holds this story or estimate, which sits at across when given, else at its center. The bar its
        id names holds it while it sits under that bar, under one of the bars over that bar, or under no bar at all, so
        a story drawn past its bar's edge stays where it was written. One a person dragged under another bar, and one
        whose id names no bar, goes by where it sits."""
        where = self.center if across is None else across
        named_id = self.cell_id.rpartition("/")[0]
        named, over = bars.named(named_id), bars.deepest_at(where)
        if named is not None and (over is None or over is named or named_id.startswith(f"{over.cell_id}/")):
            return named
        return over if over is not None else self.beneath(bars.cells, across=where)

    def estimate_owner(self, owners: "BarsInColumns") -> Optional["DiagramStoryCell"]:
        """The epic or sub-epic among owners whose estimate this cell is, by the bar its left edge stands under."""
        if self.kind == "epic":
            return self.beneath([owner for owner in owners.cells if owner.depth < 0], across=self.x)
        return self.owner_among(owners, across=self.x)


class _CellsInColumns:
    """Cells kept by the stretches of the drawing's width each spans, so the ones spanning a place are looked for among
    the few near it rather than among every cell: on this repository's story map, the story an actor names was looked for
    over every story, and the bar over each story over every bar (card 2f5349326f11)."""

    # How wide each stretch is, in the drawing's units.
    _STRETCH = 40.0
    # A cell spanning more stretches than this is looked at for every place instead.
    _MOST_STRETCHES = 256

    def __init__(self, cells: List[DiagramStoryCell]) -> None:
        self.cells = cells
        self._by_stretch: Dict[int, List[tuple]] = {}
        self._wide: List[tuple] = []
        for place, cell in enumerate(cells):
            self._kept(place, cell)

    def _kept(self, place: int, cell: DiagramStoryCell) -> None:
        if not (cell.width > 0 and math.isfinite(cell.x) and math.isfinite(cell.x + cell.width)):
            # A cell no place lies within, or one too far out to place, is looked at for every place.
            self._wide.append((place, cell))
            return
        first, last = math.floor(cell.x / self._STRETCH), math.floor((cell.x + cell.width) / self._STRETCH)
        if last - first > self._MOST_STRETCHES:
            self._wide.append((place, cell))
            return
        for stretch in range(first, last + 1):
            self._by_stretch.setdefault(stretch, []).append((place, cell))

    def spanning(self, across: float) -> List[tuple]:
        """Each cell spanning across, with its place in the order the cells were given."""
        near = self._by_stretch.get(math.floor(across / self._STRETCH), []) if math.isfinite(across) else list(enumerate(self.cells))
        return [(place, cell) for place, cell in [*near, *self._wide] if cell.spans(across)]


class _StoriesInColumns(_CellsInColumns):
    """The story cells of a drawing, which an actor is drawn above one of."""

    def below(self, actor: DiagramStoryCell) -> Optional[DiagramStoryCell]:
        """The story actor names: the nearest one beneath it in the same column, the first of them in the order the
        stories were given when several are as near."""
        column = [(story.y, place, story) for place, story in self.spanning(actor.center) if story.y > actor.y]
        return min(column, key=lambda each: (each[0], each[1]))[2] if column else None


class BarsInColumns(_CellsInColumns):
    """The epic and sub-epic bars of a drawing, which each story is held by one of."""

    def __init__(self, bars: List[DiagramStoryCell]) -> None:
        super().__init__(bars)
        self._by_id: Dict[str, DiagramStoryCell] = {}
        for bar in bars:
            self._by_id.setdefault(bar.cell_id, bar)

    def named(self, cell_id: str) -> Optional[DiagramStoryCell]:
        """The first bar with cell_id; none for an empty one."""
        return self._by_id.get(cell_id) if cell_id else None

    def deepest_at(self, across: float) -> Optional[DiagramStoryCell]:
        """The deepest bar spanning across, the first of them in the order the bars were given when several are as
        deep; none when none spans it."""
        over = self.spanning(across)
        return max(over, key=lambda each: (each[1].depth, -each[0]))[1] if over else None


class DiagramStory(Story, DiagramStoryNode):
    pitch = 60
    size = 50
    row_y = 345
    actor_height = size
    actor_gap = 4
    pad_below_sub_epic = 16
    fill = "#fff2cc"
    stroke = "#d6b656"
    actor_fill = "#dae8fc"
    actor_stroke = "#6c8ebf"


class DiagramEpic(Epic, DiagramStoryNode):
    story_class = DiagramStory
    row_y = 120
    nested_row_y = 195
    bar_height = 60
    content_inset = 10
    gap = 10
    left_margin = 20
    depth_gap = 8
    tighten = 5
    fill = "#e1d5e7"
    nested_fill = "#d5e8d4"
    stroke = "#9673a6"
    nested_stroke = "#82b366"
    estimate_columns = 1
    """The fewest story columns a sub-epic's estimate takes beside its stories and sub-epics: those whose width its
    format writes an estimate in."""

    @cached_property
    def columns(self) -> EpicColumns:
        """How many story columns the epic spans on the drawn map, and how deep its sub-epics nest."""
        return EpicColumns(self)


class LaidOutStory(DiagramStory):
    """A story card in a drawn map's story line: in its epic's column after the epic's inset, the stories before it in
    the epic each taking one pitch. Every drawn format places its stories this way, with its own pitch and padding."""

    column_pad = 0
    placed: Optional[Box] = None
    """Where the card goes on a drawing people laid out that does not hold it in its place (*StoryMapPlaces*); none where
    it is laid out."""

    @property
    def drawn_id(self) -> str:
        """The id the story's card has on a drawing of its format."""
        raise NotImplementedError(f"{type(self).__name__} must name its card")

    def draws_card(self, card_id: str) -> bool:
        """Whether card_id is the id its format draws this story's card with, where the story stands in the map: the
        story's own card, not a second card of it under another id."""
        return self.drawn_id == card_id

    @property
    def drawn_ids(self) -> List[str]:
        """The id of each element the story is drawn as: its card, its actor and its screens."""
        raise NotImplementedError(f"{type(self).__name__} must name what it is drawn as")

    def reach_at(self, card: Box) -> Box:
        """The room the story takes with its card at card: what its format draws above and below it too."""
        raise NotImplementedError(f"{type(self).__name__} must say the room it takes")

    @property
    def x(self) -> int:
        if self.placed is not None:
            return self.placed.x
        parent = self.parent
        if not isinstance(parent, Epic):
            return 0
        return parent.x + type(parent).tighten + self.column_pad + parent.stories.index(self) * self.pitch

    @property
    def y(self) -> int:
        return self.placed.y if self.placed is not None else self._story_line_y()


class LaidOutEpic(DiagramEpic):
    """An epic bar in a drawn map: as wide as the story columns it spans at its format's story pitch, a sub-epic one
    bar lower for each level it is nested. Every drawn format places its bars this way, with its own pitch."""

    placed_bar: Optional[Box] = None
    placed_estimate: Optional[Box] = None
    """Where its bar and its estimate go on a drawing people laid out (*StoryMapPlaces*); none where they are laid out."""

    @property
    def drawn_id(self) -> str:
        """The id the epic's bar has on a drawing of its format."""
        raise NotImplementedError(f"{type(self).__name__} must name its bar")

    @property
    def estimate_id(self) -> str:
        """The id the epic's estimate has on a drawing of its format."""
        raise NotImplementedError(f"{type(self).__name__} must name its estimate")

    @property
    def laid_bar(self) -> Box:
        """Where the epic's bar is laid out."""
        raise NotImplementedError(f"{type(self).__name__} must lay out its bar")

    @property
    def bar_box(self) -> Box:
        return self.placed_bar or self.laid_bar

    @property
    def estimate_box(self) -> Box:
        """Where the epic's estimate is laid out."""
        raise NotImplementedError(f"{type(self).__name__} must lay out its estimate")

    @property
    def width(self) -> int:
        if isinstance(self.parent, Epic):
            return max(self.columns.diagram_span(), 1) * self.story_pitch
        return self.columns.span() * self.story_pitch

    @property
    def height(self) -> int:
        return self.bar_height

    @property
    def y(self) -> int:
        if isinstance(self.parent, Epic):
            return self._sub_epic_bar_y(self.depth)
        return self.row_y

class DiagramIncrement(Increment, DiagramStoryNode):
    label_width = 160
    lane_height = 70
    lane_gap = 5
    fill = "#f5f5f5"
    stroke = "#666666"


class DiagramStoryMap(StoryMap):
    """Story map whose epics and stories are the diagram types."""

    base_width = 200
    row_height = 100
    epic_class = DiagramEpic
    # The path of the one epic at the top of the map a render draws alone, each of its cells placed where a render of
    # the whole map places it (``StoriesFormats.part_drawn_alone``); empty when the whole map is drawn.
    alone = ""

    def drawn_keeping(self, fresh: Collection[str]) -> Tuple[str, List[Epic]]:
        """This map drawn over the drawing it replaces, each element that held where it stood but those fresh names, with
        the top epics that has to place again: each it reads back otherwise, or one of whose new cards stands over
        another."""
        raise NotImplementedError(f"{type(self).__name__} must draw itself over a drawing")

    def take_room(self, room: Optional[RoomMade]) -> None:
        """Draw this map from now on as if the drawing it replaces had the room made on it: each element it held, a
        person's own too, where the room puts it; as that drawing stood with none."""
        raise NotImplementedError(f"{type(self).__name__} must draw itself over a drawing with room made on it")

    def element_ids(self, epics: List[Epic]) -> frozenset[str]:
        """The id of every element epics are drawn as."""
        raise NotImplementedError(f"{type(self).__name__} must name what epics are drawn as")

    @property
    def drawn_epics(self) -> List[Epic]:
        """The epics at the top of the map a render draws: the one drawn alone, else every one."""
        return [epic for epic in self.epics if epic.read_path == self.alone] if self.alone else list(self.epics)

    def render_alone(self, canonical: StoryMap, path: str, written: Written = Written()) -> str:
        """The epic at path, at the top of canonical, drawn alone over the drawing written holds: each cell placed where
        a render of the whole of canonical places it, and kept where the drawing had it while it reads back as that
        epic. One that still reads back otherwise once laid out afresh raises *PartDrawnWhole*, since the whole map is
        then laid out afresh. Each diagram format draws its own."""
        raise NotImplementedError(f"{type(self).__name__} must draw an epic alone")

    def place_cells(self, cells: List[DiagramStoryCell]) -> List[DiagramStoryCell]:
        """Read the epics and stories cells draw into this map by where they sit: epics left to right, each sub-epic
        under the shallower bar above it, each story under the bar its cell names or sits under (``owner_among``) with
        the actor just above it as its actor. Answers the cells that became epics and sub-epics, which a format places what else it draws under."""
        owners: List[DiagramStoryCell] = []
        for cell in sorted((c for c in cells if c.role == "epic"), key=lambda c: c.x):
            cell.node = self.epic_class(cell.text.strip(), len(self.epics) + 1)
            self.epics.append(cell.node)
            owners.append(cell)
        for cell in sorted((c for c in cells if c.role == "subepic"), key=lambda c: (c.depth, c.x)):
            owner = cell.beneath([o for o in owners if o.depth < cell.depth])
            if owner is not None:
                cell.node = self.epic_class(cell.text, len(owner.node.epics) + 1)
                owner.node.epics.append(cell.node)
                owners.append(cell)
        self._place_stories(cells, owners)
        for owner in owners:
            owner.node.columns.forget()
        return owners

    def _place_stories(self, cells: List[DiagramStoryCell], owners: List[DiagramStoryCell]) -> None:
        """Each story cell read as a story of the bar it belongs under. Two cards of one story under one bar are one
        story, since one path names one story: reading them as two made every save of the map draw one element id twice
        (card bc3891711224). Which card is the story's is told by its id (``_one_card_kept``)."""
        stories = sorted((c for c in cells if c.role == "story"), key=lambda c: (c.x, c.y))
        actors, bars = self._actors_of(stories, [cell for cell in cells if cell.role == "actor"]), BarsInColumns(owners)
        cards: Dict[int, DiagramStoryCell] = {}
        for cell in stories:
            owner = cell.owner_among(bars)
            if owner is None:
                continue
            story = self.story_class(cell.text, len(owner.node.stories) + 1, cell.story_type)
            actor = actors[id(cell)].text.strip() if id(cell) in actors else cell.actor
            if actor:
                story.actors = actors_in(actor)
            held = next((each for each in owner.node.stories if each.name == story.name), None)
            if held is None:
                owner.node.stories.append(story)
                cards[id(story)] = cell
                continue
            self._one_card_kept(owner.node.stories, held, story, cards, cell)

    def _one_card_kept(self, stories: List[Story], held: Story, other: Story, cards: Dict[int, DiagramStoryCell], card: DiagramStoryCell) -> None:
        """Keep, of held, the story stories holds already, and other, the same story read from card, the one read from
        the card whose id is the id its format draws that story with, never the one that sits first (review of card
        bc3891711224); held, while neither is. The card of the other is noted as taken off the drawing (*RewrittenLines*),
        so the render leaves it off and names it as dropped, and an edit made on it is not lost unseen."""
        place = stories.index(held)
        if not held.draws_card(cards[id(held)].cell_id):
            stories[place] = other
            if other.draws_card(card.cell_id):
                cards[id(other)] = card
                RewrittenLines.note(cards[id(held)].cell_id)
                return
            stories[place] = held
        RewrittenLines.note(card.cell_id)

    def _actors_of(self, stories: List[DiagramStoryCell], actors: List[DiagramStoryCell]) -> Dict[int, DiagramStoryCell]:
        """The actor cell of each story cell, by the story cell's id: the actor drawn for the story, whose id is the
        story's id and ``/actor``, while it sits above no other story or above its own, so a card dragged without its
        actor, or onto another card's actor, keeps its own; any other actor is the one just above the story."""
        found: Dict[int, DiagramStoryCell] = {}
        by_id = {story.cell_id: story for story in stories if story.cell_id}
        placed = []
        columns = _StoriesInColumns(stories)
        for actor in actors:
            below = columns.below(actor)
            own = self._own_story_of(actor, by_id, below)
            if own is not None:
                found[id(own)] = actor
            else:
                placed.append((actor, below))
        for actor, below in placed:
            if below is not None:
                found.setdefault(id(below), actor)
        return found

    def _own_story_of(self, actor: DiagramStoryCell, by_id: Dict[str, DiagramStoryCell], below: Optional[DiagramStoryCell]) -> Optional[DiagramStoryCell]:
        """The story actor was drawn for, by its id, while actor sits above no other story (below) or above its own;
        none otherwise."""
        own = by_id.get(actor.cell_id.removesuffix("/actor")) if actor.cell_id.endswith("/actor") else None
        if own is None or not (below is None or below is own or own.spans(actor.center)):
            return None
        return own

    def _epics_overlaid(self, cards: Dict[str, Dict[str, Box]], kept: Callable[[str], bool]) -> set[str]:
        """Each top epic, of those whose cards and estimates cards holds by the epic's id and then their own, one of
        whose cards new to the drawing stands over another: a drawing keeps the cards it held (kept) where people put
        them, and one the map has since gained is laid out where an older one may stand."""
        placed = [(epic, box, kept(cell_id)) for epic, boxes in cards.items() for cell_id, box in boxes.items()]
        taken, overlaid = TakenPlaces(self.story_class.pitch, [box for _, box, held in placed if held]), set()
        for epic, box in ((epic, box) for epic, box, held in placed if not held):
            if taken.overlaps(box):
                overlaid.add(epic)
            taken.append(box)
        return overlaid

    # Whether its story map, and its thin slice, place the cells of the file they are drawn over themselves, so the
    # save leaves each where the render put it (``Rendered.layout_kept``); a format that draws them afresh leaves their
    # places to the save, which puts each back where the file had it, though the map has since moved it.
    keeps_story_map_layout = False
    keeps_thin_slice_layout = False

    def render_thin_slice(self, written: Written = Written()) -> str:
        """This map's increments drawn as the format's thin slice over the file written holds. A format that keeps no
        layout of its own, such as Miro's table, draws it afresh, and the render puts back the places only the file held;
        draw.io and the whiteboard keep each lane and card where that file had it (*ThinSlicePlaces*)."""
        return self.save_thin_slice()

    def save_thin_slice(self) -> str:
        """This map's increments drawn as the format's thin slice: one lane for each increment, holding the stories it
        delivers under their sub-epics' columns. Each diagram format draws its own."""
        raise NotImplementedError(f"{type(self).__name__} must draw its thin slice")

    @property
    def max_sub_epic_depth(self) -> int:
        """The depth of the deepest sub-epic of the map, which every story's and actor's place reads."""
        return max((epic.columns.tree_depth() for epic in self.epics), default=0)

    @property
    def actor_y(self) -> int:
        return (self.max_sub_epic_depth + 2) * self.row_height

    @property
    def sub_epic_top(self) -> int:
        """Top of the first nested level of sub-epic bars."""
        return DiagramEpic.nested_row_y

    @property
    def story_floor(self) -> int:
        """The highest a story may sit, however shallow the map."""
        return self.story_class.row_y

    def sub_epic_y(self, depth: int) -> int:
        """Top of a sub-epic bar at *depth*: each nested level stacks one bar lower."""
        return self.sub_epic_top + depth * (DiagramEpic.bar_height + DiagramEpic.depth_gap)

    @property
    def story_y(self) -> int:
        """Top of the story line: below the deepest sub-epic bar, leaving room for the actor drawn above each story,
        so a story at any depth keeps its actor and never sits on a bar."""
        story = self.story_class
        deepest_bottom = self.sub_epic_y(self.max_sub_epic_depth) + DiagramEpic.bar_height
        return max(self.story_floor, deepest_bottom + story.actor_height + story.actor_gap + story.pad_below_sub_epic)


class EpicColumns:
    """How many story columns an epic spans on a drawn map, and how deep its sub-epics nest: what a diagram format
    lays its bars out by."""

    def __init__(self, epic: DiagramEpic) -> None:
        self._epic = epic
        # Each measure found, by its name: a drawn map asks the span and depth of the same epics for each of thousands
        # of cards, and each would otherwise walk every epic under this one again. Found again after ``forget``.
        self._found: Dict[str, Any] = {}

    def forget(self) -> None:
        """Find every measure again when next asked, as a map read from a drawing does once it has placed its epics and
        stories (``DiagramStoryMap.place_cells``)."""
        self._found.clear()

    def _once(self, measure: str, find: Callable[[], Any]) -> Any:
        if measure not in self._found:
            self._found[measure] = find()
        return self._found[measure]

    def estimate_label(self) -> str:
        """The epic's estimate as a bar writes it, `* {estimate}`; empty for an epic with none."""
        estimate = (self._epic.estimate or "").strip()
        if not estimate:
            return ""
        if estimate.startswith("*"):
            return estimate
        return f"* {estimate}"

    def has_estimate(self) -> bool:
        """The epic or a sub-epic under it gives an estimate."""
        return self._once("has_estimate", self._has_estimate_found)

    def _has_estimate_found(self) -> bool:
        if (self._epic.estimate or "").strip():
            return True
        return any(child.columns.has_estimate() for child in self._epic.epics)

    def span(self) -> int:
        """Story-grid columns a top-level epic occupies: its own stories, then each nested epic. An empty epic is one
        column."""
        return self._once("span", self._span_found)

    def _span_found(self) -> int:
        nested = sum(max(child.columns.diagram_span(), 1) for child in self._epic.epics)
        return max(len(self._epic.stories) + nested, 1)

    def diagram_span(self) -> int:
        """Bar width in story-pitch columns. Stories and nested epics both take columns, and so does an estimate after
        them."""
        return self._once("diagram_span", self._diagram_span_found)

    def filled(self) -> int:
        """The columns a sub-epic's own stories and nested epics fill, which its estimate is written after."""
        return len(self._epic.stories) + sum(child.columns.diagram_span() for child in self._epic.epics)

    def _diagram_span_found(self) -> int:
        filled = self.filled()
        estimate = self._epic.estimate.strip()
        if not estimate:
            return max(filled, 1)
        if filled == 0:
            fewest, most = _EMPTY_EPIC_COLUMNS
            return max(fewest, min(most, (len(estimate) + _ESTIMATE_LEAD_CHARACTERS) // _ESTIMATE_CHARACTERS_PER_COLUMN))
        fewest, most = _EXTRA_EPIC_COLUMNS
        return filled + max(fewest, self._epic.estimate_columns, min(most, (len(estimate) + _ESTIMATE_EXTRA_LEAD_CHARACTERS) // _ESTIMATE_CHARACTERS_PER_EXTRA_COLUMN))

    def tree_depth(self) -> int:
        """The depth of the deepest sub-epic under the epic; its own depth when it has none."""
        return self._once("tree_depth", self._tree_depth_found)

    def _tree_depth_found(self) -> int:
        if not self._epic.epics:
            return self._epic.depth
        return max(child.columns.tree_depth() for child in self._epic.epics)


class ThinSliceColumn(NamedTuple):
    """One column of a thin slice: the epic whose own stories it holds (``node``), the sub-epic it is in (``sub``, the
    top epic itself when that has no sub-epics), its top epic, where it starts, and how wide it is."""

    epic: Epic
    sub: Epic
    node: Epic
    x: float
    width: float


class ThinSliceLane(NamedTuple):
    """One increment's lane of a thin slice: its stories, by the index of the column of the epic that holds each."""

    increment: Increment
    stories: Dict[int, List[Story]]


class CardSpacing(NamedTuple):
    """How a drawn format spaces a thin slice's cards: the pitch from one card's start to the next, the gap that pads
    each column, and the left edge the first column starts at."""

    pitch: float
    gap: float
    left: float


class ThinSliceLayout:
    """A story map's increments laid out as a thin slice, the one layout every drawn format draws: a column for each
    epic that holds stories of its own, or holds no epic, in map order, so a sub-epic's own stories come first and each
    sub-epic nested in it has a column of its own after them; each column wide enough for the most stories any one
    increment puts in it side by side, and a lane for each increment holding its stories under their epics' columns.
    Each epic and sub-epic heads every column it holds, a nested sub-epic one header row lower for each level it is
    nested, so every header sits over its own stories in every lane. A format draws it on a surface of its own
    (``draw_on``), at its own pitch and from its own left edge."""

    def __init__(self, story_map: "DiagramStoryMap", spacing: CardSpacing) -> None:
        self.spacing = spacing
        self._epics = list(story_map.epics)
        held = [(epic, sub, node) for epic in self._epics for sub in (epic.epics or [epic]) for node in self._columns_of(sub)]
        columns = self._column_of_name(held)
        self.lanes = [ThinSliceLane(increment, self._by_column(increment, columns, len(held))) for increment in story_map.increments]
        widths = [max([1] + [len(lane.stories.get(index, [])) for lane in self.lanes]) * spacing.pitch + spacing.gap for index in range(len(held))]
        starts = [spacing.left + sum(widths[:index]) for index in range(len(held))]
        self.columns = [ThinSliceColumn(epic, sub, node, x, width) for (epic, sub, node), x, width in zip(held, starts, widths)]

    def _columns_of(self, sub: Epic) -> List[Epic]:
        """The epics under sub, itself first, that take a column: each holding stories of its own, and each holding no
        epic, so a sub-epic with nothing in it still has room for its header."""
        return [node for node in [sub, *sub.descendants.epics()] if node.stories or not node.epics]

    def _column_of_name(self, held: List[tuple]) -> Dict[str, int]:
        """Each name a story of held's epics has, mapped to the first column whose epic holds a story of that name as its
        own: found once for every increment, where a search of every column for each story of each increment took a
        tenth of a second on this repository's thin slice (card 2f5349326f11)."""
        columns: Dict[str, int] = {}
        for index, (*_, node) in enumerate(held):
            for own in node.stories:
                columns.setdefault(own.name, index)
        return columns

    def _by_column(self, increment: Increment, columns: Dict[str, int], count: int) -> Dict[int, List[Story]]:
        """The increment's stories by the column of the epic that holds each as its own (columns, by the story's name),
        in the increment's order; a story the map lacks goes under the last of the count columns."""
        by_column: Dict[int, List[Story]] = {}
        for story in increment.stories:
            by_column.setdefault(columns.get(story.name, count - 1), []).append(story)
        return by_column

    @property
    def width(self) -> float:
        return sum(column.width for column in self.columns)

    @property
    def depth(self) -> int:
        """How deep the deepest sub-epic is nested: 0 when every sub-epic sits straight under its epic."""
        return max((column.node.depth for column in self.columns if column.sub is not column.epic), default=0)

    def header_y(self, depth: int) -> int:
        """Top of the header row of the sub-epics nested depth deep: each level one bar lower."""
        return DiagramEpic.nested_row_y + depth * (DiagramEpic.bar_height + DiagramEpic.depth_gap)

    @property
    def headers_bottom(self) -> int:
        """Where the lowest header row ends, below which the lanes start."""
        return self.header_y(self.depth) + DiagramEpic.bar_height

    def columns_under(self, epic: Epic) -> List[ThinSliceColumn]:
        """Each column the epic heads: its own, and those of every epic nested in it."""
        held = [epic, *epic.descendants.epics()]
        return [column for column in self.columns if any(column.node is node for node in held)]

    @property
    def headers(self) -> List[Tuple[Epic, List[ThinSliceColumn], float]]:
        """Each epic and sub-epic with the columns its header is over, and the top of its header row."""
        tops = [(epic, DiagramEpic.row_y) for epic in self._epics]
        subs = [(sub, self.header_y(sub.depth)) for epic in self._epics for sub in epic.descendants.epics()]
        return [(epic, self.columns_under(epic), top) for epic, top in [*tops, *subs]]

    def draw_on(self, surface: "ThinSliceSurface") -> None:
        """Draw the layout on surface: each epic's header, then the header of each sub-epic in it, nested ones after the
        one they are nested in, then each lane in the increments' order."""
        for epic in self._epics:
            surface.epic_header(epic, self.columns_under(epic))
            for sub in epic.descendants.epics():
                surface.sub_epic_header(sub, self.columns_under(sub))
        for lane in self.lanes:
            surface.lane(lane, self)


class KeptSlice:
    """The thin slice drawing a render is drawn over, as it stood: the box of each cell it held, by its id, the ids of
    the cells of its lanes, which only a render draws, and, of those, its story cards, by the place it listed each at."""

    def __init__(self, boxes: Dict[str, Box], lane_cells: List[str], cards: List[str]) -> None:
        self._boxes = boxes
        self._lane_cells = lane_cells
        self.cards = {cell_id: place for place, cell_id in enumerate(cards)}

    def box_of(self, cell_id: str) -> Optional[Box]:
        """The box the cell cell_id stood in; none for one the drawing did not hold."""
        return self._boxes.get(cell_id)

    @property
    def boxes(self) -> Dict[str, Box]:
        """The box of each cell it held, by its id."""
        return dict(self._boxes)

    def card(self, cell_id: str) -> Optional[Box]:
        """The box of the story card cell_id; none for one the drawing did not hold as a card of a lane."""
        return self._boxes[cell_id] if cell_id in self.cards else None

    def note_taken_off(self, drawn: Collection[str]) -> None:
        """Note (*RewrittenLines*) each cell of a lane the drawing held that the render, which drew the cells drawn, no
        longer draws: the card of a story its increment delivers no more, and the lane of an increment removed. The save
        would put each back, since it keeps what only the file holds; a cell a person drew has no lane cell's id."""
        for cell_id in self._lane_cells:
            if cell_id not in drawn:
                RewrittenLines.note(cell_id)


class ThinSliceSurface:
    """Where a format draws a thin slice: a header for each epic and sub-epic, and each lane; and the measures and the
    cell ids *ThinSlicePlaces* places them by."""

    # How wide and tall a story card is, where the lanes start, how tall a lane is laid out, how far below the headers the
    # first one starts and below another the next, and how far short of the next column a header stops.
    card_size = 0.0
    lanes_left = 0.0
    lane_height = 0.0
    lane_gap = 0.0
    header_gap = 0.0
    header_inset = 0.0

    def header_cell(self, epic: Epic) -> str:
        """The id of the header epic is drawn as."""
        raise NotImplementedError(f"{type(self).__name__} must name an epic's header")

    def lane_cell(self, increment: Increment) -> str:
        """The id of the background increment's lane is drawn on."""
        raise NotImplementedError(f"{type(self).__name__} must name an increment's lane")

    def card_cell(self, increment: Increment, story: Story) -> str:
        """The id of story's card in increment's lane."""
        raise NotImplementedError(f"{type(self).__name__} must name a story's card in a lane")

    def epic_header(self, epic: Epic, columns: List[ThinSliceColumn]) -> None:
        raise NotImplementedError(f"{type(self).__name__} must draw an epic's header")

    def sub_epic_header(self, sub: Epic, columns: List[ThinSliceColumn]) -> None:
        raise NotImplementedError(f"{type(self).__name__} must draw a sub-epic's header")

    def lane(self, lane: ThinSliceLane, layout: ThinSliceLayout) -> None:
        raise NotImplementedError(f"{type(self).__name__} must draw a lane")
