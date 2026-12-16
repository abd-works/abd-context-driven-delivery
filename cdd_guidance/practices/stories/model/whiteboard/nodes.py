"""Claude Whiteboard story nodes: the diagram epic and story drawn as board elements, and the story map that saves them
as a ``.whiteboard`` file and reads one back.

A whiteboard reads at a zoom like a Miro board's, so its cards and columns are the Miro sizes. Each element's id names
the node it draws (``epic.<key>``, ``subepic.<depth>.<key>``, ``story.<kind>.<key>``, ``actor.<key>``, ``estimate.epic.<key>`` or
``estimate.subepic.<key>`` for an epic's or a sub-epic's estimate, and ``screen.<key>`` for a screen a story is shown on,
drawn under its card), where the key is
a hash of the node's path, so the same node keeps its id from one render to the next. A board is read back by where
its elements sit, as a drawio map is (``DiagramStoryMap.place_cells``), because people move and restack elements on
a shared board.
"""

from __future__ import annotations

import json
import re
from collections.abc import Collection
from dataclasses import replace
from pathlib import Path
from typing import Dict, FrozenSet, Iterator, List, Optional, Tuple

from harness.graph.drawn_ids import DrawnPaths
from harness.whiteboard import BoardElement, Box, ElementId, KeepsDocumentOnBoard, OtherElement, Section, Shape, Whiteboard, WhiteboardNode

from cdd_guidance.practices.stories.model.diagram_story_map import (
    DiagramEpic,
    DiagramIncrement,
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
from cdd_guidance.practices.stories.model.story_map import Epic, Increment, Story, StoryMap
from cdd_guidance.practices.stories.model.story_map_places import HeldStoryMap, RoomMade, StoryMapDrawnAgain, WordsDrawn
from cdd_guidance.practices.stories.model.thin_slice_places import ThinSlicePlaces
from harness.catalog_generator.git_citation import GitCitation
from harness.guidance.practice_formats import Written
from harness.guidance.rewritten_lines import RewrittenLines
from cdd_guidance.practices.stories.model.markdown.links import StoryMapLinks, unlink

# How high a board draws a line of words and how wide a letter, at the most.
_LINE_HEIGHT, _LETTER_WIDTH = 24, 10

class _BoardStoryNode(WhiteboardNode):
    """A story-map node drawn on a board, keyed by its path from the map's root."""

    @property
    def path_names(self) -> List[str]:
        """The node's names from the map's root down to it, each with the kind of node it names."""
        names: List[str] = []
        node = self
        while node is not None and not isinstance(node, StoryMap):
            names.append(f"{'epic' if isinstance(node, Epic) else 'story'}:{node.name}")
            node = node.parent
        return list(reversed(names))

    def element_id(self, role: str, *parts: str) -> ElementId:
        """This node's element id as role, then parts, then the key its path of names hashes to, said to draw the node
        at its path (*DrawnPaths*)."""
        element = self.own_id(role, *parts)
        DrawnPaths.drawn(str(element), self.read_path, part=role)
        return element

    def own_id(self, role: str, *parts: str) -> ElementId:
        """This node's element id as role, then parts, then the key its path of names hashes to, said to draw nothing."""
        return ElementId.of(role, *self.path_names, length=self.KEY_LENGTH, parts=parts)


class WhiteboardStory(LaidOutStory, _BoardStoryNode):
    """A story card on the story line under its epic: its actor in italics on the first line, then its name. A board
    grows a block too small for its words over its neighbours, so the card is sized for a story name of three lines
    at the board's small text, and cards stand the board's 24 units apart."""

    size = 152
    card_width = size
    """A story card is square, as drawio draws it, and big enough for its actor and a name of three lines."""
    pitch = card_width + 24
    column_pad = 12
    row_y = 280
    actor_height = 0
    actor_gap = 0
    file_link = ""
    """Where the board opens the story's own file, its scenarios or else its acceptance test: the web address its
    checkout's origin shows it at, since a board opens no other link; empty when the story has no file or none is known."""
    screen_links: Tuple[Tuple[str, str], ...] = ()
    """Each screen the story is shown on whose prototype is known, by name, with the web address of that prototype."""
    screen_height = 40
    screen_gap = 8
    """A screen the story is shown on is a small card under its card; reading the board back passes over it."""

    @property
    def drawn_id(self) -> str:
        return str(self.element_id("story", self.story_type.value))

    def draws_card(self, card_id: str) -> bool:
        # Read back from a board, a story draws nothing: its id is only compared.
        return str(self.own_id("story", self.story_type.value)) == card_id

    @property
    def drawn_ids(self) -> List[str]:
        return [str(element.id) for element in self.board_elements()]

    def reach_at(self, card: Box) -> Box:
        return Box(card.x, card.y, card.w, card.h + len(self.screen_links) * (self.screen_height + self.screen_gap))

    def board_box(self) -> Box:
        return Box(self.x, self.y, self.card_width, self.size)

    @property
    def card_text(self) -> str:
        """The card's words: its actor in italics on the first line, when it has one, then its name, linked to its own
        file when it has one."""
        actor = self.actor
        name = f"[{self.name}]({self.file_link})" if self.file_link else self.name
        return f"*{actor}*\n{name}" if actor else name

    def take_links(self, links: StoryMapLinks, citation: GitCitation) -> None:
        """Link the story's name to its own file, where citation's checkout shows it, when links find one, and keep
        each screen it is shown on whose prototype links find, linked there too."""
        path = links.story_path(self)
        self.file_link = citation.blob_url(path) if path is not None else ""
        self.screen_links = tuple((name, citation.blob_url(screen)) for name, screen in links.screen_files(self))

    def board_elements(self) -> List[BoardElement]:
        card = self.board_shape(self.element_id("story", self.story_type.value), kind="rounded", color="yellow", size="small", text=self.card_text)
        return [card, *self._screen_cards()]

    def _screen_cards(self) -> List[BoardElement]:
        """One small card under the story's card for each screen it is shown on, its name linked to the prototype."""
        cards: List[BoardElement] = []
        for order, (name, link) in enumerate(self.screen_links):
            top = self.y + self.size + self.screen_gap + order * (self.screen_height + self.screen_gap)
            cards.append(Shape(ElementId.of("screen", *self.path_names, f"screen:{name}", length=self.KEY_LENGTH), box=Box(self.x, top, self.card_width, self.screen_height),
                               kind="rect", color="white", size="small", text=f"[{name}]({link})"))
        return cards

    RETIRED_COLOR = "red"
    """A story a later increment retires stands out in its lane, so the stories a change replaces show on the spine."""

    @property
    def retired(self) -> bool:
        """Whether an increment of its story map retires this story."""
        return any(retired.name == self.name for increment in self.story_map.increments for retired in increment.retires)

    def lane_card_id(self, lane: ElementId) -> ElementId:
        """The id of this story's card in a thin-slice lane: keyed by the lane too, since the board holds the lanes
        beside the map."""
        return ElementId.of("story", lane.key, self.element_id("story").key, length=self.KEY_LENGTH, parts=(self.story_type.value,))

    def lane_card(self, card: ElementId, increment: Increment, box: Box) -> BoardElement:
        """This story's card in increment's lane of a thin slice, at box, in the retired colour when a later increment
        retires it."""
        # The card draws this story in the increment, at their paths (*DrawnPaths*), so a rename or removal finds it.
        DrawnPaths.drawn(str(card), self.read_path, increment.read_path, part="lane-card")
        return Shape(card, box=box, kind="rounded", color=self.RETIRED_COLOR if self.retired else "yellow", size="small", text=self.card_text)


class WhiteboardEpic(LaidOutEpic, _BoardStoryNode):
    """An epic bar; a sub-epic's bar sits one row lower for each level it is nested, under the epic that holds it."""

    story_class = WhiteboardStory

    tighten = 0
    bar_gap = 8
    """The space left between two bars side by side, so each sub-epic reads as its own."""
    estimate_height = 48
    """A top epic's estimate is a strip above its bar, one line of small text high."""
    first_x = DiagramEpic.left_margin
    epic_spacing = DiagramEpic.gap
    story_pitch = WhiteboardStory.pitch

    @property
    def drawn_id(self) -> str:
        return str(self.element_id("subepic", str(self.depth)) if isinstance(self.parent, Epic) else self.element_id("epic"))

    @property
    def estimate_id(self) -> str:
        return str(self.element_id("estimate", "subepic" if isinstance(self.parent, Epic) else "epic"))

    @property
    def laid_bar(self) -> Box:
        return Box(self.x, self.y, self.width - self.bar_gap, self.height)

    def board_box(self) -> Box:
        return self.bar_box

    def board_elements(self) -> List[BoardElement]:
        drawn: List[BoardElement] = [self.bar()]
        for story in self.stories:
            drawn.extend(story.board_elements())
        for child in self.epics:
            drawn.extend(child.board_elements())
        if (self.estimate or "").strip():
            drawn.append(self._estimate_card())
        return drawn

    def elements_taken_off(self) -> Iterator[str]:
        """The id the estimate of the epic, and of each epic under it, has on a board while it gives one, when it gives
        none."""
        if not (self.estimate or "").strip():
            yield self.estimate_id
        for child in self.epics:
            yield from child.elements_taken_off()

    @property
    def estimate_box(self) -> Box:
        """Above its bar, or, for a sub-epic, on the story line after its last story and sub-epic."""
        if isinstance(self.parent, Epic):
            left, width = self.x + self.columns.filled() * self.story_pitch, (self.columns.diagram_span() - self.columns.filled()) * self.story_pitch
            return Box(left + WhiteboardStory.column_pad, self._story_line_y(), width - (self.story_pitch - WhiteboardStory.card_width), WhiteboardStory.size)
        return Box(self.x, self.y - self.bar_gap - self.estimate_height, min(self.board_box().w, 2 * self.story_pitch), self.estimate_height)

    def _estimate_card(self) -> BoardElement:
        return Shape(ElementId.read(self.estimate_id), box=self.placed_estimate or self.estimate_box, kind="rect", color="white", size="small", text=self.columns.estimate_label())

    def bar(self) -> BoardElement:
        """This epic's bar, or a sub-epic's, over the stories it holds."""
        nested = isinstance(self.parent, Epic)
        return self.board_shape(ElementId.read(self.drawn_id), kind="rounded", color="green" if nested else "purple", size="body", text=self.name)


class _RoomOnBoard:
    """A board people laid out, with the room made on it for new bars: every element where the room puts it, a person's
    own and those an earlier render kept too."""

    def __init__(self, board: str, room: RoomMade, taken_off: FrozenSet[str]) -> None:
        self._saved = json.loads(board)
        self._room = room
        self._taken_off = taken_off

    def text(self) -> str:
        """The board with the room made, every other fact of it as it was."""
        board = Whiteboard.from_text(json.dumps(self._saved))
        changed = {str(element.id): element for element in board.whole_elements if str(element.id) in self._room.changed}
        elements: Dict[str, dict] = {}
        for name in board.order:
            whole = str(board.element(name).whole_id)
            if whole not in changed:
                elements[name] = self._saved["elements"][name]
            elif name == whole:
                elements.update(self._with_room(changed[whole], whole))
        return json.dumps({**self._saved, "order": list(elements), "elements": elements})

    def own_kept(self, drawn: str) -> str:
        """drawn, a board a render drew over this one, with each element that is none of the map's after its own, where
        the room puts it; drawn as it is when none of them moved or grew, since the save puts those back. One the save
        leaves out is left to it: an element the render takes off, and an earlier render's card that the render draws
        again under another id."""
        board, after = json.loads(self.text()), json.loads(drawn)
        again = {element.get("text") for name, element in after["elements"].items() if name not in self._saved["elements"]} - {"", None}
        own = [name for name in board["order"] if self._is_left(ElementId.read(name), after["elements"]) and not (ElementId.read(name).is_given_by_a_render and board["elements"][name].get("text") in again)]
        if not any(str(ElementId.read(name).whole) in self._room.changed for name in own):
            return drawn
        after["elements"].update({name: board["elements"][name] for name in own})
        after["order"] = [*after["order"], *own]
        return json.dumps(after)

    def _is_left(self, name: ElementId, drawn: Dict[str, dict]) -> bool:
        """Whether the render neither drew nor takes off the element called name, or the one it is a piece of."""
        return not {str(name), str(name.whole)} & (drawn.keys() | self._taken_off)

    def _with_room(self, element: BoardElement, whole: str) -> Dict[str, dict]:
        """The records of element, one for each piece a board cuts it in, once the room moved and grew it."""
        rightward, wider = self._room.of(whole)
        if isinstance(element, (Shape, Section)):
            grown = replace(element, box=Box(element.box.x + rightward, element.box.y, element.box.w + wider, element.box.h))
            return {str(piece.id): piece.record for piece in grown.pieces()}
        return {whole: {**element.record, "x": element.record["x"] + rightward, **({"w": element.record["w"] + wider} if wider else {})}}


class WhiteboardStoryMap(KeepsDocumentOnBoard, DiagramStoryMap):
    """Whiteboard story-map I/O. IS the format-typed tree root: render draws it on a board, parse reads one back."""

    suffixes = (Whiteboard.SUFFIX,)
    # Its story map keeps each element where people put it, and places a card new to the board, or one the map moved,
    # among them (*StoryMapDrawnAgain*).
    keeps_story_map_layout = True
    keeps_thin_slice_layout = True
    epic_class = WhiteboardEpic
    increment_class = DiagramIncrement

    def draws_links_from(self, files: List[Path]) -> bool:
        """A board links each story's card, whichever story files it is drawn from."""
        return True

    def draws_links_of(self, model: StoryMap) -> bool:
        return True

    def render(self, canonical: StoryMap, written: Written = Written()) -> str:
        """Draw canonical as a board; the elements a previous board held stay where people put them, while the board
        still reads back as this map. Drawn onto no previous board, every element is laid out afresh and reads back as
        the map by how it was laid out, so the board is not read back. Written in a folder of a checkout with an
        origin, each story's name links to its own file there."""
        return self._drawn_from(canonical, written, "")

    def render_alone(self, canonical: StoryMap, path: str, written: Written = Written()) -> str:
        return self._drawn_from(canonical, written, path)

    def _drawn_from(self, canonical: StoryMap, written: Written, alone: str) -> str:
        """canonical drawn as a board over the board written holds, only its epic at alone when alone names one, whose
        stories alone are linked."""
        drawn = self.copy_of(canonical)
        drawn.alone = alone
        citation = GitCitation.from_branch(written.folder) if written.folder is not None else None
        if citation is not None:
            links = StoryMapLinks(written.folder)
            for story in (story for epic in drawn.drawn_epics for story in epic.descendants.stories()):
                story.take_links(links, citation)
        if not written.previous:
            return drawn.board().drawn_over("")
        drawn.previous = str(written.previous)
        held = self.held_in(drawn.previous)
        # An estimate taken out leaves no element to draw, and the save would put its old one back.
        drawn.taken_off = frozenset(element_id for epic in drawn.drawn_epics for element_id in epic.elements_taken_off() if element_id in held.boxes)
        for element_id in sorted(drawn.taken_off):
            RewrittenLines.note(element_id)
        return StoryMapDrawnAgain(drawn, held).text() if held.cells else drawn.drawn_keeping(frozenset())[0]

    previous = ""
    """The board this map is drawn over, as it stood; empty for none."""
    taken_off: FrozenSet[str] = frozenset()
    """The elements of that board this map takes off, such as the estimate of an epic that has none now."""

    @classmethod
    def held_in(cls, text: str) -> HeldStoryMap:
        """The story map the board text holds, as a render drawn over it finds it; no cell for a board with no epic, such
        as one a person emptied, which is drawn on as a new board is, its other elements kept."""
        board = Whiteboard.from_text(text)
        cells = {str(shape.id): cell for shape in board.shapes if (cell := _BoardCell(shape)).role}
        cells = cells if any(cell.role == "epic" for cell in cells.values()) else {}
        boxes = {str(element.id): place for element in board.whole_elements if (place := _place_seen(element)) is not None}
        words = {str(element.id): said for element in board.whole_elements if str(element.id) not in cells and (said := _words_drawn(element)) is not None}
        return HeldStoryMap(cells, boxes, lambda: cls.held_in(cls().parse(text).save()), words=words)

    room: Optional[RoomMade] = None
    """The room made on that board for new bars; none while it stands as it was."""

    def take_room(self, room: Optional[RoomMade]) -> None:
        self.room = room

    def drawn_keeping(self, fresh: Collection[str]) -> Tuple[str, List[Epic]]:
        roomed = _RoomOnBoard(self.previous, self.room, self.taken_off) if self.room is not None and self.room.changed else None
        board = self.board().drawn_over(roomed.text() if roomed else self.previous, fresh=frozenset(fresh))
        # Read back before what is none of the map's is put on it, since a card the map no longer has is no story of it.
        misplaced = self._epics_misplaced(board, frozenset(Whiteboard.from_text(self.previous).order) - frozenset(fresh))
        return roomed.own_kept(board) if roomed else board, misplaced

    def _epics_misplaced(self, drawn: str, kept: frozenset[str]) -> List[Epic]:
        """Each top epic of this map that has to be laid out afresh on the board drawn: one it reads back otherwise, or
        one of whose cards new to the board, none of the elements kept, stands over another."""
        board = Whiteboard.from_text(drawn)
        otherwise, cards = self._epics_read_otherwise(board), {}
        for epic in self.drawn_epics:
            elements = (board.element(key) for key in self.element_ids([epic]))
            cards[epic.read_path or epic.name] = {str(element.id): element.box for element in elements if isinstance(element, Shape) and _BoardCell(element).is_card}
        overlaid = self._epics_overlaid(cards, kept.__contains__)
        return [epic for epic in self.drawn_epics if epic in otherwise or (epic.read_path or epic.name) in overlaid]

    def _epics_read_otherwise(self, drawn: Whiteboard) -> List[Epic]:
        """Each top epic of this map that the board drawn reads back with other stories, sub-epics, order, actors or
        estimates, as when a story moved was kept where it stood; every top epic when drawn reads back with other top
        epics."""
        read, epics = self.take_board(drawn).epics, self.drawn_epics
        if len(read) != len(epics):
            return list(epics)
        return [epic for epic, back in zip(epics, read) if drawn_shape(epic) != drawn_shape(back)]

    def element_ids(self, epics: List[Epic]) -> frozenset[str]:
        keys: set[str] = set()
        for epic in epics:
            board = Whiteboard()
            board.draw(epic)
            keys.update(board.order)
        return frozenset(keys)

    def board(self) -> Whiteboard:
        board = Whiteboard()
        for epic in self.drawn_epics:
            board.draw(epic)
        return board

    def save(self) -> str:
        return self.board().save()

    def parse(self, text: str, file: str = "") -> "WhiteboardStoryMap":
        """The format-adapter entry point Stories renders through: the story map a board's text holds."""
        return self.take_board(Whiteboard.from_text(text))

    def take_board(self, board: Whiteboard) -> "WhiteboardStoryMap":
        """The story map board draws, read by where its elements sit."""
        cells = [cell for cell in (_BoardCell(element) for element in board.holding({"epic"}, "story-map epic").shapes) if cell.role]
        story_map = WhiteboardStoryMap()
        owners = BarsInColumns(story_map.place_cells(cells))
        for cell in (cell for cell in cells if cell.role == "estimate"):
            owner = cell.estimate_owner(owners)
            if owner is not None:
                owner.node.estimate = cell.estimate
        return story_map

    def save_thin_slice(self) -> str:
        """This map's increments as a board, laid out as drawio lays out its thin slice: one column per sub-epic under
        the epic and sub-epic bars, each column as wide as the most stories any one increment puts in it, and one lane
        per increment stacked below each other, each a single row of its stories under the sub-epic that holds each."""
        return self.render_thin_slice()

    def render_thin_slice(self, written: Written = Written()) -> str:
        """This map's increments drawn as its thin slice over the board written holds, each lane and card where people
        put it while its increment still has it there (*ThinSlicePlaces*), the board in Claude it was published to still
        its board. A lane or card that board held and the increments no longer have is noted as taken off, so the save
        leaves it out."""
        previous = str(written.previous or "")
        before = Whiteboard.from_text(previous) if previous else Whiteboard()
        drawing = _ThinSliceBoard(self, Whiteboard(), before)
        drawing.places.note_placed(lambda headed_as_held: _ThinSliceBoard(headed_as_held(self.copy_of(self).load_thin_slice(previous)), Whiteboard(), Whiteboard()).places)
        board = drawing.board()
        return board.drawn_over(previous, fresh=frozenset(board.order))

    def load_thin_slice(self, text: str) -> "WhiteboardStoryMap":
        """Read a thin-slice board into this map's increments, top lane first, each delivering the map's own stories
        its lane holds, row by row, and return this map."""
        board = Whiteboard.from_text(text)
        lanes = sorted((element for element in board.sections if element.role == "lane"), key=lambda lane: lane.box.y)
        cards = [element for element in board.shapes if element.role == "story"]
        labels = [element for element in board.shapes if element.role == "increment"]
        increments = []
        for lane in lanes:
            names = _names_in_lane(lane, cards)
            increments.append(self.increment_class(_lane_name(lane, labels), len(increments) + 1, self.descendants.stories_named(names)))
        self.increments.refill(increments)
        return self


def _place_seen(element: BoardElement) -> Optional[Box]:
    """Where a person sees element, a note or any other record no practice draws too; none for one with no place."""
    if not isinstance(element, OtherElement):
        return element.place
    edges = [element.record.get(edge, 0) for edge in ("x", "y", "w", "h")]
    return Box(*edges) if "x" in element.record and all(isinstance(edge, (int, float)) for edge in edges) else None


def _words_drawn(element: BoardElement) -> Optional[WordsDrawn]:
    """How the board sets the words of an element a person drew: a container's at its top; any other's at its top or in
    its middle, since the board's records do not say which. None for an element with no words."""
    lines = [line for line in str(element.record.get("text") or "").splitlines() if line.strip()]
    if not lines:
        return None
    return WordsDrawn(len(lines) * _LINE_HEIGHT, max(map(len, lines)) * _LETTER_WIDTH, ("top",) if element.HOLDS_OTHERS else ("top", "middle"))


def _names_in_lane(lane: BoardElement, cards: List[BoardElement]) -> List[str]:
    """The story names of the cards lane holds, row by row."""
    held = sorted((card for card in cards if lane.holds(card)), key=lambda card: (card.box.y, card.box.x))
    return [_BoardCell(card).text for card in held]


def _lane_name(lane: BoardElement, labels: List[BoardElement]) -> str:
    """The increment's name a lane shows: its label's, else the lane's own text."""
    label = next((found for found in labels if lane.holds(found)), None)
    return label.text.strip() if label is not None else lane.text.strip()


class _ThinSliceBoard(ThinSliceSurface):
    """The board a story map's thin slice is drawn on, in the layout every drawn format draws (``ThinSliceLayout``)."""

    LANE_INSET = 24
    LANE_GAP = 24
    LABEL_WIDTH = 200
    """The increment's name sits in a label at the left of its lane, as drawio draws it, and the columns start after it."""
    LANE_ROLES = ("lane", "increment", "story")
    """What a lane's elements draw: the lane, its label and its cards."""
    card_size = WhiteboardStory.size
    lanes_left = WhiteboardEpic.first_x
    lane_height = WhiteboardStory.size + 2 * LANE_INSET
    lane_gap = LANE_GAP
    header_gap = LANE_GAP
    header_inset = WhiteboardEpic.bar_gap

    def __init__(self, story_map: WhiteboardStoryMap, drawing: Whiteboard, before: Whiteboard) -> None:
        self.story_map = story_map
        self.drawing = drawing
        self.left = WhiteboardEpic.first_x + self.LABEL_WIDTH + self.LANE_GAP
        self.layout = ThinSliceLayout(story_map, CardSpacing(WhiteboardStory.pitch, WhiteboardStory.column_pad, self.left))
        # The map's own story of each name, the first in map order, found once for every lane card rather than by a
        # search of the whole map for each (card 2f5349326f11).
        self._stories_by_name = story_map.descendants.stories_by_name()
        self._kept = self._held_on(before)
        self.places = ThinSlicePlaces(self.layout, self._kept, self)
        self._lanes_drawn = 0

    def _held_on(self, before: Whiteboard) -> KeptSlice:
        """The headers, lanes and cards before, the board drawn over, held; a lane wider than a board draws one block is
        held in pieces, each an element of its own."""
        lanes = [name for name in before.order if ElementId.read(name).role in self.LANE_ROLES]
        return KeptSlice({str(element.id): element.box for element in [*before.sections, *before.shapes]}, lanes, [name for name in lanes if ElementId.read(name).role == "story"])

    def header_cell(self, epic: Epic) -> str:
        return str(epic.element_id("subepic", str(epic.depth)) if isinstance(epic.parent, Epic) else epic.element_id("epic"))

    def lane_cell(self, increment: Increment) -> str:
        return str(self._lane_id(increment))

    def card_cell(self, increment: Increment, story: Story) -> str:
        own = self._map_story(story)
        return str(own.lane_card_id(self._lane_id(increment))) if isinstance(own, WhiteboardStory) else f"story.{story.name}"

    def _lane_id(self, increment: Increment) -> ElementId:
        return ElementId.of("lane", f"lane:{increment.name}", length=WhiteboardNode.KEY_LENGTH)

    def board(self) -> Whiteboard:
        self.layout.draw_on(self)
        self._kept.note_taken_off(frozenset(self.drawing.order))
        return self.drawing

    def epic_header(self, epic: Epic, columns: List[ThinSliceColumn]) -> None:
        self._header(epic, self.places.header(columns, DiagramEpic.row_y), "purple")

    def sub_epic_header(self, sub: Epic, columns: List[ThinSliceColumn]) -> None:
        self._header(sub, self.places.header(columns, self.layout.header_y(sub.depth)), "green")

    def _header(self, epic: Epic, box: Box, color: str) -> None:
        self.drawing.add(Shape(ElementId.read(self.header_cell(epic)), box=box, kind="rounded", color=color, size="body", text=epic.name))

    def lane(self, lane: ThinSliceLane, layout: ThinSliceLayout) -> None:
        index = self._lanes_drawn
        self._lanes_drawn += 1
        board, increment, box = self.drawing, lane.increment, self.places.lanes[index]
        lane_id = self._lane_id(increment)
        label = ElementId("increment", lane_id.key)
        # A lane and its label draw the increment, at its path (*DrawnPaths*), so a rename keeps them where people put them.
        DrawnPaths.drawn(str(lane_id), increment.read_path, part="lane")
        DrawnPaths.drawn(str(label), increment.read_path, part="lane-label")
        board.add(Section(lane_id, box=Box(box.x, box.y, self.places.right - box.x, box.h), color="white"))
        board.add(Shape(label, box=Box(box.x + self.LANE_INSET, box.y + self.LANE_INSET, self.LABEL_WIDTH - self.LANE_INSET, WhiteboardStory.size),
                        kind="rounded", color="white", size="body", text=increment.name))
        for card_id, story, card in self.places.cards[index]:
            own = self._map_story(story)
            if isinstance(own, WhiteboardStory):
                board.add(own.lane_card(ElementId.read(card_id), increment, card))

    def _map_story(self, story: Story) -> Story:
        """The map's own whiteboard story of this name, which carries the card's actor and size."""
        return self._stories_by_name.get(story.name, story)


# The roles of the elements a board of a story map is read back by, each by where it stands; a screen card under a story
# is passed over.
BOARD_CELL_ROLES = ("epic", "subepic", "story", "actor", "estimate")


class _BoardCell(DiagramStoryCell):
    """A board shape as a story-map cell: its role, bar depth and story kind from its id, its text, and its box. A
    shape no story map draws has no role."""

    ROLES = BOARD_CELL_ROLES

    def __init__(self, element: BoardElement) -> None:
        super().__init__()
        if element.role not in self.ROLES:
            return
        self.role = element.role
        self.depth = int(element.id.parts[0]) if self.role == "subepic" else -1
        self.kind = element.id.parts[0] if self.role in ("story", "estimate") else ""
        # A bar is named by its key, and an estimate by the key of its epic's bar, the same on both elements.
        self.cell_id = {"epic": element.id.key, "subepic": element.id.key, "estimate": f"{element.id.key}/estimate", "story": str(element.id)}.get(self.role, "")
        lines = [line.strip() for line in element.text.strip().splitlines() if line.strip()]
        actor = re.match(r"^\*([^*].*)\*$", lines[0]) if self.role == "story" and len(lines) > 1 else None
        self.actor = actor.group(1).strip() if actor else ""
        self.text = unlink(" ".join(lines[1:] if actor else lines))
        self.x, self.y, self.width, self.height = element.box.x, element.box.y, element.box.w, element.box.h

    @property
    def is_card(self) -> bool:
        """Whether this is a story's card or a sub-epic's estimate, which stand side by side on the story line."""
        return self.role == "story" or (self.role == "estimate" and self.kind != "epic")

    def estimate_owner(self, owners: BarsInColumns) -> Optional[DiagramStoryCell]:
        """The epic or sub-epic among owners whose estimate this cell is: for the strip above a top epic's bar, the top
        epic its id names, else the one it stands over."""
        if self.kind != "epic":
            return self.owner_among(owners, across=self.x)
        epics = [owner for owner in owners.cells if owner.depth < 0]
        return next((epic for epic in epics if self.cell_id == f"{epic.cell_id}/estimate"), None) or self.beneath(epics, across=self.x)
