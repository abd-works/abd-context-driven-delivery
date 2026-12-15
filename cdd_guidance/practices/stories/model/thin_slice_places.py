"""ThinSlicePlaces. Where each header, lane and story card of a thin slice is drawn in every drawn format, over the
drawing it replaces: the layout a person gave its lanes and cards kept, each lane's cards in their increment's order."""

from __future__ import annotations

import itertools
import math
from typing import Dict, Iterable, List, NamedTuple, Optional, Tuple

from cdd_guidance.practices.stories.model.diagram_story_map import DiagramEpic, KeptSlice, ThinSliceColumn, ThinSliceLayout, ThinSliceSurface
from cdd_guidance.practices.stories.model.story_map import Increment, Story
from harness.whiteboard import Box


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
        return any(self._overlap(place, card) for card in itertools.chain(near, self._wide))

    def _overlap(self, place: Box, card: Box) -> bool:
        return place.x < card.x + card.w and card.x < place.x + place.w and place.y < card.y + card.h and card.y < place.y + place.h

    def _reach(self, start: float, length: float) -> range:
        """The squares along one side from start to start and length, whichever way length runs."""
        low, high = min(start, start + length), max(start, start + length)
        return range(math.floor(low / self._pitch), math.floor(high / self._pitch) + 1)


class _ColumnAt(NamedTuple):
    """Where a thin slice's column is laid out: its index among the layout's columns, where it starts, and how wide the
    layout makes it."""

    index: int
    x: float
    width: float


class ThinSlicePlaces:
    """Where each header, lane and story card of a thin slice is drawn, over the thin slice drawing it replaces
    (*KeptSlice*), for the surface a format draws it on (*ThinSliceSurface*). The headers always follow the layout,
    column after column left to right, so a header the drawing held where the map no longer puts it never overlaps
    another or stretches past its stories. A lane the drawing held keeps its height and stands where it stood, moved down
    only as far as the header rows and the lane above it need, and is as wide as the columns. A card the drawing held
    inside its column and lane keeps its place in them, since a person may have stacked the cards of a lane made taller
    by hand, so long as it still stands inside its column as laid out now; any other card takes the first free place in
    its column in its lane. The cards of a lane's column then stand in the order its increment delivers their stories
    (``_in_order``). With no drawing before it, this is the layout's own: one row of cards in each lane, each column as
    wide as its fullest lane."""

    def __init__(self, layout: ThinSliceLayout, kept: KeptSlice, surface: ThinSliceSurface) -> None:
        self._layout = layout
        self._kept = kept
        self._surface = surface
        self._spacing = layout.spacing
        self._counted: Dict[str, Dict[str, int]] = {}
        self._kept_lanes: List[Optional[Box]] = [kept.box_of(surface.lane_cell(lane.increment)) for lane in layout.lanes]
        self.lanes: List[Box] = self._laid_lanes(layout.headers_bottom + surface.header_gap)
        self._named = [self._named_cards(column) for column in range(len(layout.columns))]
        self._taken = _TakenPlaces(self._spacing.pitch, [])
        self.cards: List[List[Tuple[str, Story, Box]]] = [[] for _ in layout.lanes]
        self.columns: List[Box] = self._laid_columns()
        for lane, cards in zip(layout.lanes, self.cards):
            # Written in the increment's order across its columns too, which a format read in its cells' order keeps.
            places = {id(story): place for place, story in enumerate(lane.increment.stories)}
            cards.sort(key=lambda card: places[id(card[1])])

    @property
    def right(self) -> float:
        """Where the last column ends."""
        return max((column.x + column.w for column in self.columns), default=self._spacing.left)

    def header(self, columns: List[ThinSliceColumn], y: float) -> Box:
        """The header over columns, at y: from the first one's start to the last one's end, short of the next."""
        boxes = [self.columns[self._layout.columns.index(column)] for column in columns]
        return Box(boxes[0].x, y, boxes[-1].x + boxes[-1].w - self._surface.header_inset - boxes[0].x, DiagramEpic.bar_height)

    def _laid_lanes(self, top: float) -> List[Box]:
        """Each lane's box: where the drawing had its background, at the height it had, else below the lane before
        it; never above the lane before it or the header rows. Every lane is drawn as wide as the columns."""
        lanes: List[Box] = []
        for kept in self._kept_lanes:
            box = Box(self._surface.lanes_left, max(kept.y, top), 0, kept.h) if kept else Box(self._surface.lanes_left, top, 0, self._surface.lane_height)
            lanes.append(box)
            top = box.y + box.h + self._surface.lane_gap
        return lanes

    def _named_cards(self, column: int) -> List[List[Tuple[str, Story]]]:
        """The cards each lane puts in the column, in its increment's order: each its cell id and its story."""
        return [[(self._card_id(lane.increment, story), story) for story in lane.stories.get(column, [])] for lane in self._layout.lanes]

    def _laid_columns(self) -> List[Box]:
        """Each column's box, left to right, each straight after the one before, as wide as the layout makes it or
        wider when the cards it holds need it."""
        columns: List[Box] = []
        x = self._spacing.left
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
        kept = [{cell_id: box for cell_id, _ in cards if (box := self._kept_card(cell_id, lane, at)) is not None} for lane, cards in enumerate(named)]
        for boxes in kept:
            self._taken.extend(boxes.values())
        end = at.x + at.width
        for lane, cards in enumerate(named):
            free = [self._free_place(at, self.lanes[lane]) for cell_id, _ in cards if cell_id not in kept[lane]]
            for (cell_id, story), box in zip(cards, self._in_order(self._first_place(at, self.lanes[lane]), kept[lane], free)):
                self.cards[lane].append((cell_id, story, box))
                end = max(end, box.x + box.w + self._spacing.gap)
        return end

    def _in_order(self, first: Box, kept: Dict[str, Box], free: List[Box]) -> List[Box]:
        """The places of a lane's cards in one column, whose first card place is first, for the stories in their
        increment's order: those the drawing had its cards in (kept), in the order it listed them, and those free to the
        cards new to it. While the stories are in the order the drawing had them, each card keeps its own place, however
        a person arranged them; a story moved before another takes its place, and the cards between move along. The
        place free to a new card goes in among them, left to right, when every card stands where the layout puts one, in
        the order listed; where a person arranged them it comes last, so none of theirs moves."""
        listed = [kept[cell_id] for cell_id in sorted(kept, key=self._kept.cards.__getitem__)]
        laid_out = all(box.y == first.y and (box.x - first.x) % self._spacing.pitch == 0 for box in listed)
        across = sorted(listed, key=lambda box: box.x)
        return sorted([*listed, *free], key=lambda box: box.x) if laid_out and listed == across else [*listed, *free]

    def _kept_card(self, cell_id: str, lane: int, at: _ColumnAt) -> Optional[Box]:
        """Where the card the drawing held as cell_id stands now: as far into its column, now where at lays it out, and
        its lane as it stood in the drawing's; none for a card the drawing did not hold, held outside its column or
        lane, or that would stand past the column's width now, which the layout sets and a card never stretches."""
        x, width = at.x, at.width
        card, before = self._kept.card(cell_id), self._kept_lanes[lane]
        header = self._kept.box_of(self._surface.header_cell(self._layout.columns[at.index].node))
        if card is None or header is None or before is None:
            return None
        if not (header.x <= card.x and before.y <= card.y and card.y + card.h <= before.y + before.h):
            return None
        place = Box(x + card.x - header.x, self.lanes[lane].y + card.y - before.y, card.w, card.h)
        return place if place.x + place.w <= x + width and place.y + place.h <= self.lanes[lane].y + self.lanes[lane].h else None

    def _card_id(self, increment: Increment, story: Story) -> str:
        """The id of a story's card in an increment's lane; a story the lane holds again takes the next number."""
        cell_id = self._surface.card_cell(increment, story)
        counted = self._counted.setdefault(increment.name, {})
        count = counted[cell_id] = counted.get(cell_id, 0) + 1
        return cell_id + (f"-{count}" if count > 1 else "")

    def _free_place(self, at: _ColumnAt, lane: Box) -> Box:
        """The first place in the column where at lays it out, within lane, that no card stands in, now taken: along
        each row the lane is tall enough for, then on along its first row past the column's right edge, which the column
        then grows to."""
        size, pitch, first = self._surface.card_size, self._spacing.pitch, self._first_place(at, lane)
        rows = max(1, int((lane.y + lane.h - first.y - size) // pitch) + 1)
        across = max(1, int((at.width - self._spacing.gap - size) // pitch) + 1)
        inside = (self._place(first, row, along) for row in range(rows) for along in range(across))
        beyond = (self._place(first, 0, along) for along in itertools.count(across))
        free = next(place for place in itertools.chain(inside, beyond) if not self._taken.overlaps(place))
        self._taken.append(free)
        return free

    def _first_place(self, at: _ColumnAt, lane: Box) -> Box:
        """Where the layout puts the first card of the column where at lays it out, within lane."""
        size = self._surface.card_size
        return Box(at.x + self._spacing.gap, lane.y + (self._surface.lane_height - size) // 2, size, size)

    def _place(self, first: Box, row: int, along: int) -> Box:
        """The card place along steps along row of the column whose first card place is first."""
        return Box(first.x + along * self._spacing.pitch, first.y + row * self._spacing.pitch, first.w, first.h)
