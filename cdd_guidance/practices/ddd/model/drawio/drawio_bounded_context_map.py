"""DrawIO channel — the bounded-context map and the aggregate view, drawn and read as Clean Engineering's draw.io diagram.

The drawn map (`ddd.model.drawn.drawn_map`) draws the map as Clean Engineering modules; this channel puts its cells in front
of draw.io's module, whose cell style names its kind. The map is itself the draw.io diagram, so it draws itself;
reading a drawing builds each cell as the cell type its style names, and each cell reads itself into the map.

The aggregate view (model fidelity) is one page of class cards laid out as the model fidelity lays an aggregate out:
each aggregate a container titled with its name, holding its root, whose card carries the repository below the root's
operations, and the entities and values it owns; each bounded context a larger container round its aggregates', titled
with the context's name and owner. The containers lie behind the cards on the page itself, so every card keeps its
place on the page, and reads back by the module its style names, whatever container it is drawn in.
"""

from __future__ import annotations

import html
from typing import Dict, Iterable, List, Tuple
from xml.etree import ElementTree as ET

from harness.graph.drawn_ids import DrawnPaths
from harness.drawio import DrawioPage
from harness.whiteboard import Box

from cdd_guidance.practices.clean_engineering.model import Module, module_path_in
from cdd_guidance.practices.clean_engineering.model.diagram.class_layout import CardPlacement, DiagramArrow
from cdd_guidance.practices.clean_engineering.model.diagram.class_view import ClassViewPage, cell_slug
from cdd_guidance.practices.clean_engineering.model.diagram.diagram_node import DiagramClass
from cdd_guidance.practices.clean_engineering.model.diagram.geometry import flowed
from cdd_guidance.practices.clean_engineering.model.drawio.diagram_node import DrawIOModule
from cdd_guidance.practices.clean_engineering.model.drawio.drawio_class_model import (
    ClassDiagramPageWriter,
    ClassDiagramWriter,
    DrawIOCleanEngineeringModel,
    HeldPage,
)
from cdd_guidance.practices.ddd.model.drawn.drawn_map import MODULES_TITLE_ENDING, AggregateCell, ContextCell, DrawnBoundedContextMap
from cdd_guidance.practices.ddd.model.drawn.kept_frames import AggregateFrame, FrameRoom, KeptFrames
from cdd_guidance.practices.ddd.model.nodes import BoundedContextMap, aggregate_cell_id
from harness.guidance.practice_formats import Written

# The room between a container's edge and what it holds, and the room above that for its title.
CONTAINER_INSET = 30
CONTAINER_TITLE_ROOM = 30
# The room between two containers, side by side or one under the other, wide enough for the arrows that run between.
CONTAINER_GAP = 80
# How wide a row of aggregates in a context, or of contexts on the page, runs before the next row starts below it.
CONTAINER_ROW_WIDTH = 2400
# Where the first context's container stands from the page's top-left corner.
PAGE_MARGIN = 40


class DrawIOContextCell(ContextCell, DrawIOModule):
    """A bounded context on the map: a module whose cell style names its kind (`kind=boundedContext;`)."""

    KIND = "boundedContext"


class DrawIOAggregateCell(AggregateCell, DrawIOModule):
    """An aggregate on the map: a module nested in its context's module (`kind=aggregate;`)."""

    KIND = "aggregate"


_CONTAINER_STYLE = "rounded=1;arcSize=2;whiteSpace=wrap;html=1;verticalAlign=top;align=left;spacingLeft=10;spacingTop=4;fontStyle=1;"
# A container's style names its kind as the map's cells do; its colours are none a modules view's cells are drawn in,
# so a reader never takes the aggregate view for a modules view.
CONTEXT_STYLE = f"{_CONTAINER_STYLE}fontSize=14;fillColor=#f5f5f5;strokeColor=#666666;kind={DrawIOContextCell.KIND};"
AGGREGATE_STYLE = f"{_CONTAINER_STYLE}fontSize=12;fillColor=#ffffff;strokeColor=#999999;dashed=1;kind={DrawIOAggregateCell.KIND};"


class _AggregateCards:
    """One aggregate's cards, laid out together by the shared placement, and moved as one to where its container
    stands."""

    def __init__(self, page: ClassViewPage, arrows: List[DiagramArrow]) -> None:
        self.cards = page.cards(arrows)
        CardPlacement(list(self.cards.values()), arrows).place()

    def size(self) -> Tuple[float, float]:
        """The width and height its container fills: its cards, inset from the container's edges, under its title."""
        container = _round(_bounds(card.geometry for card in self.cards.values()))
        return (container.w, container.h)

    def move_to(self, left: float, top: float) -> None:
        """Move the cards so their container's top-left corner stands at (left, top)."""
        container = _round(_bounds(card.geometry for card in self.cards.values()))
        for card in self.cards.values():
            card.geometry = card.geometry.shifted(left - container.x, top - container.y)


class _ContextCards:
    """One bounded context's aggregates, their containers side by side in rows inside the context's container."""

    def __init__(self, aggregates: List[_AggregateCards]) -> None:
        self.aggregates = aggregates
        self._corners = flowed([item.size() for item in aggregates], CONTAINER_ROW_WIDTH, CONTAINER_GAP)

    def size(self) -> Tuple[float, float]:
        """The width and height its container fills: its aggregates' containers, inset from its edges, under its title."""
        right = max(left + item.size()[0] for item, (left, _top) in zip(self.aggregates, self._corners))
        bottom = max(top + item.size()[1] for item, (_left, top) in zip(self.aggregates, self._corners))
        container = _round(Box(0, 0, right, bottom))
        return (container.w, container.h)

    def move_to(self, left: float, top: float) -> None:
        """Move its aggregates so its container's top-left corner stands at (left, top)."""
        for item, (x, y) in zip(self.aggregates, self._corners):
            item.move_to(left + CONTAINER_INSET + x, top + CONTAINER_INSET + CONTAINER_TITLE_ROOM + y)


# The room between a container and the cards it holds.
_ROOM = FrameRoom(CONTAINER_INSET, CONTAINER_INSET + CONTAINER_TITLE_ROOM, CONTAINER_INSET)


class AggregateViewPage(ClassDiagramPageWriter):
    """The aggregate view's one page: each aggregate's cards laid out together inside a container titled with the
    aggregate's name, and the aggregates of one bounded context inside a larger container titled with the context's
    name and owner. Arrows between aggregates run in the room between the containers."""

    def laid_out(self, positions: Dict[str, Tuple[float, float]]) -> Tuple[Dict[str, DiagramClass], List[DiagramArrow]]:
        """Every card placed in its aggregate's container and its context's, keeping those a person already placed at
        positions; and the arrows between them, not yet routed."""
        arrows = self._arrows()
        contexts = [
            _ContextCards([_AggregateCards(ClassViewPage(self._writer, module, shows_imports=False), arrows) for module in modules])
            for modules in self._modules_by_context().values()
        ]
        corners = flowed([item.size() for item in contexts], CONTAINER_ROW_WIDTH, CONTAINER_GAP)
        for item, (left, top) in zip(contexts, corners):
            item.move_to(PAGE_MARGIN + left, PAGE_MARGIN + top)
        placed = {cell_id: card for item in contexts for aggregate in item.aggregates for cell_id, card in aggregate.cards.items()}
        cards = {cell_id: placed[cell_id] for cell_id in self._writer.classes_by_cell if cell_id in placed}
        self._keep_placed(cards, positions)
        return cards, arrows

    def enclose(self, root_el: ET.Element, cards: Dict[str, DiagramClass]) -> None:
        """A container round each aggregate's cards, and round each bounded context's aggregates' containers; on a page
        whose frames the render moved, none smaller than the drawing had it."""
        page = DrawioPage("", root_el)
        frames = self._frames if self._writer.channel.has_moved_frames else {}
        for context_labels, modules in self._modules_by_context().items():
            held = [(module, [cards[cell_id].geometry for cell_id in self._cell_ids_of(module) if cell_id in cards]) for module in modules]
            aggregates = [(module, _with(frames.get(aggregate_cell_id(module.name)), _round(_bounds(boxes)))) for module, boxes in held if boxes]
            if not aggregates:
                continue
            context_id = _context_cell_id(context_labels)
            DrawnPaths.drawn_round(context_id, [path for module, _box in aggregates for path in self._paths_of(module, cards)], "context", above=2)
            page.add(context_id, " · ".join(context_labels), CONTEXT_STYLE, _with(frames.get(context_id), _round(_bounds(box for _module, box in aggregates))))
            for module, box in aggregates:
                DrawnPaths.drawn_round(aggregate_cell_id(module.name), self._paths_of(module, cards), "aggregate")
                page.add(aggregate_cell_id(module.name), module_path_in(module.name)[-1], AGGREGATE_STYLE, box)

    def _paths_of(self, module: Module, cards: Dict[str, DiagramClass]) -> List[str]:
        """The path of the building block each card of module's classes is drawn for; empty for one drawn for none."""
        return [getattr(cards[cell_id], "node_path", "") for cell_id in self._cell_ids_of(module) if cell_id in cards]

    def _modules_by_context(self) -> Dict[Tuple[str, ...], List[Module]]:
        """Each aggregate's module, by the labels of the bounded contexts that hold it, in the model's order."""
        grouped: Dict[Tuple[str, ...], List[Module]] = {}
        for module in self._writer.named_modules:
            grouped.setdefault(tuple(module_path_in(module.name)[:-1]), []).append(module)
        return grouped

    def _cell_ids_of(self, module: Module) -> List[str]:
        return [self._writer.cell_ids[id(oclass)] for oclass in module.classes]

    def _keep_placed(self, cards: Dict[str, DiagramClass], positions: Dict[str, Tuple[float, float]]) -> None:
        """Cards a person already placed stay where they left them, as large as they made them. A card new to an aggregate the drawing frames, or
        moved to it from another's frame, stands in that frame, made taller for it (*KeptFrames*); any other new one
        stands below them all, as laid out."""
        if not any(cell_id in positions for cell_id in cards):
            return
        for cell_id in cards:
            if cell_id in positions:
                drawn, held = cards[cell_id].geometry, self._writer.held_boxes.get(cell_id, cards[cell_id].geometry)
                cards[cell_id].geometry = Box(*positions[cell_id], max(drawn.w, held.w), max(drawn.h, held.h))
        self._frames = self._frames_held()
        held = {**self._frames, **{cell_id: card.geometry for cell_id, card in cards.items() if cell_id in positions}}
        moved = KeptFrames(self._aggregate_frames(), held, {cell_id: card.geometry for cell_id, card in cards.items()}, _ROOM).moved()
        self._writer.channel.has_moved_frames = bool(moved)
        self._frames.update({frame: box for frame, box in moved.items() if frame in self._frames})
        for cell_id in cards:
            cards[cell_id].geometry = moved.get(cell_id, cards[cell_id].geometry)
        placed = [card for cell_id, card in cards.items() if cell_id in positions or cell_id in moved]
        _stand_below(placed, [card for cell_id, card in cards.items() if cell_id not in positions and cell_id not in moved])

    def _aggregate_frames(self) -> List[AggregateFrame]:
        return [
            AggregateFrame(aggregate_cell_id(module.name), _context_cell_id(labels), tuple(self._cell_ids_of(module)))
            for labels, modules in self._modules_by_context().items() for module in modules
        ]

    def _frames_held(self) -> Dict[str, Box]:
        """The box of each aggregate's and each context's container on the drawing drawn over."""
        boxes = self._writer.held_boxes
        return {name: boxes[name] for each in self._aggregate_frames() for name in (each.frame, each.context) if name in boxes}


def _with(held: "Box | None", drawn: Box) -> Box:
    """The box round both held, a container as the drawing has it, and drawn; drawn alone for none."""
    return drawn if held is None else _bounds([held, drawn])


def _stand_below(placed: List[DiagramClass], new: List[DiagramClass]) -> None:
    """Move the new cards, as laid out among themselves, to stand below the cards a person placed."""
    if not new:
        return
    bottom = max(card.geometry.y + card.geometry.h for card in placed)
    top = min(card.geometry.y for card in new)
    for card in new:
        card.geometry = card.geometry.shifted(0, bottom + CONTAINER_GAP - top)


def _context_cell_id(labels: Iterable[str]) -> str:
    """The id of the container drawn round the aggregates of the context whose place labels name."""
    return f"context-{cell_slug(' · '.join(labels))}"


def _bounds(boxes: Iterable[Box]) -> Box:
    """The smallest box round every one of boxes."""
    boxes = list(boxes)
    left = min(box.x for box in boxes)
    top = min(box.y for box in boxes)
    return Box(left, top, max(box.x + box.w for box in boxes) - left, max(box.y + box.h for box in boxes) - top)


def _round(box: Box) -> Box:
    """The container drawn round box: inset from it on every side, with room for its title above."""
    return Box(
        box.x - CONTAINER_INSET, box.y - CONTAINER_INSET - CONTAINER_TITLE_ROOM,
        box.w + 2 * CONTAINER_INSET, box.h + 2 * CONTAINER_INSET + CONTAINER_TITLE_ROOM,
    )


class AggregateViewDiagram(ClassDiagramWriter):
    """The aggregate view drawn in draw.io: every aggregate on one page, so each bounded context's container holds
    every aggregate it has, however many classes the model holds. The page is named for the domain model it draws."""

    single_page = ("Domain Model", "domain-model")
    # The box of each cell of the page drawn over, by the id the cell has now; none when no page is.
    held_boxes: Dict[str, Box] = {}

    def _held_by_ids_now(self, drawn: "ClassDiagramPage | None") -> HeldPage:
        now = self._ids_now_of_held() if drawn is not None else {}
        self.held_boxes = {now.get(cell, cell): box for cell, box in drawn.page.boxes().items()} if drawn is not None else {}
        return super()._held_by_ids_now(drawn)

    @property
    def on_one_page(self) -> bool:
        return True

    @property
    def own_pages(self) -> List[Tuple[str, str]]:
        """Only the page named for the domain model: an aggregate is not a page of its own, so a page a person named
        as one of the aggregates is never drawn over."""
        return [self.single_page]

    @property
    def page_type(self) -> type:
        return AggregateViewPage


class DrawIOBoundedContextMap(DrawnBoundedContextMap, DrawIOCleanEngineeringModel):
    """The `drawio` format: the map as a Clean Engineering draw.io diagram. Its contexts and aggregates are drawn as
    its own modules, which it renders as itself; at model fidelity, its aggregate view (*AggregateViewDiagram*)."""

    context_cell_type = DrawIOContextCell
    aggregate_cell_type = DrawIOAggregateCell
    module_cell_types = (DrawIOContextCell, DrawIOAggregateCell, DrawIOModule)
    class_diagram_type = AggregateViewDiagram
    # Whether the last render made a frame of the drawing it drew over larger, and so placed every cell itself.
    has_moved_frames = False

    def render(self, canonical: BoundedContextMap, written: Written = Written()) -> str:
        """The aggregate view when the map's aggregates hold class cards (model fidelity); otherwise the map. The cards a
        person placed on previous, the drawing this one replaces, stay where they are."""
        self.has_moved_frames = False
        self.draw(canonical)
        return DrawIOCleanEngineeringModel.render(self, self, written)

    def _read_title(self, cell: ET.Element) -> None:
        """The map's own name, from the title it was drawn under; a modules view's title names its system instead."""
        super()._read_title(cell)
        if cell.get("id") == "title" and not self._names_the_modules_title(cell):
            self.title = html.unescape(cell.get("value", "")).strip()

    def _names_the_modules_title(self, cell: ET.Element) -> bool:
        return html.unescape(cell.get("value", "")).rstrip().endswith(MODULES_TITLE_ENDING)

    def parse(self, text: str, file: str = "") -> "DrawIOBoundedContextMap":
        """Read a drawing into this map, and return it."""
        DrawIOCleanEngineeringModel.parse(self, text)
        self.read_drawing()
        return self
