"""StoryMapPlaces and StoryMapDrawnAgain. Where each card of a story map is drawn over a drawing people laid out: every
card and bar the drawing held where it stood, and only a card the drawing does not hold in its place put in the first
free place of its epic."""

from __future__ import annotations

from bisect import bisect_left
from typing import Callable, Dict, List, NamedTuple, Optional, Set, Tuple

from cdd_guidance.practices.stories.model.diagram_story_map import BarsInColumns, DiagramStoryCell, DiagramStoryMap, LaidOutEpic, LaidOutStory
from cdd_guidance.practices.stories.model.story_map import Epic, Story
from cdd_guidance.practices.stories.model.taken_places import TakenPlaces
from harness.guidance.practice_formats import PartDrawnWhole
from harness.whiteboard import Box


class HeldStoryMap(NamedTuple):
    """The story map drawing a render is drawn over, as it stood: the cell of each bar, card, actor and estimate it held,
    by its id, the box of every element, a person's own too, and the drawing a render makes of the map it reads back as,
    with no drawing before it."""

    cells: Dict[str, DiagramStoryCell]
    boxes: Dict[str, Box]
    laid_out: "Callable[[], HeldStoryMap]"

    @property
    def places(self) -> List[tuple]:
        """Where its cells stand, whichever node each draws."""
        return sorted((cell.role, cell.x, cell.y, cell.width, cell.height) for cell in self.cells.values())


class StoryMapDrawnAgain:
    """A story map drawn over a drawing that held it before an edit (*HeldStoryMap*). Each card stays where it stood, and
    the cards the drawing does not hold in their place are put among them (*StoryMapPlaces*). A drawing that stands as a
    render lays it out holds no place a person chose, so it is laid out again, each sub-epic's cards side by side."""

    def __init__(self, story_map: DiagramStoryMap, held: HeldStoryMap) -> None:
        self._map = story_map
        self._held = held

    def text(self) -> str:
        """The drawing: a map whose one epic is drawn alone and that has to be laid out whole is refused
        (*PartDrawnWhole*)."""
        drawn, misplaced = self._map.drawn_keeping(frozenset())
        places = StoryMapPlaces(self._map, self._held)
        if not misplaced and not places.has_new_card:
            return drawn
        if self._held.laid_out().places == self._held.places:
            return self._laid_out()
        placed = places.placed()
        if placed is not None:
            among_them, astray = self._map.drawn_keeping(placed)
            if not astray:
                return among_them
            places.take_back()
        return drawn if not misplaced else self._epics_laid_out(misplaced)

    def _epics_laid_out(self, misplaced: List[Epic]) -> str:
        """The drawing with the top epics misplaced laid out afresh, as one with a sub-epic new to the drawing is, or
        every epic when those then stand over the others."""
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
    every other card stays. None of this places a bar the drawing does not hold."""

    # How many places down are tried below a card before the story after it is placed again too.
    _MOST_TRIED = 200

    def __init__(self, story_map: DiagramStoryMap, held: HeldStoryMap) -> None:
        self._held = held
        self._top = [epic for epic in story_map.drawn_epics if isinstance(epic, LaidOutEpic)]
        self._epics: List[LaidOutEpic] = [each for epic in self._top for each in [epic, *epic.descendants.epics()]]
        self._bars = [cell for cell in held.cells.values() if cell.role in ("epic", "subepic")]
        self._loose = {id(story) for epic in self._epics for story in self._out_of_place(epic)}
        self._pitch = story_map.story_class.pitch
        self._taken = TakenPlaces(self._pitch, [])

    @property
    def has_new_card(self) -> bool:
        return any(story.drawn_id not in self._held.cells for epic in self._epics for story in epic.stories) or any(self._estimate_is_new(epic) for epic in self._epics)

    def placed(self) -> Optional[frozenset[str]]:
        """Give each card out of place its place, and each bar the width it needs (``LaidOutStory.placed``,
        ``LaidOutEpic.placed_bar`` and ``placed_estimate``); the id of every element placed so, or none when the drawing
        does not hold a bar of the map, whose place only a layout gives."""
        if any(epic.drawn_id not in self._held.cells for epic in self._epics):
            return None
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

    def _out_of_place(self, epic: LaidOutEpic) -> List[LaidOutStory]:
        """The fewest stories of epic to place again for the drawing to read its stories in order: each it does not hold
        under epic's bar, and each that stands before one it should follow."""
        bars = BarsInColumns(self._bars)
        held = [(story, cell) for story in epic.stories if (cell := self._held.cells.get(story.drawn_id)) is not None]
        under = [(story, (cell.x, cell.y)) for story, cell in held if (bar := cell.owner_among(bars)) is not None and bar is self._held.cells.get(epic.drawn_id)]
        in_order = {id(under[at][0]) for at in _longest_rising([place for _, place in under])}
        return [story for story in epic.stories if id(story) not in in_order]

    def _estimate_is_new(self, epic: LaidOutEpic) -> bool:
        return bool((epic.estimate or "").strip()) and epic.estimate_id not in self._held.cells

    def _place_cards(self) -> Optional[Story]:
        """Place each story out of place and each new estimate, in the map's order; the story that stands where the one
        before it has to go, when one does, with which every card is placed again."""
        moved = {drawn for epic in self._epics for story in epic.stories if id(story) in self._loose for drawn in story.drawn_ids}
        bars = {id(bar) for bar in self._bars}
        self._taken = TakenPlaces(self._pitch, [box for name, box in self._held.boxes.items() if name not in moved and id(self._held.cells.get(name)) not in bars])
        for epic in self._epics:
            for story in epic.stories:
                story.placed = None
            for at, story in enumerate(epic.stories):
                if id(story) not in self._loose:
                    continue
                after = next((each for each in epic.stories[at + 1:] if id(each) not in self._loose), None)
                story.placed = self._place_of(story, epic, epic.stories[at - 1] if at else None, after)
                if story.placed is None:
                    return after
                self._taken.append(story.reach_at(story.placed))
        for epic in self._epics:
            if self._estimate_is_new(epic):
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
        return story.placed or self._held.cells[story.drawn_id].box

    def _stands_under_another(self, place: Box, epic: LaidOutEpic) -> bool:
        """Whether place, beside a card of epic, reaches under a bar that is neither epic's nor over it, which would read
        it as its own."""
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
        left, top = (beside.x, beside.y) if last is None else (last.x, last.y)
        room = bar.x + bar.width - self._inset(epic) - left
        below = Box(left, top, min(laid.w, room if room > epic.story_class.size / 2 else epic.story_class.size), laid.h)
        while self._taken.overlaps(below):
            below = Box(below.x, below.y + epic.story_pitch, below.w, below.h)
        return below

    def _grow(self, epic: LaidOutEpic) -> Box:
        """Give epic's bar, and each under it, the place it had and the width that covers the cards placed under it."""
        bar, inset = self._held.cells[epic.drawn_id].box, self._inset(epic)
        placed = [story.placed for story in epic.stories if story.placed]
        if epic.placed_estimate is not None and isinstance(epic.parent, Epic):
            placed.append(epic.placed_estimate)
        ends = [box.x + box.w + inset for box in placed]
        ends += [grown.x + grown.w for child in epic.epics if (grown := self._grow(child)).w > self._held.cells[child.drawn_id].width]
        epic.placed_bar = Box(bar.x, bar.y, max([bar.w, *(end - bar.x for end in ends)]), bar.h)
        return epic.placed_bar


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
