"""StoryMapPlaces and StoryMapDrawnAgain. Where each card of a story map is drawn over a drawing people laid out: every
card and bar the drawing held where it stood, and only a card the drawing does not hold in its place put in the first
free place of its epic. RoomForBars makes the room a bar new to the drawing takes, by moving what is right of it."""

from __future__ import annotations

import copy
import math
from bisect import bisect_left, bisect_right
from collections.abc import Collection, Mapping
from typing import Callable, Dict, FrozenSet, Iterator, List, NamedTuple, Optional, Set, Tuple

from cdd_guidance.practices.stories.model.diagram_story_map import BarsInColumns, DiagramStoryCell, DiagramStoryMap, LaidOutEpic, LaidOutStory
from cdd_guidance.practices.stories.model.drawn_cells import DrawnCell, DrawnCells
from cdd_guidance.practices.stories.model.story_map import Epic, Story
from cdd_guidance.practices.stories.model.taken_places import TakenPlaces
from harness.guidance.cells_placed import CellsPlaced, PlacesGathered
from harness.guidance.practice_formats import PartDrawnWhole
from harness.whiteboard import Box


class WordsDrawn(NamedTuple):
    """The words of an element a person drew, as its format sets them in its box: how high and wide they run on one line,
    and the lines of the box they may stand on, its top, its middle or its bottom, more than one where the format does not
    say; none when it sets them beside the box."""

    height: float
    width: float
    set_at: Tuple[str, ...]

    def boxes_in(self, box: Box) -> List[Box]:
        """Each line of box, from side to side, the words may stand on, as high as they run once broken to its width."""
        high = min(box.h, self.height * max(1, math.ceil(self.width / max(box.w, 1))))
        tops = {"top": box.y, "middle": box.y + (box.h - high) / 2, "bottom": box.y + box.h - high}
        return [Box(box.x, tops[line], box.w, high) for line in self.set_at]


class HeldStoryMap(NamedTuple):
    """The story map drawing a render is drawn over, as it stood: the cell of each bar, card, actor and estimate it held,
    by its id, the box of every element on its page, a person's own too, the drawing a render makes of the map it reads
    back as, with no drawing before it, the container each element a person put in one is in, the words of each element
    that draws none of its cells, and whether it has arrows with places of their own."""

    cells: Dict[str, DiagramStoryCell]
    boxes: Dict[str, Box]
    laid_out: "Callable[[], HeldStoryMap]"
    containers: Dict[str, str] = {}
    words: Dict[str, WordsDrawn] = {}
    has_arrows: bool = False

    @property
    def places(self) -> List[tuple]:
        """Where its cells stand, whichever node each draws."""
        return sorted((cell.role, cell.x, cell.y, cell.width, cell.height) for cell in self.cells.values())

    @property
    def bars(self) -> List[DiagramStoryCell]:
        return [cell for cell in self.cells.values() if cell.role in ("epic", "subepic")]

    @property
    def holds_a_story_twice(self) -> bool:
        """Whether two of its story cards say one story's name, as a second card of a story beside its own does."""
        names = [cell.text for cell in self.cells.values() if cell.role == "story"]
        return len(names) != len(set(names))

    def cells_drawn(self, others: Collection[str] = frozenset()) -> List[DrawnCell]:
        """Its bars, cards and estimates, each in the column of the bar a reader takes it to be under, without others."""
        cells = {name: cell for name, cell in self.cells.items() if name not in others and cell.role != "actor"}
        bars = BarsInColumns([cell for cell in cells.values() if cell.role in ("epic", "subepic")])
        names = {id(cell): name for name, cell in cells.items()}
        drawn: List[DrawnCell] = []
        for name, cell in cells.items():
            is_bar = cell.role in ("epic", "subepic")
            owner = cell if is_bar else cell.estimate_owner(bars) if cell.role == "estimate" else cell.owner_among(bars)
            column = names.get(id(owner), "")
            drawn.append(DrawnCell(name, cell.text.strip(), cell.box, column, column, cell.role == "story"))
        return drawn

    @property
    def frames(self) -> Set[str]:
        """Each element of the person's drawn round a bar or a card, which stands in no card's way but where its words
        are (``words_framed_of``)."""
        drawn = sorted((cell.box for cell in self.cells.values()), key=lambda box: box.x)
        narrowest = min((box.w for box in drawn), default=0)
        own = ((name, box) for name, box in self.boxes.items() if name not in self.cells and box.w >= narrowest)
        # Only a cell starting within an element's width can be inside it: on this repository's story map every element
        # of the person's was compared with every cell, two million times an edit (card c682c9808a5b).
        starts = [box.x for box in drawn]
        return {name for name, box in own if any(_is_round(box, each) for each in drawn[bisect_left(starts, box.x):bisect_right(starts, _right(box))])}

    def words_framed_of(self, frames: Set[str]) -> List[Box]:
        """Where the words of frames, the frames (``frames``) worked out once, may stand, which a card would cover."""
        return [line for name in frames if name in self.words for line in self.words[name].boxes_in(self.boxes[name])]


class MapPart(NamedTuple):
    """One bar, story card or estimate of a story map as a drawing holds it: the epic it stands for or under, the id of
    its element, the ids of every element drawn for it, such as a card's actor, its role, where it is laid out, and the
    room it takes there with all that is drawn for it."""

    epic: LaidOutEpic
    drawn_id: str
    drawn_ids: List[str]
    role: str
    laid: Box
    reach: Box
    story: Optional[LaidOutStory] = None

    @classmethod
    def every(cls, epic: LaidOutEpic) -> "List[MapPart]":
        """The parts epic is drawn as: its bar, its stories and its estimate."""
        role = "subepic" if isinstance(epic.parent, Epic) else "epic"
        parts = [cls(epic, epic.drawn_id, [epic.drawn_id], role, epic.laid_bar, epic.laid_bar)]
        for story in epic.stories:
            card = Box(story.x, story.y, story.size, story.size)
            parts.append(cls(epic, story.drawn_id, story.drawn_ids, "story", card, story.reach_at(card), story))
        if (epic.estimate or "").strip():
            parts.append(cls(epic, epic.estimate_id, [epic.estimate_id], "estimate", epic.estimate_box, epic.estimate_box))
        return parts

    @property
    def is_bar(self) -> bool:
        return self.role in ("epic", "subepic")

    @property
    def is_read_by_column(self) -> bool:
        """Whether the drawing reads whose it is by the bar above it: a card and a sub-epic's estimate."""
        return self.role == "story" or (self.role == "estimate" and isinstance(self.epic.parent, Epic))

    def read_at(self, box: Box) -> float:
        """Where across the page a drawing that has it in box looks for the bar it is under: a card's middle, the left of
        an estimate."""
        return box.x + box.w / 2 if self.role == "story" else box.x

    def place(self, rightward: float, downward: float) -> None:
        """Draw it this far from where it is laid out."""
        placed = self.laid.shifted(rightward, downward)
        if self.story is not None:
            self.story.placed = placed
        elif self.is_bar:
            self.epic.placed_bar = placed
        else:
            self.epic.placed_estimate = placed

    def cell_at(self, rightward: float, downward: float) -> DiagramStoryCell:
        """The cell a drawing that holds it this far from where it is laid out reads."""
        cell, box = DiagramStoryCell(), self.laid.shifted(rightward, downward)
        cell.role, cell.cell_id = self.role, self.drawn_id
        cell.depth = self.epic.depth if self.role == "subepic" else -1
        cell.kind = "epic" if self.role == "estimate" and not self.is_read_by_column else ""
        cell.x, cell.y, cell.width, cell.height = box.x, box.y, box.w, box.h
        return cell


class RoomMade:
    """What making room for new bars did to a drawing people laid out: how far right each element it held moved, how much
    wider each grew, and where each element now stands, the new bars and their cards too. Each of steps is the room made
    for one bar: where what moved starts, and how far right it moved."""

    def __init__(self, held: HeldStoryMap, boxes: Dict[str, Box], cells: Dict[str, DiagramStoryCell], steps: "List[Tuple[float, float]] | None" = None) -> None:
        self._held = held
        self._steps = steps or []
        self._boxes = boxes
        # The cells of the new bars and of their cards, by their ids.
        self._cells = cells
        kept = [(name, box, boxes[name]) for name, box in held.boxes.items() if name in boxes and name not in cells]
        self._moves = {name: (now.x - box.x, now.w - box.w) for name, box, now in kept if now != box}

    @property
    def changed(self) -> Set[str]:
        """The ids of the elements the drawing held that moved or grew."""
        return set(self._moves)

    def of(self, name: str) -> Tuple[float, float]:
        """How far right the element called name moved on its container, or on the page, and how much wider it grew."""
        right, wider = self._moves.get(name, (0, 0))
        return right - self._moves.get(self._held.containers.get(name, ""), (0, 0))[0], wider

    def point_at(self, across: float, container: str) -> float:
        """Where a point of an arrow, across on container or on the page, stands now: moved with what is right of a bar."""
        before, now = (boxes[container].x if container in boxes else 0.0 for boxes in (self._held.boxes, self._boxes))
        place = across + before
        for start, by in self._steps:
            place += by if place >= start else 0
        return place - now

    @property
    def drawing(self) -> HeldStoryMap:
        """The drawing once the room is made, as if it held the new bars and their cards."""
        cells = {name: self._moved(name, cell) for name, cell in self._held.cells.items()}
        return self._held._replace(cells={**cells, **self._cells}, boxes=self._boxes)

    def _moved(self, name: str, cell: DiagramStoryCell) -> DiagramStoryCell:
        right, wider = self._moves.get(name, (0, 0))
        moved = copy.copy(cell)
        moved.x, moved.width = cell.x + right, cell.width + wider
        return moved


class LaidOutWhenAsked(Mapping[str, Box]):
    """The box a layout alone puts each cell of a drawing in, by its id, laid out only once something reads it: only a
    drawing with no record of where CDD last drew it reads it (*PlacesPutBack*), and laying the whole map out for every
    edit's draw took a fifth of a story added (card c682c9808a5b)."""

    def __init__(self, laid_out: Callable[[], Dict[str, Box]]) -> None:
        self._laid_out = laid_out
        self._boxes: Optional[Dict[str, Box]] = None

    def __getitem__(self, name: str) -> Box:
        return self._made()[name]

    def __iter__(self) -> Iterator[str]:
        return iter(self._made())

    def __len__(self) -> int:
        return len(self._made())

    def _made(self) -> Dict[str, Box]:
        if self._boxes is None:
            self._boxes = self._laid_out()
        return self._boxes


class StoryMapDrawnAgain:
    """A story map drawn over a drawing that held it before an edit (*HeldStoryMap*). Each card stays where it stood, and
    the cards the drawing does not hold in their place are put among them (*StoryMapPlaces*). A drawing that stands as a
    render lays it out holds no place a person chose, so it is laid out again, each sub-epic's cards side by side."""

    def __init__(self, story_map: DiagramStoryMap, held: HeldStoryMap) -> None:
        self._map = story_map
        self._held = held

    def text(self) -> str:
        """The drawing: a map whose one epic is drawn alone and that has to be laid out whole is refused
        (*PartDrawnWhole*). A drawing that holds two cards of a story is read first, which leaves the second card off and
        says so (*SecondCards*), so the save does not put it back as a card of the person's."""
        if self._held.holds_a_story_twice:
            self._held.laid_out()
        drawn, misplaced = self._map.drawn_keeping(frozenset())
        bars = RoomForBars(self._map, self._held)
        keeps_every_place = not misplaced and not bars.has_new_bar and not StoryMapPlaces(self._map, self._held).has_new_card
        if not keeps_every_place:
            drawn = self._drawn_with_room(drawn, misplaced, bars)
        if PlacesGathered.is_gathering():
            cells = DrawnCells(self._map.held_in(drawn).cells_drawn(bars.others), self._held.boxes)
            PlacesGathered.note(CellsPlaced(cells.placed, None if keeps_every_place else LaidOutWhenAsked(self._boxes_laid_out)))
        return drawn

    def _boxes_laid_out(self) -> Dict[str, Box]:
        """The box a layout alone puts each cell of the drawing in, by its id: its own, when it stands as a render lays it
        out; else its place in the map as it is now with what the drawing holds alone, in the order it lists them. The
        drawing read back by where its cells stand would give a bar a person moved or widened its neighbour's cards."""
        held = self._held.cells
        if self._held.laid_out().places == self._held.places:
            return {name: cell.box for name, cell in held.items()}
        order = {name: place for place, name in enumerate(held)}
        laid_out = self._map.copy_of(self._map)
        for epic in [None, *laid_out.descendants.epics()]:
            for parts in [laid_out.epics] if epic is None else [epic.epics, epic.stories]:
                parts.refill(sorted((part for part in parts if part.drawn_id in order), key=lambda part: order[part.drawn_id]))
        return {name: cell.box for name, cell in self._map.held_in(laid_out.save()).cells.items() if name in order}

    def _drawn_with_room(self, drawn: str, misplaced: List[Epic], bars: "RoomForBars") -> str:
        """The drawing once each bar and card that has no place in it has one; drawn and the epics misplaced in it are
        the map drawn with none of them placed."""
        if self._held.laid_out().places == self._held.places and not (bars.has_new_bar and (bars.others or self._held.has_arrows)):
            laid_out = self._laid_out()
            if not self._covers_others(bars.others):
                return laid_out
        room = bars.made()
        self._refuse_room_beside(room)
        self._map.take_room(room)
        places = StoryMapPlaces(self._map, room.drawing)
        among_them, astray = self._map.drawn_keeping(places.placed())
        if not astray:
            return among_them
        places.take_back()
        self._map.take_room(None)
        return drawn if not misplaced else self._epics_laid_out(misplaced)

    def _covers_others(self, others: FrozenSet[str]) -> bool:
        """Whether a card or bar the layout puts where the drawing had none stands over one of others, what the drawing
        holds that is none of the map's, or over the words of one drawn round a card."""
        taken = self._taken_by(others)
        epics = [epic for top in self._map.drawn_epics if isinstance(top, LaidOutEpic) for epic in [top, *top.descendants.epics()]]
        moved = [part.reach for epic in epics for part in MapPart.every(epic) if not part.is_bar and not self._stands_as_laid(part)]
        return any(reach.overlaps(box) for reach in moved for box in taken)

    def _taken_by(self, others: FrozenSet[str]) -> List[Box]:
        """The room others take from a card: a bar the map no longer has takes none, and one drawn round a card only where
        its words are."""
        bars = {name for name, cell in self._held.cells.items() if cell.role in ("epic", "subepic")}
        frames = self._held.frames
        return [self._held.boxes[name] for name in others - frames - bars] + self._held.words_framed_of(frames)

    def _stands_as_laid(self, part: MapPart) -> bool:
        held = self._held.boxes.get(part.drawn_id)
        return held is not None and (held.x, held.y) == (part.laid.x, part.laid.y)

    def _refuse_room_beside(self, room: RoomMade) -> None:
        """Refuse to draw one epic alone when the room made in it moves what is beside it (*PartDrawnWhole*)."""
        if self._map.alone and room.changed - self._map.element_ids(self._map.drawn_epics):
            raise PartDrawnWhole(f"the room made in the epic at {self._map.alone} moves what is right of it")

    def _epics_laid_out(self, misplaced: List[Epic]) -> str:
        """The drawing with the top epics misplaced laid out afresh, or every epic when those then stand over the
        others."""
        drawn, misplaced = self._map.drawn_keeping(self._map.element_ids(misplaced))
        return self._laid_out() if misplaced else drawn

    def _laid_out(self) -> str:
        if self._map.alone:
            raise PartDrawnWhole(f"the epic at {self._map.alone} has to be laid out with the epics beside it")
        return self._map.drawn_keeping(self._map.element_ids(self._map.drawn_epics))[0]


class StoryMapPlaces:
    """The places of the cards a drawing does not hold in their place: a story or a sub-epic's estimate new to it, and a
    story it has under another bar or in another order. A story goes beside the one before it in its epic where nothing
    stands, else below it, since a drawing is read left to right and then down; the bars over it grow to cover it, and
    every other card stays. The drawing holds every bar of the map, since *RoomForBars* placed each new one."""

    # How many places down are tried below a card before the story after it is placed again too.
    _MOST_TRIED = 200

    def __init__(self, story_map: DiagramStoryMap, held: HeldStoryMap) -> None:
        self._held = held
        self._top = [epic for epic in story_map.drawn_epics if isinstance(epic, LaidOutEpic)]
        self._epics: List[LaidOutEpic] = [each for epic in self._top for each in [epic, *epic.descendants.epics()]]
        self._bars = held.bars
        self._frames = held.frames
        self._words = held.words_framed_of(self._frames)
        # Where the drawing holds each story, by the story's id, worked out once: a story's drawn id is spelt from its
        # name and its neighbours', and the places tried for one card asked it of every other card (card c682c9808a5b).
        self._held_boxes = {id(story): cell.box for epic in self._epics for story in epic.stories if (cell := held.cells.get(story.drawn_id)) is not None}
        bars = BarsInColumns(self._bars)
        self._loose = {id(story) for epic in self._epics for story in self._out_of_place(epic, bars)}
        self._loose |= {id(epic) for epic in self._epics if self._estimate_is_out_of_place(epic, bars)}
        self._pitch = story_map.story_class.pitch
        self._taken = TakenPlaces(self._pitch, [])

    @property
    def has_new_card(self) -> bool:
        return any(story.drawn_id not in self._held.cells for epic in self._epics for story in epic.stories) or any(self._has_estimate(epic) and epic.estimate_id not in self._held.cells for epic in self._epics)

    def placed(self) -> frozenset[str]:
        """Give each card out of place its place, and each bar the width it needs (``LaidOutStory.placed``,
        ``LaidOutEpic.placed_bar`` and ``placed_estimate``); the id of every element placed so."""
        while (in_the_way := self._place_cards()) is not None:
            # The story after one that fits nowhere before it is placed again after it, as the ones after that may be.
            self._loose.add(id(in_the_way))
        for epic in self._top:
            self._grow(epic)
        return frozenset(drawn for epic in self._epics for drawn in self._ids_placed(epic))

    def take_back(self) -> None:
        """Lay every card and bar out again as if none had been placed."""
        for epic in self._epics:
            epic.placed_bar = epic.placed_estimate = None
            for story in epic.stories:
                story.placed = None

    def _ids_placed(self, epic: LaidOutEpic) -> Set[str]:
        ids = {epic.drawn_id, *(drawn for story in epic.stories if story.placed for drawn in story.drawn_ids)}
        return ids | {epic.estimate_id} if epic.placed_estimate else ids

    def _out_of_place(self, epic: LaidOutEpic, bars: BarsInColumns) -> List[LaidOutStory]:
        """The fewest stories of epic to place again for the drawing to read its stories in order: each it does not hold
        under epic's bar, and each that stands before one it should follow."""
        held = [(story, cell) for story in epic.stories if (cell := self._held.cells.get(story.drawn_id)) is not None]
        under = [(story, (cell.x, cell.y)) for story, cell in held if (bar := cell.owner_among(bars)) is not None and bar is self._held.cells.get(epic.drawn_id)]
        in_order = {id(under[at][0]) for at in _longest_rising([place for _, place in under])}
        return [story for story in epic.stories if id(story) not in in_order]

    def _has_estimate(self, epic: LaidOutEpic) -> bool:
        return bool((epic.estimate or "").strip())

    def _estimate_is_out_of_place(self, epic: LaidOutEpic, bars: BarsInColumns) -> bool:
        """Whether the drawing does not hold epic's estimate, or reads it as another epic's by the bar it stands under."""
        if not self._has_estimate(epic):
            return False
        cell = self._held.cells.get(epic.estimate_id)
        return cell is None or cell.estimate_owner(bars) is not self._held.cells.get(epic.drawn_id)

    def _place_cards(self) -> Optional[Story]:
        """Place each story out of place and each new estimate, in the map's order; the story that stands where the one
        before it has to go, when one does, with which every card is placed again."""
        moved = {drawn for epic in self._epics for story in epic.stories if id(story) in self._loose for drawn in story.drawn_ids}
        moved |= {epic.estimate_id for epic in self._epics if id(epic) in self._loose}
        bars = {id(bar) for bar in self._bars}
        stand = [box for name, box in self._held.boxes.items() if name not in moved and name not in self._frames and id(self._held.cells.get(name)) not in bars]
        self._taken = TakenPlaces(self._pitch, [*stand, *self._words])
        for epic in self._epics:
            for story in epic.stories:
                story.placed = None if id(story) in self._loose else story.placed
            for at, story in enumerate(epic.stories):
                if id(story) not in self._loose:
                    continue
                after = next((each for each in epic.stories[at + 1:] if id(each) not in self._loose), None)
                story.placed = self._place_of(story, epic, epic.stories[at - 1] if at else None, after)
                if story.placed is None:
                    return after
                self._taken.append(story.reach_at(story.placed))
        for epic in self._epics:
            if id(epic) in self._loose:
                epic.placed_estimate = self._estimate_place(epic)
                self._taken.append(epic.placed_estimate)
        return None

    def _place_of(self, story: LaidOutStory, epic: LaidOutEpic, before: Optional[LaidOutStory], after: Optional[LaidOutStory]) -> Optional[Box]:
        """The first free place read after before and before after, the stories beside it in epic: beside before, else
        below it; with none before it, at the left of epic, else below after. None when after stands in every place."""
        next_place = self._box_of(after) if after is not None else None
        for place, beside in self._places_after(story, epic, self._box_of(before) if before is not None else None, next_place):
            if next_place is not None and (place.x, place.y) >= (next_place.x, next_place.y):
                return None
            if not self._taken.overlaps(story.reach_at(place)) and not (beside and self._stands_under_another(place, epic)):
                return place
        return None

    def _places_after(self, story: LaidOutStory, epic: LaidOutEpic, before: Optional[Box], after: Optional[Box]) -> List[Tuple[Box, bool]]:
        """Each place to try for story, in order, with whether it stands beside a card rather than below one."""
        step = story.reach_at(Box(0, 0, story.size, story.size)).h + story.pitch - story.size
        first = self._start_of(epic, story)
        tried: List[Tuple[Box, bool]] = []
        if before is not None:
            if after is None or before.x + story.pitch < after.x:
                tried.append((Box(before.x + story.pitch, before.y, story.size, story.size), True))
            column = before
        elif after is None:
            tried.append((first, False))
            column = first
        else:
            if after.x - story.pitch >= first.x:
                tried.append((Box(after.x - story.pitch, after.y, story.size, story.size), True))
            # Read before the card it stands below, since cards are read left to right.
            column = Box(after.x - 1, after.y, story.size, story.size)
        return [*tried, *((Box(column.x, column.y + down * step, story.size, story.size), False) for down in range(1, self._MOST_TRIED))]

    def _start_of(self, epic: LaidOutEpic, card: LaidOutStory) -> Box:
        """Where epic's first card goes: at the left of its bar, as far below it as a layout puts the story line."""
        bar = self._held.cells[epic.drawn_id]
        return Box(bar.x + self._inset(epic), bar.y + card.y - epic.y, card.size, card.size)

    def _inset(self, epic: LaidOutEpic) -> float:
        return (epic.story_pitch - epic.story_class.size) / 2

    def _box_of(self, story: LaidOutStory) -> Box:
        return story.placed or self._held_boxes[id(story)]

    def _stands_under_another(self, place: Box, epic: LaidOutEpic) -> bool:
        """Whether place, beside a card of epic, reaches under a bar that is neither epic's nor over it, which would read
        it as its own, or epic's bar, grown to cover place, would span a card of another epic, which it would take in."""
        return self._reaches_another_bar(place, epic) or self._takes_in_another_card(place, epic)

    def _takes_in_another_card(self, place: Box, epic: LaidOutEpic) -> bool:
        start, end = _right(self._held.cells[epic.drawn_id].box), _right(place) + self._inset(epic)
        own = {id(epic), *(id(each) for each in epic.descendants.epics())}
        boxes = (story.placed or self._held_boxes.get(id(story)) for each in self._epics if id(each) not in own for story in each.stories)
        return any(start <= box.x + box.w / 2 <= end for box in boxes if box is not None)

    def _reaches_another_bar(self, place: Box, epic: LaidOutEpic) -> bool:
        over = {self._held.cells[epic.drawn_id].cell_id}
        holder = epic.parent
        while isinstance(holder, LaidOutEpic):
            over.add(self._held.cells[holder.drawn_id].cell_id)
            holder = holder.parent
        return any(bar.x < place.x + place.w and place.x < bar.x + bar.width for bar in self._bars if bar.cell_id not in over)

    def _estimate_place(self, epic: LaidOutEpic) -> Box:
        """Where epic's estimate goes: a top epic's above its bar, as far as a layout puts it; a sub-epic's after its
        last card, beside it where nothing stands, else below it and no wider than its bar."""
        bar, laid = self._held.cells[epic.drawn_id], epic.estimate_box
        if not isinstance(epic.parent, Epic):
            return Box(bar.x, bar.y + laid.y - epic.y, laid.w, laid.h)
        cards = [self._box_of(story) for each in [epic, *epic.descendants.epics()] for story in each.stories]
        last = max(cards, key=lambda card: (card.x, card.y), default=None)
        beside = Box(bar.x + self._inset(epic), bar.y + laid.y - epic.y, laid.w, laid.h) if last is None else Box(last.x + epic.story_pitch, last.y, laid.w, laid.h)
        if not self._taken.overlaps(beside) and not self._stands_under_another(beside, epic):
            return beside
        # Under a card a person left half under the bar beside epic's, the estimate would read as that bar's.
        left, top = (beside.x, beside.y) if last is None else (last.x if bar.x <= last.x < bar.x + bar.width else bar.x + self._inset(epic), last.y)
        room = bar.x + bar.width - self._inset(epic) - left
        below = Box(left, top, min(laid.w, room if room > epic.story_class.size / 2 else epic.story_class.size), laid.h)
        while self._taken.overlaps(below):
            below = Box(below.x, below.y + epic.story_pitch, below.w, below.h)
        return below

    def _grow(self, epic: LaidOutEpic) -> Box:
        """Give epic's bar, and each under it, the place it had and the width that covers the cards placed under it, as
        far as no other bar stands there."""
        bar, inset = self._held.cells[epic.drawn_id].box, self._inset(epic)
        placed = [story.placed for story in epic.stories if id(story) in self._loose]
        if id(epic) in self._loose and isinstance(epic.parent, Epic):
            placed.append(epic.placed_estimate)
        ends = [box.x + box.w + inset for box in placed]
        ends += [grown.x + grown.w for child in epic.epics if (grown := self._grow(child)).w > self._held.cells[child.drawn_id].width]
        past = max([_right(bar), *ends])
        free = not self._stands_under_another(Box(_right(bar), bar.y, past - _right(bar), bar.h), epic)
        epic.placed_bar = Box(bar.x, bar.y, past - bar.x, bar.h) if free else bar
        return epic.placed_bar


class BarsBeside(NamedTuple):
    """The bars a new bar goes between: the one before it in its epic, the first one after it in the map's order, each
    none where there is none, and the epics over it, nearest first."""

    before: Optional[MapPart]
    after: Optional[MapPart]
    holders: List[MapPart]


class RoomForBar:
    """The room one new bar takes on a drawing people laid out, between the bar before it and the first one after it in
    the map's order. What is right of it moves right by the same amount, just enough to fit the bar, and nothing moves
    where it fits already; the epics over it grow to cover it. So does what the drawing holds that is none of the map's
    (its own): the person's elements, a card or bar the map no longer has, which an earlier render kept, and a card the
    person copied. One of its own that reaches across the place stays as it is, but one drawn round both sides, which
    grows."""

    def __init__(self, new: List[MapPart], beside: BarsBeside, parts: List[MapPart], held: HeldStoryMap, boxes: Dict[str, Box]) -> None:
        self._new = new
        self._bar = new[0]
        self._before, self._after, self._holders = beside
        self._parts = [part for part in parts if part.drawn_id in boxes]
        # Where each element of the drawing stands, changed as the room is made.
        self._boxes = boxes
        self._gap = self._bar.epic.gap
        self._start = self._start_of_bar()
        left_of = _right(boxes[self._before.drawn_id]) if self._before else self._start
        self._edge = min(left_of, boxes[self._after.drawn_id].x) if self._after else left_of
        over = {id(holder) for holder in self._holders}
        self._fixed = [part for part in self._parts if id(part) not in over]
        self._moving = {part.drawn_id for part in self._fixed if self._is_right(part)}
        drawn = {name for part in parts for name in part.drawn_ids}
        own = [name for name in boxes if name not in drawn and name not in held.containers]
        # Those drawn as a bar or a card is, though the map has none for them.
        self._old = {name: held.cells[name] for name in own if name in held.cells}
        self._own = sorted(own, key=lambda name: boxes[name].w * boxes[name].h)
        self._contents = {name: [part for part in self._parts if _is_round(boxes[name], boxes[part.drawn_id])] for name in own}
        self._growing: List[str] = []
        self._side_own()
        self._inside = held.containers

    def make(self) -> Tuple[float, float]:
        """Make the room in the drawing's boxes; where what moved starts, and how far right it moved."""
        bar = self._bar.laid
        rightward, downward = self._leftmost_free() - bar.x, self._downward()
        by = self._moved_by(rightward, downward)
        grown = {holder.drawn_id: self._growth(holder, _right(bar) + rightward, by) for holder in self._holders}
        for name in self._growing:
            over = [grown[part.drawn_id] for part in self._contents[name] if part.drawn_id in grown]
            self._widen(name, max(over) if over and not self._reaches_both(name) else by)
        for name, wider in grown.items():
            self._widen(name, wider)
        if by:
            self._move(by)
        for part in self._new:
            self._boxes[part.drawn_id] = part.reach.shifted(rightward, downward)
        return self._edge, by

    def _start_of_bar(self) -> float:
        """Where the bar starts when nothing is in its way: after the one before it, as far as a layout puts it; with
        none before it, where the one after it stands, or after its epic's own stories; with none of those, as the one
        epic of a map renamed, where a layout puts it."""
        laid = self._bar.laid.x
        if self._before is not None:
            return _right(self._boxes[self._before.drawn_id]) + laid - _right(self._before.laid)
        if not self._holders:
            return self._boxes[self._after.drawn_id].x if self._after is not None else laid
        start = self._boxes[self._holders[0].drawn_id].x + laid - self._holders[0].laid.x
        return min(start, self._boxes[self._after.drawn_id].x) if self._after_is_beside else start

    @property
    def _after_is_beside(self) -> bool:
        return self._after is not None and self._after.epic.parent is self._bar.epic.parent

    def _downward(self) -> float:
        """How far below its layout the bar goes: as far as the bar beside it, else its epic's, stands below its own;
        nothing, with none of those."""
        beside = self._before or (self._after if self._after_is_beside else next(iter(self._holders), None))
        return self._boxes[beside.drawn_id].y - beside.laid.y if beside is not None else 0.0

    def _is_right(self, part: MapPart) -> bool:
        """Whether part stands right of the place: where the bar after the new one starts, or, under that bar or a later
        one, right of the bar before."""
        if self._after is None:
            return False
        box, after = self._boxes[part.drawn_id], self._boxes[self._after.drawn_id].x
        if part is self._after or box.x >= after:
            return True
        # A card put a little past the left of its bar goes with it, since it is still read as that bar's.
        return part.read_at(box) >= self._edge and self._comes_later(part)

    def _comes_later(self, part: MapPart) -> bool:
        return self._parts.index(part) > self._parts.index(self._after)

    def _side_own(self) -> None:
        """Say which of the drawing's own elements move with what is right of the place, and which grow over it."""
        for name in self._own:
            box = self._boxes[self._card_of(name)]
            if box.x < self._edge < _right(box):
                self._side_across(name)
            elif box.x >= self._edge and (name in self._old or not self._keeps_to_what_stays(name)):
                self._moving.add(name)

    def _side_across(self, name: str) -> None:
        """Say whether the element called name, which reaches across the place, grows over it or moves."""
        moves, stays = self._sides_held(name)
        if (moves and stays) or any(holder in self._contents[name] for holder in self._holders):
            self._growing.append(name)
        elif moves:
            self._moving.add(name)

    def _card_of(self, name: str) -> str:
        """The card the element called name goes with, when it is the actor of one the map no longer has; else itself."""
        card = name.rpartition("/")[0]
        return card if name in self._old and self._old[name].role == "actor" and card in self._old else name

    def _is_old_bar(self, name: str) -> bool:
        return name in self._old and self._old[name].role in ("epic", "subepic")

    def _sides_held(self, name: str) -> Tuple[bool, bool]:
        """Whether the element called name is drawn round anything that moves, and round anything that stays."""
        within = [part.drawn_id for part in self._contents[name] if part not in self._holders]
        box = self._boxes[name]
        within += [each for each in self._own if each != name and _is_round(box, self._boxes[each])]
        return any(each in self._moving for each in within), any(each not in self._moving for each in within)

    def _reaches_both(self, name: str) -> bool:
        return all(self._sides_held(name))

    def _keeps_to_what_stays(self, name: str) -> bool:
        """Whether the element called name, right of the place, belongs to a card that stays: the one it is drawn round,
        or the nearest one beside it, closer than half a column."""
        if self._contents[name]:
            return all(part.drawn_id not in self._moving for part in self._contents[name])
        box = self._boxes[name]
        beside = [(_gap_between(box, its), part.drawn_id in self._moving) for part in self._fixed if (its := self._boxes[part.drawn_id]).y < box.y + box.h and box.y < its.y + its.h]
        nearest = min(beside, default=(self._bar.epic.story_pitch, True), key=lambda each: (each[0], not each[1]))
        return nearest[0] < self._bar.epic.story_pitch / 2 and not nearest[1]

    def _leftmost_free(self) -> float:
        """Where the bar starts: at its start, or after each card and element that stays and would stand under it."""
        left = self._start
        columns = [part for part in self._fixed if part.drawn_id not in self._moving and part.is_read_by_column]
        bars = [self._boxes[part.drawn_id] for part in self._fixed if part.drawn_id not in self._moving and part.is_bar]
        own = [self._boxes[name] for name in self._own if name not in self._moving and not self._contents[name] and not self._is_old_bar(name)]
        cards = [self._boxes[part.drawn_id] for part in columns]
        read = [(part.read_at(box), _right(box)) for part, box in zip(columns, cards)]
        while True:
            right, pieces = left + self._bar.laid.w, self._pieces(left - self._bar.laid.x, self._downward())
            past = [_right(bar) for bar in bars if bar.x < right and left < _right(bar)]
            past += [end for across, end in read if left <= across < right]
            past += [_right(box) + left - piece.x for box in [*cards, *own] for piece in pieces if box.overlaps(piece)]
            if not past:
                return left
            left = max(past) + self._gap

    def _pieces(self, rightward: float, downward: float) -> List[Box]:
        return [part.reach.shifted(rightward, downward) for part in self._new]

    def _moved_by(self, rightward: float, downward: float) -> float:
        """How far right everything right of the bar moves: just enough for the bar after it to stand as far from it as a
        layout puts it, and for nothing that moves to stand over the bar or its cards."""
        bar, by = self._bar.laid, 0.0
        right = _right(bar) + rightward
        cards = [self._boxes[part.drawn_id] for part in self._fixed if part.drawn_id in self._moving and part.is_read_by_column]
        if self._after is not None:
            by = max(by, right + self._after.laid.x - _right(bar) - self._boxes[self._after.drawn_id].x)
            by = max([by, *(right - card.x for card in cards)])
        moving = cards + [self._boxes[name] for name in self._own if name in self._moving and not self._contents[name]]
        pieces = self._pieces(rightward, downward)
        while True:
            over = [_right(piece) + self._gap - box.x for box in moving for piece in pieces if box.shifted(by, 0).overlaps(piece)]
            if not over:
                return by
            by = max(over)

    def _growth(self, holder: MapPart, right: float, by: float) -> float:
        """How much wider holder, an epic over the new bar, grows: as much as what is right of the bar in it moves, or,
        where the bar is the last in it, enough to reach as far past it as a layout does."""
        if self._after is not None and self._is_under(self._after.epic, holder.epic):
            return by
        return max(0.0, right + _right(holder.laid) - _right(self._bar.laid) - _right(self._boxes[holder.drawn_id]))

    def _is_under(self, epic: Epic, holder: Epic) -> bool:
        while isinstance(epic.parent, Epic):
            epic = epic.parent
            if epic is holder:
                return True
        return False

    def _widen(self, name: str, wider: float) -> None:
        box = self._boxes[name]
        if wider:
            self._boxes[name] = Box(box.x, box.y, box.w + wider, box.h)

    def _move(self, by: float) -> None:
        """Move each part and element right of the bar, with all that is drawn for it or put in it."""
        names = {drawn for part in self._fixed if part.drawn_id in self._moving for drawn in part.drawn_ids} | {name for name in self._own if name in self._moving}
        for name in [name for name in self._boxes if name in names or self._outermost(name) in names]:
            self._boxes[name] = self._boxes[name].shifted(by, 0)

    def _outermost(self, name: str) -> str:
        while name in self._inside:
            name = self._inside[name]
        return name


class RoomForBars:
    """The room each epic and sub-epic new to a drawing people laid out takes on it (*RoomForBar*), the first in the map's
    order first. A bar that stands out of the map's order, or under another bar than its epic's, is placed anew too."""

    def __init__(self, story_map: DiagramStoryMap, held: HeldStoryMap) -> None:
        self._held = held
        self._top = [epic for epic in story_map.epics if isinstance(epic, LaidOutEpic)]
        self._new = list(self._bars_to_place(self._top, None))

    @property
    def others(self) -> FrozenSet[str]:
        """The ids of what the drawing holds that is none of the map's: a person's elements, and what an earlier render
        kept of a map that had more."""
        parts = (part for epic in self._top for each in self._with_those_under(epic) for part in MapPart.every(each))
        return frozenset(self._held.boxes) - {name for part in parts for name in part.drawn_ids}

    @property
    def has_new_bar(self) -> bool:
        return bool(self._new)

    def made(self) -> RoomMade:
        """Make the room, and give each new bar, with its stories and the bars under it, its place."""
        if not self._new:
            return RoomMade(self._held, self._held.boxes, {})
        parts = [part for epic in self._top for each in self._with_those_under(epic) for part in MapPart.every(each)]
        bars = {id(part.epic): part for part in parts if part.is_bar}
        new = [[part for each in self._with_those_under(epic) for part in parts if part.epic is each] for epic in self._new]
        to_place = {name for each in new for part in each for name in part.drawn_ids}
        boxes = {name: box for name, box in self._held.boxes.items() if name not in to_place}
        steps = [RoomForBar(each, self._beside(each[0].epic, bars, boxes), parts, self._held, boxes).make() for each in new]
        cells = {}
        for part in (part for each in new for part in each):
            by = (boxes[part.drawn_id].x - part.reach.x, boxes[part.drawn_id].y - part.reach.y)
            part.place(*by)
            cells[part.drawn_id] = part.cell_at(*by)
        return RoomMade(self._held, boxes, cells, steps)

    def _bars_to_place(self, siblings: List[LaidOutEpic], holder: Optional[DiagramStoryCell]) -> Iterator[LaidOutEpic]:
        """Each epic of siblings the drawing does not hold in its place under holder, and each such epic under the
        others."""
        held = [(epic, cell) for epic in siblings if (cell := self._held.cells.get(epic.drawn_id)) is not None and self._stands_under(cell, holder)]
        in_order = [held[at] for at in _longest_rising([(cell.x,) for _, cell in held])]
        cells = {id(epic): cell for epic, cell in in_order}
        for epic in siblings:
            if id(epic) in cells:
                yield from self._bars_to_place(epic.epics, cells[id(epic)])
            else:
                yield epic

    def _stands_under(self, cell: DiagramStoryCell, holder: Optional[DiagramStoryCell]) -> bool:
        return holder is None or cell.beneath([bar for bar in self._held.bars if bar.depth < cell.depth]) is holder

    def _with_those_under(self, epic: LaidOutEpic) -> List[LaidOutEpic]:
        return [epic, *epic.descendants.epics()]

    def _beside(self, epic: LaidOutEpic, bars: Dict[int, MapPart], boxes: Dict[str, Box]) -> BarsBeside:
        """The bars epic goes between, of those that have their places in boxes."""
        holders: List[MapPart] = []
        before, after, at = None, None, epic
        while at is not None:
            siblings = at.parent.epics if isinstance(at.parent, Epic) else self._top
            place = next(index for index, each in enumerate(siblings) if each is at)
            standing = [(index, bars[id(each)]) for index, each in enumerate(siblings) if each.drawn_id in boxes]
            if at is epic:
                before = next((bar for index, bar in reversed(standing) if index < place), None)
            after = after or next((bar for index, bar in standing if index > place), None)
            at = at.parent if isinstance(at.parent, Epic) else None
            if at is not None:
                holders.append(bars[id(at)])
        return BarsBeside(before, after, holders)


def _right(box: Box) -> float:
    return box.x + box.w


def _is_round(box: Box, other: Box) -> bool:
    """Whether box is drawn round other, the whole of it inside."""
    return box != other and box.x <= other.x and _right(other) <= _right(box) and box.y <= other.y and other.y + other.h <= box.y + box.h


def _gap_between(box: Box, other: Box) -> float:
    """The space across between box and other; 0 where they share a column."""
    return max(0.0, box.x - _right(other), other.x - _right(box))


def _longest_rising(places: List[tuple]) -> List[int]:
    """The indexes of a longest run of places that rise in order, others left out between them."""
    ends: List[tuple] = []
    last: List[int] = []
    before: List[int] = []
    for at, place in enumerate(places):
        length = bisect_left(ends, place)
        before.append(last[length - 1] if length else -1)
        ends[length:length + 1], last[length:length + 1] = [place], [at]
    run, at = [], last[-1] if last else -1
    while at >= 0:
        run.append(at)
        at = before[at]
    return run[::-1]
