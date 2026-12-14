"""Claude Whiteboard channel — the bounded-context map and the aggregate view, drawn and read as Clean Engineering's
whiteboard, as the drawio channel draws them as Clean Engineering's draw.io diagram.

The drawn map (`ddd.model.drawn.drawn_map`) draws the map as Clean Engineering modules; this channel puts its cells in front
of the whiteboard's module: each context a section, each aggregate a module nested in it. Reading a board builds each
module as the cell type its element id names, and each cell reads itself into the map.

The aggregate view nests the same way: each aggregate's classes in a section titled with the aggregate's name, and
each bounded context a larger section round its aggregates' sections, titled with the context's name.
"""

from __future__ import annotations

from dataclasses import replace

from harness.whiteboard.whiteboard import Block, Section, Whiteboard

from cdd_guidance.practices.clean_engineering.model import Module
from cdd_guidance.practices.clean_engineering.model import module_path_in
from cdd_guidance.practices.clean_engineering.model.whiteboard.whiteboard_class_model import (
    ClassBoard,
    WhiteboardCleanEngineeringModel,
    WhiteboardModule,
)
from cdd_guidance.practices.ddd.model.drawn.drawn_map import MODULES_TITLE_ENDING, AggregateCell, ContextCell, DrawnBoundedContextMap
from cdd_guidance.practices.ddd.model.drawn.kept_frames import AggregateFrame, FrameRoom, KeptFrames
from cdd_guidance.practices.ddd.model.nodes import BoundedContextMap
from harness.guidance.practice_formats import Written


class WhiteboardContextCell(ContextCell, WhiteboardModule):
    """A bounded context on the map: a section whose id names its role (``context.``)."""

    ROLE = "context"
    TOP_COLOR = "green"


class WhiteboardAggregateCell(AggregateCell, WhiteboardModule):
    """An aggregate on the map: a module nested in its context's section (``aggregate.``)."""

    ROLE = "aggregate"
    NESTED_COLOR = "yellow"


class AggregateViewBoard(ClassBoard):
    """The aggregate view on a board: every aggregate's classes on a page of their own, titled with the aggregate's
    name, and each bounded context a section round its aggregates' pages, titled with the context's name. A class
    model names each aggregate's module by its place, `Revenue | custom · Subscription`, which says both."""

    page_inset = 24
    group_role = "boundedcontext"
    links_across_pages = True

    @property
    def draws_one_page(self) -> bool:
        return False

    def page_groups(self) -> list[tuple[str, list[Module]]]:
        groups: dict[str, list[Module]] = {}
        for module in self.named_modules:
            groups.setdefault(self._context_name(module), []).append(module)
        return list(groups.items())

    def page_title(self, module: Module) -> str:
        return module_path_in(module.name)[-1]

    def page_names(self, module: Module) -> tuple[str, ...]:
        """The names of the aggregate's path, the contexts it sits in without their owners, then its own, which key
        its page as the knowledge graph's path names the aggregate."""
        return tuple(label.partition("|")[0].strip() for label in module_path_in(module.name))

    def _context_name(self, module: Module) -> str:
        """The name of the context that holds the module's aggregate, without its owner; the names of the contexts it
        is nested in come first."""
        return " · ".join(label.partition("|")[0].strip() for label in module_path_in(module.name)[:-1])


class WhiteboardBoundedContextMap(DrawnBoundedContextMap, WhiteboardCleanEngineeringModel):
    """The ``whiteboard`` format: the map as a Clean Engineering board. Its contexts and aggregates are drawn as its
    own modules, which it renders as itself."""

    context_cell_type = WhiteboardContextCell
    aggregate_cell_type = WhiteboardAggregateCell
    module_cell_types = (WhiteboardContextCell, WhiteboardAggregateCell, WhiteboardModule)
    class_board_type = AggregateViewBoard
    # Whether the last render made a frame of the board it drew over larger, and so placed every element itself.
    has_moved_frames = False

    def render(self, canonical: BoundedContextMap, written: Written = Written()) -> str:
        """The aggregate view when the map's aggregates hold class cards (model fidelity); otherwise the map."""
        self.has_moved_frames = False
        self.draw(canonical)
        rendered = WhiteboardCleanEngineeringModel.render(self, self, written)
        if not written.previous or not any(module.classes for module in self.modules):
            return rendered
        return self._frames_kept(Whiteboard.from_text(str(written.previous)), rendered)

    def board(self) -> Whiteboard:
        """The map drawn, and each block kept as the layout placed it, before it is drawn over another board."""
        board = super().board()
        self._drawn = {element.id: element for element in board.elements if isinstance(element, Block)}
        return board

    def _frames_kept(self, previous: Whiteboard, rendered: str) -> str:
        """rendered, the aggregate view drawn over previous, with each card new to an aggregate's frame standing in it
        and the frame made taller for it (*KeptFrames*)."""
        drawn = self._drawn
        held = {element.id: element.box for element in previous.elements if isinstance(element, Block)}
        sections = [element for element in drawn.values() if isinstance(element, Section)]
        contexts = [each for each in sections if each.id.startswith(f"{AggregateViewBoard.group_role}.")]
        frames = [
            AggregateFrame(
                each.id,
                next((context.id for context in contexts if context.holds(each)), ""),
                tuple(card.id for card in drawn.values() if not isinstance(card, Section) and each.holds(card)),
            )
            for each in sections if each not in contexts
        ]
        inset = AggregateViewBoard.page_inset
        moved = KeptFrames(frames, held, {name: element.box for name, element in drawn.items()}, FrameRoom(inset, inset, 2 * inset)).moved()
        self.has_moved_frames = bool(moved)
        if not moved:
            return rendered
        places = Whiteboard()
        for name, box in moved.items():
            places.add(replace(drawn[name], box=box))
        return Whiteboard.from_text(rendered).keep_places(places).save()

    def take_board(self, board: Whiteboard) -> "WhiteboardBoundedContextMap":
        """Read the board's modules or classes, and the map's own name from the title label drawn over the map; a
        modules view's title names its system instead, and a board of classes is titled for its view, not for the map.
        The board's own title is its file's name, which names no map."""
        super().take_board(board)
        holds_classes = any(module.classes for module in self.modules)
        drawn_title = next((label.text for label in board.labels if label.id == "title"), "")
        if not holds_classes and not drawn_title.rstrip().endswith(MODULES_TITLE_ENDING):
            self.title = drawn_title.strip()
        return self

    def parse(self, text: str, file: str = "") -> "WhiteboardBoundedContextMap":
        """Read a board into this map, and return it."""
        WhiteboardCleanEngineeringModel.parse(self, text)
        return self.read_drawing()
