"""Claude Whiteboard channel for Clean Engineering: the modules view and the class view drawn on a board, and read back.

The board is drawn as the drawio channel draws its diagram, through the same diagram layer: the modules view stands its
modules where ``ModuleLayout`` puts them, and the class view decides its pages, cards, arrows and their routes through
``ClassView`` and the shared card placement and arrow router. Only what a board draws differently is its own: a module
that holds others is a section with its purpose and seam terms written under its title, each card is sized for the
board's words, an arrow's route is written as the board's ``bends``, and a class view too big for one page puts each
module's page in a section of its own, side by side.

Element ids name what an element draws (``module.``, ``class.``, ``imported.``, ``about.``, an arrow's kind) and a key of
the node's name, so the same module or class keeps its id from one render to the next.
"""

from __future__ import annotations

import math
import re
from functools import cached_property
from typing import Dict, List, Optional, Tuple

from harness.graph.drawn_ids import DrawnPaths
from harness.whiteboard import MAX_SIDE, Arrow, BoardElement, Box, ElementId, KeepsDocumentOnBoard, Label, Section, UnreadableBoard, Whiteboard, WhiteboardNode

from cdd_guidance.practices.clean_engineering.model.base_class_model import CleanEngineeringModel, Module, OoadClass, UnreadableSource
from cdd_guidance.practices.clean_engineering.model.diagram.class_layout import GRID_STEP, PAGE_MARGIN, ROUTING_MARGIN, ArrowRouter, DiagramArrow, Point
from cdd_guidance.practices.clean_engineering.model.diagram.class_view import DEPENDENCY_LABEL, ClassView, ClassViewPage
from cdd_guidance.practices.clean_engineering.model.diagram.diagram_node import (
    DiagramClass,
    DiagramCleanEngineeringModel,
    DiagramModule,
    DiagramNode,
    ImportedClass,
    ModulesView,
)
from cdd_guidance.practices.clean_engineering.model.diagram.geometry import MODULE_CELL_WIDTH, flowed
from cdd_guidance.practices.clean_engineering.model.diagram.module_layout import ModuleLayout
from cdd_guidance.practices.clean_engineering.model.operation import Operation
from cdd_guidance.practices.clean_engineering.model.property import Property
from harness.catalog_generator.git_citation import GitCitation
from harness.guidance.practice_formats import Written
from harness.guidance.rewritten_lines import RewrittenLines
from harness.markdown.markdown import link_words
from cdd_guidance.practices.clean_engineering.model.diagram.class_links import ClassModelLinks, DrawsClassLinks
from cdd_guidance.practices.clean_engineering.model.concepts import CONCEPT, concept_in, concept_sections, gather_concepts, serves_several_concepts

NOTE = "// "
_OPERATION_LINE = re.compile(r"^[\w$]+\s*\(")
"""A member line that is an operation: its name, then its parameters; a property's name is followed by its type."""
"""How an invariant starts on a card, as the model document writes it."""
MEMBER_NOTE_INDENT = "  "
"""How far an invariant is set in under the property or operation it governs."""
SPLIT = "– – –"
"""The short dashed line between a class card's properties and its operations."""
RULE = "---"
"""The rule a board drawn before SPLIT parts a card's name, properties and operations with, still read back."""
LINE_ROOM = 21
"""The height one line of small text takes on a board, with room to spare: a board grows a block too small for its
words over its neighbours."""
LETTER_ROOM = 7.5
TEXT_PAD = 24
MIN_WIDTH = 200
WIDTH_STEP = 20
TITLE_ROOM = 80
"""How far above the first card or module the board's title stands."""
SUBTITLE_ROOM = 56
SUBTITLE_WRAP = 600
"""How wide the line under a modules view's title runs before it wraps."""
"""How far a modules view's title stands above the line under it that says how to read the view."""
MODULES_SUBTITLE = (
    "Independent modules with one-way dependencies. Arrows point toward the depended-on module (build before). "
    "Path nesting = containment; shared base terms live on the parent."
)
PAGE_GAP = 200
"""The room between two module pages of a class view, each drawn as a section side by side."""
PAGE_ROW_WIDTH = 12000
"""The widest a row of module pages runs before the next page starts a row under it."""
PAGE_INSET = 48
"""The room between a module page's section and the cards in it."""
GROUP_INSET = 24
"""The room between the section drawn round a group of module pages and the pages' sections."""
SECTION_TITLE_ROOM = 28
"""How far above its box a section's title stands, so a section nested in another needs this room above it."""
NESTED_TITLE_ROOM = 44
"""The room above a section nested in another for its title, which a board writes over the section's top edge."""
ABOUT_INSET_X = 16
ABOUT_INSET_Y = 12
"""How far in from a section's left and top edges its purpose and seam terms are written, below its title."""
INHERITANCE = "inheritance"
BOARD_PORT_SPACING = 2 * GRID_STEP
"""How far apart a board spreads the ends of the arrows that share one side of a card, around the side's middle."""
BOARD_PORT_ROOM = 12
"""How far in from each corner of a side a board keeps the ends it spreads along it."""
ENDS_LEFT_OPEN = 8 * GRID_STEP
"""How much of each end of an arrow already drawn is left open for the next, past the stub a router leaves a port by."""
KINDS = ("inheritance", "composition", "aggregation", "association", "dependency")


def _element(role: str, *names: str, parts: Tuple[str, ...] = ()) -> ElementId:
    """The element id of what names name, keyed as every Clean Engineering board keys its elements
    (``_PlacedOnBoard.KEY_LENGTH``)."""
    return ElementId.of(role, *names, length=_PlacedOnBoard.KEY_LENGTH, parts=parts)


def _text_box(text: str) -> Tuple[float, float]:
    """The width and height a block needs for text in the board's small words."""
    lines = link_words(text).splitlines() or [""]
    width = max(MIN_WIDTH, max(len(line) for line in lines) * LETTER_ROOM + TEXT_PAD)
    return (math.ceil(width / WIDTH_STEP) * WIDTH_STEP, len(lines) * LINE_ROOM + TEXT_PAD)


class _BoardText:
    """The words on a module box or a class card, read back line by line: the module tag, the italic line above or
    below the bold name, the bulleted seam terms, and the member lines under each rule."""

    BOLD = re.compile(r"^\*\*(.+)\*\*$")
    ITALIC = re.compile(r"^\*([^*].*)\*$")
    TAG = re.compile(r"^`(.+)`$")
    MARK = re.compile(r"«([^»]+)»")

    def __init__(self, text: str) -> None:
        self.lines = [line.strip() for line in text.splitlines() if line.strip()]
        self.at = next((index for index, line in enumerate(self.lines) if self.BOLD.match(line)), -1)

    @property
    def name(self) -> str:
        return self.BOLD.match(self.lines[self.at]).group(1).strip() if self.at >= 0 else ""

    @property
    def module(self) -> str:
        """The module a class card's tag names, on its first line."""
        found = self.TAG.match(self.lines[0]) if self.lines else None
        return found.group(1).strip() if found else ""

    @property
    def stereotypes(self) -> List[str]:
        above = self.lines[:self.at] if self.at > 0 else []
        return [mark for line in above if self.ITALIC.match(line) for mark in self.MARK.findall(line)]

    @property
    def purpose(self) -> str:
        """The italic line under the bold name, or the first italic line of words with no name, as under a section."""
        below = self.lines[self.at + 1:self.at + 2]
        found = self.ITALIC.match(below[0]) if below else None
        return found.group(1).strip() if found else ""

    @property
    def terms(self) -> List[str]:
        return [line[2:].strip() for line in self.lines[self.at + 1:] if line.startswith("- ") and line[2:].strip() != "..."]

    def _folded_starts(self) -> List[int]:
        """Where each class drawn inside this card below its own operations starts: at its italic stereotype line, or
        its bold name."""
        names = [index for index, line in enumerate(self.lines) if index > self.at >= 0 and self.BOLD.match(line)]
        return [index - 1 if self.ITALIC.match(self.lines[index - 1]) else index for index in names]

    def folded_parts(self) -> List["_BoardText"]:
        """The words of each class drawn inside this card below its own operations, each to the next one's start."""
        starts = self._folded_starts()
        return [_BoardText("\n".join(self.lines[start:end])) for start, end in zip(starts, [*starts[1:], len(self.lines)])]

    def _own_parts(self) -> List[List[str]]:
        """The lines of this card's own class below its name, cut at each dashed line, or, on a board drawn before it,
        at each rule, the first of them under the name."""
        end = (self._folded_starts() or [len(self.lines)])[0]
        own = self.lines[self.at + 1:end]
        if own[:1] == [RULE]:
            own = own[1:]
        parts: List[List[str]] = [[]]
        for line in own:
            if line in (SPLIT, RULE):
                parts.append([])
            else:
                parts[-1].append(line)
        return parts

    def _in_sections(self) -> bool:
        """Whether the card writes its members in one section for each concept, every member above the first dashed
        line and only the class's invariants below it; else its properties stand above the dashes and its operations
        below them."""
        parts = self._own_parts()
        return len(parts) < 2 or (len(parts) == 2 and not any(line[:2] in ("+ ", "- ") for line in parts[1]))

    def member_parts(self) -> Tuple[List[Tuple[str, List[str], str]], List[Tuple[str, List[str], str]]]:
        """The properties and the operations of this card's own class, each line without its mark, with the invariants
        written under it and the concept it serves. A card in concept sections holds both in each section, an
        operation told by the parameters after its name; any other card holds its properties above the dashes and its
        operations below them."""
        parts = self._own_parts()
        if not self._in_sections():
            return self._members_in(parts[0]), self._members_in(parts[1])
        every = self._members_in(parts[0])
        return [found for found in every if not _OPERATION_LINE.match(found[0])], [found for found in every if _OPERATION_LINE.match(found[0])]

    def _members_in(self, found: List[str]) -> List[Tuple[str, List[str], str]]:
        """The members found's lines write, each with the invariants under it and the concept the last `// concept:`
        line above it names."""
        members: List[Tuple[str, List[str], str]] = []
        concept = None
        for line in found:
            if line[:2] in ("+ ", "- "):
                members.append((line[2:], [], concept))
                continue
            if not line.startswith(NOTE):
                continue
            named = concept_in(line[len(NOTE):])
            if named is not None:
                concept = named
            elif members:
                members[-1][1].append(line[len(NOTE):].strip())
        return members

    def class_notes(self) -> List[str]:
        """The invariants written under the last dashes, after this card's own class's members: the ones no single
        member governs."""
        parts = self._own_parts()
        notes = parts[1] if self._in_sections() and len(parts) == 2 else parts[2] if len(parts) > 2 else []
        return [line[len(NOTE):].strip() for line in notes if line.startswith(NOTE)]


class _PlacedOnBoard(WhiteboardNode):
    """A diagram node drawn on a board in the box the shared diagram layout placed it in. Clean Engineering's element
    ids hash a name to twelve hex digits, enough that two modules or classes of one model never share one."""

    KEY_LENGTH = 12

    def board_box(self) -> Box:
        return self.geometry


class WhiteboardClass(DiagramClass, _PlacedOnBoard):
    """A class card: its module's tag, its stereotypes, its name in bold, then its properties and its operations, each
    part under a rule; as wide and tall as its words."""

    fill_color = ""
    owning_module = ""

    @property
    def shown_text(self) -> str:
        lines = [f"`{self.owning_module}`"] if self.owning_module else []
        lines.extend(self.own_lines())
        for folded in self.folded:
            lines.append("")
            lines.extend(folded.own_lines())
        lines.extend(self.place_lines())
        return "\n".join(lines)

    def place_lines(self) -> List[str]:
        """The link to where the class is described, named by its file, on a line of its own under the rest; none when
        it is described nowhere the board can open."""
        place = self.drawn_from
        return [f"[{place.path.name}]({place.link})"] if place is not None else []

    def own_lines(self) -> List[str]:
        """Its stereotypes, its name in bold, then its members: the whole card, or its part of the card of a class it is
        folded into. A class serving several concepts writes one section for each, a blank line and the concept's
        `// concept:` line, then its properties and its operations; any other writes its properties, a few dashes, then
        its operations. A board draws a line of three hyphens as a rule across the card, which reads as a box border, so
        the parts are parted by a short dashed line instead."""
        lines = [f"*{' '.join(f'«{item}»' for item in self.stereotypes)}*"] if self.stereotypes else []
        lines.append(f"**{self.name}**")
        own = dict(zip(map(id, self.properties), self.property_lines()))
        property_lines = lambda props: [line for prop in props for line in (own[id(prop)], *self._governed_by(prop))]
        operation_lines = lambda operations: [line for item in operations for line in self._operation_lines(item)]
        members = [*self.properties, *self.operations]
        if serves_several_concepts(members):
            for index, (concept, section) in enumerate(concept_sections(self.properties, self.operations)):
                if concept is not None or index:
                    lines.extend(["", f"{NOTE}{CONCEPT}" if concept is None else f"{NOTE}{CONCEPT} {concept.name}"])
                lines.extend(property_lines([member for member in section if isinstance(member, Property)]))
                lines.extend(operation_lines([member for member in section if isinstance(member, Operation)]))
        else:
            lines.extend(property_lines(self.properties))
            lines.append(SPLIT)
            lines.extend(operation_lines(self.operations))
        if self.invariants:
            lines.append(SPLIT)
            lines.extend(f"{NOTE}{item}" for item in self.invariants)
        return lines

    def _operation_lines(self, item: Operation) -> List[str]:
        """An operation's line, marked private when its name says so, with the invariants it governs under it."""
        signature = f"{item.name}({', '.join(parameter.save() for parameter in item.parameters)})"
        returned = f": {item.return_type}" if item.return_type else ""
        return [f"{'- ' if item.name.startswith('_') else '+ '}{signature}{returned}", *self._governed_by(item)]

    def _governed_by(self, member: Property | Operation) -> List[str]:
        """The invariants member governs, each on a line of its own, set in under it."""
        return [f"{MEMBER_NOTE_INDENT}{NOTE}{line}" for line in member.invariant_lines()]

    def width(self) -> int:
        return int(_text_box(self.shown_text)[0])

    def height(self) -> int:
        return int(_text_box(self.shown_text)[1])

    def card(self, element_id: str) -> BoardElement:
        return self.board_shape(element_id, kind="rect", color=self.fill_color or "white", size="small",
                                text=self.shown_text, text_align="left")

    def take_text(self, text: _BoardText) -> "WhiteboardClass":
        """Become the class a card's words show: its stereotypes, properties and operations, each with the invariants
        under it, and the invariants at the bottom that no single member governs."""
        self.stereotypes = text.stereotypes
        properties, operations = text.member_parts()
        named = [(_with_words(Property.from_signature(line) or Property(name=line.strip()), notes), concept)
                 for line, notes, concept in properties]
        read = [(Operation.from_signature(line), notes, concept) for line, notes, concept in operations]
        named.extend((_with_words(operation, notes), concept) for operation, notes, concept in read if operation is not None)
        self.properties = [member for member, _concept in named if isinstance(member, Property)]
        self.operations = [member for member, _concept in named if isinstance(member, Operation)]
        gather_concepts(self, named)
        self.invariants = text.class_notes()
        for part in text.folded_parts():
            self.fold(WhiteboardClass(name=part.name, sequential_order=1).take_text(part))
        return self


def _with_words(member: Property | Operation, notes: List[str]) -> Property | Operation:
    """member, with the invariants a card writes under it."""
    for note in notes:
        member.add_invariant(note)
    return member


class WhiteboardImportedClass(ImportedClass, WhiteboardClass):
    """The card of a class another module's page owns: the module it is from, its name and its first properties."""

    from_module = ""

    def width(self) -> int:
        return int(_text_box(self.shown_text)[0])

    def height(self) -> int:
        return int(_text_box(self.shown_text)[1])

    @property
    def shown_text(self) -> str:
        lines = [f"*«from: {self.from_module}»*", f"**{self.name}**"]
        lines.extend(f"+ {item.name}{(': ' + item.type_hint) if item.type_hint else ''}" for item in self.key_properties())
        lines.extend(self.place_lines())
        return "\n".join(lines)

    def card(self, element_id: str) -> BoardElement:
        return self.board_shape(element_id, kind="rect", color="white", stroke="#666666", size="small",
                                text=self.shown_text, text_align="left")


class WhiteboardModule(DiagramModule, _PlacedOnBoard):
    """A module: in the modules view a box with its name, purpose and seam terms, or, when it holds other modules, a
    section titled with its name and its purpose and seam terms written under the title; in the class view the
    classes it holds."""

    class_type = WhiteboardClass
    ROLE = "module"
    """What the module's element id starts with, so a board reads it back as the module type that drew it."""
    TOP_COLOR = "blue"
    NESTED_COLOR = "#dae8fc"
    holds_modules = False
    """Whether the module holds others on the board, so it is drawn as a section; the modules view says."""
    holds_sections = False
    """Whether a module it holds is a section too, whose title needs room above it in this module's header."""

    only_groups = False
    """Whether the module is a box nobody wrote, drawn only to group the modules whose paths it holds; the modules
    view says. Its element id starts with `nest`, as its draw.io cell's does, so a board reads it back as no module."""
    GROUPING_ROLE = "nest"

    @property
    def element_id(self) -> str:
        """The module's element id, keyed by its name."""
        return self._node_element(self.GROUPING_ROLE if self.only_groups else self.ROLE)

    @property
    def about_id(self) -> str:
        """The id of the words written under a section's title, ending as its section's id does, so a board read back
        finds them under the section."""
        return self._node_element("about")

    def _node_element(self, role: str) -> ElementId:
        return _element(role, self.name)

    @property
    def about_text(self) -> str:
        """The purpose and seam terms, as a section writes them under its title."""
        place = [f"[{self.drawn_from.path.name}]({self.drawn_from.link})"] if self.drawn_from is not None else []
        return "\n".join([f"*{self.purpose_line()}*", *(f"- {term}" for term in self.shown_seam_terms()), *place])

    @property
    def shown_text(self) -> str:
        return f"**{self.name}**\n{self.about_text}"

    @property
    def cell_width(self) -> float:
        return max(MODULE_CELL_WIDTH, _text_box(self.shown_text)[0])

    @property
    def cell_min_height(self) -> float:
        return _text_box(self.shown_text)[1]

    def header_height(self) -> int:
        """The words at the top of the module: under a section's title, its purpose and seam terms, with room for the
        title of a section nested under them."""
        if not self.holds_modules:
            return int(_text_box(self.shown_text)[1])
        return int(_text_box(self.about_text)[1] + (NESTED_TITLE_ROOM if self.holds_sections else 0))

    def board_elements(self) -> List[BoardElement]:
        color = self.NESTED_COLOR if self.nested else self.TOP_COLOR
        _drawn_for(self.element_id, self)
        if not self.holds_modules:
            return [self.board_shape(self.element_id, kind="rounded", color=color, size="small", text=self.shown_text, text_align="left")]
        box = self.board_box()
        _drawn_for(self.about_id, self, part="about")
        return [
            Section(self.element_id, box=box, color=color, text=self.name),
            Label(self.about_id, x=box.x + ABOUT_INSET_X, y=box.y + ABOUT_INSET_Y, text=self.about_text, size="small", wrap=box.w - 2 * ABOUT_INSET_X),
        ]

    def dependency_arrows(self, modules: Dict[str, "WhiteboardModule"]) -> List[BoardElement]:
        """An arrow to each module this one depends on, but the one it sits in, named by the words on the dependency."""
        return [
            _drawn_between(Arrow(_element("needs", self.name, dependency), from_id=self.element_id,
                                 to_id=modules[dependency].element_id, label=self.dependency_labels.get(dependency, "")), self, modules[dependency], "needs")
            for dependency in self.dependencies if dependency in modules and dependency != self.path_parent
        ]

    def take_text(self, text: _BoardText) -> "WhiteboardModule":
        """Become the module a box's words show: its purpose and seam terms."""
        self.description = text.purpose
        self.seam_terms = text.terms
        return self


class BoardArrowRouter(ArrowRouter):
    """The shared router, ending arrows where a board ends them: at the middle of the side each meets, the arrows
    that share a side spread a little either way of it, so each arrow's way is found from where the board starts it
    and none is drawn along another. A straight line joins two cards only when their middles are in line, since a
    board ends an arrow nowhere else."""

    def _port(self, card: Box, side: str, position: int, count: int) -> Point:
        vertical = side in ("top", "bottom")
        middle_index = (count - 1) / 2
        room = max(0.0, (card.w if vertical else card.h) / 2 - BOARD_PORT_ROOM)
        spacing = BOARD_PORT_SPACING if middle_index == 0 else min(BOARD_PORT_SPACING, room / middle_index)
        middle = card.center[0] if vertical else card.center[1]
        along = int(round((middle + (position - middle_index) * spacing) / GRID_STEP) * GRID_STEP)
        if vertical:
            return (along, int(card.y + (card.h if side == "bottom" else 0)))
        return (int(card.x + (card.w if side == "right" else 0)), along)

    def _shared_middle(self, source: Box, target: Box, across: bool) -> Optional[int]:
        """The line through both cards' middles, when they are in line; else none."""
        axis = 0 if across else 1
        return int(source.center[axis]) if source.center[axis] == target.center[axis] else None

    def _grid_bounds(self, boxes: List[Box]) -> Tuple[int, int, int, int]:
        """ROUTING_MARGIN round every card on all four sides: a board runs on past its first card, so an arrow may go
        round the outside of everything drawn."""
        return (
            int(min(box.x for box in boxes) - ROUTING_MARGIN) // GRID_STEP,
            int(min(box.y for box in boxes) - ROUTING_MARGIN) // GRID_STEP,
            int(max(box.x + box.w for box in boxes) + ROUTING_MARGIN) // GRID_STEP,
            int(max(box.y + box.h for box in boxes) + ROUTING_MARGIN) // GRID_STEP,
        )


class _WhiteboardModuleLayout(ModuleLayout):
    """The modules layout, with room between modules stacked in a column for the title a section writes above its box."""

    row_gap = ModuleLayout.row_gap + NESTED_TITLE_ROOM


class _ModulesBoard(ModulesView):
    """Draws one modules view: the modules where the shared modules layout stands them, and their dependencies."""

    def draw(self) -> Whiteboard:
        for name, cell in self._cells.items():
            cell.holds_modules = bool(self._forest.children_of.get(name))
            cell.only_groups = name in self._forest.synthetic
        for name, cell in self._cells.items():
            cell.holds_sections = any(self._cells[child].holds_modules for child in self._forest.children_of.get(name, []))
        layout = _WhiteboardModuleLayout(self._forest, self._cells).lay_out()
        board = Whiteboard()
        board.add(Label(ElementId("title"), x=layout.start_x, y=layout.start_y - TITLE_ROOM - SUBTITLE_ROOM, text=self._channel.modules_title, size="large"))
        board.add(Label(ElementId("subtitle"), x=layout.start_x, y=layout.start_y - TITLE_ROOM, text=MODULES_SUBTITLE, size="small", wrap=SUBTITLE_WRAP))
        for name in self._forest.in_model_order(self._forest.roots):
            cell = self._cells[name]
            cell.nested = layout.parent_of.get(name) is not None
            cell.geometry = layout.page_box(name)
            for element in cell.board_elements():
                board.add(element)
        for cell in self._cells.values():
            for arrow in cell.dependency_arrows(self._cells):
                board.add(arrow)
        return board


class ClassBoard(ClassView):
    """Draws one class view as the drawio channel decides it: one page, or one page per module. A drawio diagram
    keeps each module's page on a tab of its own; a board has one canvas, so each page is a section, the sections
    side by side in rows no wider than PAGE_ROW_WIDTH, each row under the last. A model whose modules fall into
    groups, such as the aggregates of one bounded context, draws a larger section round each group's pages, titled
    with the group's name, the groups side by side in rows the same way."""

    page_inset = PAGE_INSET
    """The room between a module page's section and the cards in it."""
    group_role = "group"
    """What the id of the section drawn round a group of pages starts with."""
    links_across_pages = False
    """True when an arrow from one page's class to another page's is drawn between the two cards themselves; else
    each page shows the other page's class as a dashed «from:» copy and the arrow ends on that."""

    @property
    def draws_one_page(self) -> bool:
        return self.on_one_page

    def page_groups(self) -> List[Tuple[str, List[Module]]]:
        """The module pages in the order the board draws them, each group under the name of the section drawn round
        it; one group with no name when no section is drawn round the pages."""
        return [("", self.named_modules)]

    def page_title(self, module: Module) -> str:
        """The words a module page's section is titled with."""
        return module.name.strip()

    def page_names(self, module: Module) -> tuple[str, ...]:
        """The names a module page's section, and each card it draws of another module's class, is keyed by: its
        module's name."""
        return (module.name.strip(),)

    def card_names(self, cell_id: str) -> Tuple[str, ...]:
        """The names the card of the class at cell_id, and each arrow that joins it, is keyed by: the class's name alone
        while no other class of the board has it, so a card keeps its id; after its page's names when one has; and
        before what tells two of one page apart, the path of the node each is drawn for, or its cell when it is drawn
        for none."""
        oclass = self.classes_by_cell[cell_id]
        alike = [each for each in self._cells_by_name[oclass.name] if each != cell_id]
        if not alike:
            return (oclass.name,)
        page = self._page_names_of(cell_id)
        if all(self._page_names_of(each) != page for each in alike):
            return (*page, oclass.name)
        return (*page, oclass.name, getattr(oclass, "node_path", "") or cell_id)

    def class_element(self, cell_id: str) -> ElementId:
        """The element id of the card of the class at cell_id."""
        return _element("class", *self.card_names(cell_id))

    def _page_names_of(self, cell_id: str) -> Tuple[str, ...]:
        return self.page_names(self.module_of[id(self.classes_by_cell[cell_id])])

    @cached_property
    def _cells_by_name(self) -> Dict[str, List[str]]:
        """The cell of each class of the board, by the name it has."""
        found: Dict[str, List[str]] = {}
        for cell_id, oclass in self.classes_by_cell.items():
            found.setdefault(oclass.name, []).append(cell_id)
        return found

    def draw(self) -> Whiteboard:
        board = Whiteboard()
        board.add(Label(ElementId("title"), x=PAGE_MARGIN, y=PAGE_MARGIN - TITLE_ROOM, text=f"{self.channel.name or 'Model'} - Classes", size="large"))
        if self.draws_one_page:
            _ClassBoardPage(self).draw_on(board, Box(0.0, PAGE_MARGIN, 0, 0))
            return board
        groups = [_PageGroup(self, name, modules) for name, modules in self.page_groups()]
        corners = [Box(left, top + PAGE_MARGIN, 0, 0) for left, top in flowed([group.size() for group in groups], PAGE_ROW_WIDTH, PAGE_GAP)]
        # Every group's section goes on the board before any page's, so each lies behind the pages it holds.
        for group, corner in zip(groups, corners):
            group.draw_section_on(board, corner)
        for group, corner in zip(groups, corners):
            group.draw_pages_on(board, corner)
        if self.links_across_pages:
            pages = [page for group in groups for page in group.pages]
            for line in _LinksAcrossPages(self, pages).board_arrows(self._arrows_across_pages()):
                board.add(line)
        return board

    def _arrows_across_pages(self) -> List[DiagramArrow]:
        """The arrows of the whole model whose two classes sit on different pages, each straight from card to card."""
        every = ClassViewPage(self)._arrows()
        page_of = {cell_id: id(self.module_of.get(id(oclass))) for cell_id, oclass in self.classes_by_cell.items()}
        return [arrow for arrow in every if page_of.get(arrow.source) != page_of.get(arrow.target)]


class _PageGroup:
    """The module pages of one group on a board, laid out in rows, and, when the group has a name, the section drawn
    round them: GROUP_INSET in from its edges, with SECTION_TITLE_ROOM above the first row for the pages' own titles,
    and rows no wider than a board draws one section, so the section is never cut into pieces."""

    def __init__(self, view: ClassBoard, name: str, modules: List[Module]) -> None:
        self._view = view
        self.name = name
        self._pages = [_ClassBoardPage(view, module) for module in modules]
        row_width = MAX_SIDE - 2 * GROUP_INSET if name else PAGE_ROW_WIDTH
        self._corners = flowed([page.size() for page in self._pages], row_width, PAGE_GAP)

    @property
    def pages(self) -> List["_ClassBoardPage"]:
        return list(self._pages)

    @property
    def _inset(self) -> Tuple[float, float]:
        """How far the first page stands in from the group's left and top edges."""
        return (GROUP_INSET, GROUP_INSET + SECTION_TITLE_ROOM) if self.name else (0.0, 0.0)

    def size(self) -> Tuple[float, float]:
        """The width and height the group fills: its pages, and round them its section's edges when it has one."""
        if not self._pages:
            return (0.0, 0.0)
        right = max(left + page.size()[0] for page, (left, _) in zip(self._pages, self._corners))
        bottom = max(top + page.size()[1] for page, (_, top) in zip(self._pages, self._corners))
        if not self.name:
            return (right, bottom)
        return (right + 2 * GROUP_INSET, bottom + GROUP_INSET + SECTION_TITLE_ROOM + GROUP_INSET)

    def draw_section_on(self, board: Whiteboard, corner: Box) -> None:
        if self.name and self._pages:
            width, height = self.size()
            section = _element(self._view.group_role, self.name)
            DrawnPaths.drawn_round(str(section), [path for page in self._pages for path in page.own_paths], self._view.group_role, above=2)
            board.add(Section(section, box=Box(corner.x, corner.y, width, height), text=self.name))

    def draw_pages_on(self, board: Whiteboard, corner: Box) -> None:
        inset_x, inset_y = self._inset
        for page, (left, top) in zip(self._pages, self._corners):
            page.draw_on(board, Box(corner.x + inset_x + left, corner.y + inset_y + top, 0, 0))


class _ClassBoardPage(ClassViewPage, DiagramNode):
    """One page of a class view on a board: its cards where the shared placement puts them and its arrows routed by
    the shared router, the whole page in a section when it is one module's page. Once drawn, its box is where it
    stands on the board, which a link between two other pages goes round."""

    def __init__(self, view: ClassBoard, module: Optional[Module] = None) -> None:
        # The board draws the links to other pages itself when it links across pages, so each page shows only its own
        # classes.
        ClassViewPage.__init__(self, view, module, shows_imports=not view.links_across_pages)
        self._view = view
        self._name = module.name.strip() if module is not None else ""
        self._title = view.page_title(module) if module is not None else ""
        self._laid = self.laid_out({})
        self._drawn_paths: List[List[Point]] = []
        DiagramNode.__init__(self, self.size()[0])
        # The names its section and the cards of other modules' classes it shows are keyed by.
        self._keyed_by = view.page_names(module) if module is not None else ("",)
        self.cell_id = str(_element("page", *self._keyed_by))

    def height(self) -> int:
        return int(self.size()[1])

    @property
    def cards_drawn(self) -> Dict[str, WhiteboardClass]:
        """The page's cards, by cell id, where it drew them on the board."""
        return dict(self._laid[0])

    @property
    def own_paths(self) -> List[str]:
        """The path of the node each card of its own module's classes is drawn for, leaving out the classes it draws
        from other modules; empty for a card drawn for no node."""
        return [getattr(card, "node_path", "") for cell_id, card in self._laid[0].items() if not self.is_imported(cell_id)]

    @property
    def drawn_paths(self) -> List[List[Point]]:
        """The corners of each arrow inside the page, where it drew them on the board."""
        return [list(path) for path in self._drawn_paths]

    @property
    def _inset(self) -> float:
        return self._view.page_inset if self._name else 0

    def size(self) -> Tuple[float, float]:
        """The width and height the page fills: its cards as they are laid out, inset from the page's edges."""
        cards = self._laid[0].values()
        if not cards:
            return (0.0, 0.0)
        width = max(card.geometry.x + card.geometry.w for card in cards) - min(card.geometry.x for card in cards)
        height = max(card.geometry.y + card.geometry.h for card in cards) - min(card.geometry.y for card in cards)
        return (width + 2 * self._inset, height + 2 * self._inset)

    def draw_on(self, board: Whiteboard, corner: Box) -> Box:
        """Draw the page with its top-left corner at corner, and answer the box it fills."""
        cards, arrows = self._laid
        routed = BoardArrowRouter(list(cards.values()), arrows).route()
        if not cards:
            return Box(corner.x, corner.y, 0, 0)
        # The routes are written from the cards' middles, so they are worked out before the page moves.
        lines = [self._board_arrow(arrow, cards) for arrow in routed]
        before = next(iter(cards.values())).geometry
        filled = self._moved_to(cards, corner, self._inset)
        after = next(iter(cards.values())).geometry
        self._drawn_paths = [[(x + after.x - before.x, y + after.y - before.y) for x, y in arrow.path] for arrow in routed if arrow.routed]
        self.geometry = filled
        if self._name:
            section = _element("page", *self._keyed_by)
            DrawnPaths.drawn_round(str(section), self.own_paths, "page")
            board.add(Section(section, box=filled, text=self._title))
        for cell_id, card in cards.items():
            _drawn_for(self._element_id(cell_id), card)
            board.add(card.card(self._element_id(cell_id)))
        for line in lines:
            board.add(line)
        return filled

    def _moved_to(self, cards: Dict[str, WhiteboardClass], corner: Box, inset: float) -> Box:
        """Move the cards so the page's top-left corner is at corner, inset from it; answer the box the page fills."""
        shift_x = corner.x - min(card.geometry.x for card in cards.values()) + inset
        shift_y = corner.y - min(card.geometry.y for card in cards.values()) + inset
        for card in cards.values():
            card.geometry = card.geometry.shifted(shift_x, shift_y)
        right = max(card.geometry.x + card.geometry.w for card in cards.values()) + inset
        bottom = max(card.geometry.y + card.geometry.h for card in cards.values()) + inset
        return Box(corner.x, corner.y, right - corner.x, bottom - corner.y)

    def _element_id(self, cell_id: str) -> ElementId:
        if self.is_imported(cell_id):
            return _element("imported", *self._keyed_by, cell_id)
        return self._view.class_element(cell_id)

    def _board_arrow(self, arrow: DiagramArrow, cards: Dict[str, DiagramClass]) -> BoardElement:
        """The board's arrow for a routed arrow: its kind in its id, the ends it leaves and reaches by, and its route."""
        return _drawn_between(_arrow_element(
            arrow, self._arrow_names(arrow), self._element_id(arrow.source), self._element_id(arrow.target),
            parts=("imported",) if self._reaches_imported(arrow) else (),
            from_side=arrow.exit_side, to_side=arrow.entry_side,
            bends=None if arrow.straight else arrow.bends_from_middles(cards[arrow.source].geometry, cards[arrow.target].geometry),
        ), cards[arrow.source], cards[arrow.target], arrow.kind)

    def _reaches_imported(self, arrow: DiagramArrow) -> bool:
        return self.is_imported(arrow.source) or self.is_imported(arrow.target)

    def _arrow_names(self, arrow: DiagramArrow) -> Tuple[str, ...]:
        """The names an arrow's key is hashed from: those of the cards at its two ends, and, for an arrow reaching another
        module's class, first the names the page is keyed by, as that class's card is. Both modules' pages draw an
        inheritance from one module's class to the other's, so each page's arrow is an element of its own."""
        ends = (*self._view.card_names(arrow.source), *self._view.card_names(arrow.target))
        return (*self._keyed_by, *ends) if self._reaches_imported(arrow) else ends


class _LinksAcrossPages:
    """The links between classes on different pages of a board, each routed by the shared router round every page it
    does not join, in the lanes between and around the pages, and clear of the arrows inside the two pages it joins,
    so it never tangles with what a page draws. A board ends every arrow on one side of a card at its middle, so the
    ends of the arrows already drawn are left open, for a later arrow to that side to start from too."""

    def __init__(self, view: ClassBoard, pages: List[_ClassBoardPage]) -> None:
        self._view = view
        self._pages = pages
        self._routes: List[List[Point]] = [_off_its_ends(path) for page in pages for path in page.drawn_paths]

    def board_arrows(self, arrows: List[DiagramArrow]) -> List[BoardElement]:
        return [self._board_arrow(arrow) for arrow in arrows]

    def _board_arrow(self, arrow: DiagramArrow) -> BoardElement:
        joined = [page for page in self._pages if {arrow.source, arrow.target} & set(page.cards_drawn)]
        cards: Dict[str, DiagramNode] = {cell_id: card for page in joined for cell_id, card in page.cards_drawn.items()}
        walls = [page for page in self._pages if page not in joined]
        BoardArrowRouter([*cards.values(), *walls], [arrow], kept_paths=self._routes).route()
        if arrow.routed:
            self._routes.append(_off_its_ends(arrow.path))
        return _drawn_between(_arrow_element(
            arrow, (*self._view.card_names(arrow.source), *self._view.card_names(arrow.target)),
            self._view.class_element(arrow.source), self._view.class_element(arrow.target), parts=("across",),
            from_side=arrow.exit_side, to_side=arrow.entry_side,
            bends=arrow.bends_from_middles(cards[arrow.source].geometry, cards[arrow.target].geometry),
        ), cards[arrow.source], cards[arrow.target], arrow.kind)


def _off_its_ends(path: List[Point]) -> List[Point]:
    """The corners of path with ENDS_LEFT_OPEN cut off each end, where it leaves and reaches its cards; none when it
    is no longer than that."""
    return list(reversed(_cut_from_start(list(reversed(_cut_from_start(path))))))


def _cut_from_start(path: List[Point]) -> List[Point]:
    """The corners of path with ENDS_LEFT_OPEN cut off its start."""
    left = ENDS_LEFT_OPEN
    for index, (start, end) in enumerate(zip(path, path[1:])):
        length = abs(end[0] - start[0]) + abs(end[1] - start[1])
        if length > left:
            step = left / length
            cut = (round(start[0] + (end[0] - start[0]) * step), round(start[1] + (end[1] - start[1]) * step))
            return [cut, *path[index + 1:]]
        left -= length
    return []


def _drawn_for(element_id: object, drawn: object, part: str = "") -> None:
    """Say that the element element_id draws part of drawn, a class or module, by the path of the node it is drawn for
    (*DrawnPaths*); nothing for one drawn for no node."""
    path = getattr(drawn, "node_path", "")
    if path:
        DrawnPaths.drawn(str(element_id), path, part=part)


def _drawn_between(arrow: BoardElement, source: object, target: object, kind: str) -> BoardElement:
    """arrow, said to join, as an arrow of kind, the nodes source and target are drawn for, by their paths
    (*DrawnPaths*), when both are."""
    ends = (getattr(source, "node_path", ""), getattr(target, "node_path", ""))
    if all(ends):
        DrawnPaths.drawn(str(arrow.id), *ends, part=kind)
    return arrow


def _arrow_element(arrow: DiagramArrow, names: Tuple[str, ...], from_id: ElementId, to_id: ElementId, parts: Tuple[str, ...] = (), **route: object) -> BoardElement:
    """The board's arrow for arrow between the elements from_id and to_id name: its kind in its id, then parts, then the
    key names hash to, its words, its dash and its heads, and the route, when one is given; with none, the board draws
    it straight."""
    kind = arrow.kind if arrow.kind in KINDS else "association"
    label = "extends" if kind == INHERITANCE and not arrow.label else arrow.label
    heads = ["circle", "arrow"] if kind in ("composition", "aggregation") else None
    return Arrow(_element(kind, *names, parts=parts), from_id=from_id, to_id=to_id, label=label, dash=kind == "dependency", heads=heads, **route)



class WhiteboardCleanEngineeringModel(DrawsClassLinks, KeepsDocumentOnBoard, DiagramCleanEngineeringModel):
    """Clean Engineering whiteboard I/O: render draws the model on a board, parse reads one back."""

    module_type = WhiteboardModule
    suffixes = (Whiteboard.SUFFIX,)

    class_board_type: type = ClassBoard
    """What draws the model's class view; a model that groups its module pages names its own."""

    module_cell_types: Tuple[type, ...] = (WhiteboardModule,)
    """The module types a modules view reads its elements back as, each picked by the role its id starts with; a model
    that draws modules of its own kinds names their types first."""

    def save(self) -> str:
        return self.render(self)

    def imported_class(self, source: OoadClass, from_module: str = "") -> WhiteboardImportedClass:
        loaded = WhiteboardImportedClass(name=source.name, sequential_order=source.sequential_order, from_module=from_module)
        loaded.translate_from(source)
        return loaded

    def render(self, canonical: CleanEngineeringModel, written: Written = Written()) -> str:
        """Become the canonical model once, as whiteboard modules and classes, then draw it; the elements a previous
        board held stay where people put them."""
        if canonical is not self:
            self.translate_from(canonical)
        citation = GitCitation.from_branch(written.folder) if written.folder is not None else None
        self.class_links = ClassModelLinks(written.folder, citation) if citation is not None else None
        board = self.board()
        self._note_arrows_gone(board, str(written.previous))
        return board.drawn_over(str(written.previous))

    def _note_arrows_gone(self, board: Whiteboard, previous: str) -> None:
        """Note (*RewrittenLines*) each arrow an earlier render drew on previous, the board's file before this render, that
        board draws no more, so the save takes it off: an arrow's id names its kind, so one whose relationship changed
        is drawn under another id, and the old one would stay beside it (card 1d425694db9c)."""
        drawn = {str(element.id) for element in board.elements}
        for element in Whiteboard.from_text(previous).elements if previous else ():
            if isinstance(element, Arrow) and element.id.is_given_by_a_render and str(element.id) not in drawn:
                RewrittenLines.note(str(element.id))

    def board(self) -> Whiteboard:
        """The model drawn: its modules view, or its class view."""
        return _ModulesBoard(self).draw() if self.is_modules_view else self.class_board_type(self).draw()

    def parse(self, text: str, file: str = "") -> "WhiteboardCleanEngineeringModel":
        """The modules view or class view a saved board's text holds, read into this model's own modules. Text that is
        not a saved board raises UnreadableSource, as a draw.io diagram that is not XML does; a saved board that draws
        no module and no class, such as a Stories story map, raises UnreadableBoard from ``take_board``."""
        try:
            board = Whiteboard.from_text(text)
        except UnreadableBoard as unreadable:
            raise UnreadableSource(str(unreadable)) from unreadable
        return self.take_board(board)

    def take_board(self, board: Whiteboard) -> "WhiteboardCleanEngineeringModel":
        """Read a modules view or a class view drawn on board into this model's own modules, and return it."""
        self.modules = []
        module_roles = {kind.ROLE for kind in self.module_cell_types}
        board.holding(module_roles | {"class"}, "module and no class")
        if {element.role for element in board.whole_elements} & module_roles:
            _ModulesReader(self, board).read()
        else:
            _ClassReader(self, board).read()
        return self


class _ModulesReader:
    """Reads a modules view back: each box or section of a module role is a module of the type that drew it; a module
    depends on the module it sits in and on each module its arrows reach, keeping the words on each arrow."""

    def __init__(self, model: WhiteboardCleanEngineeringModel, board: Whiteboard) -> None:
        self._model = model
        self._board = board
        self._types = {kind.ROLE: kind for kind in model.module_cell_types}

    def read(self) -> None:
        by_id: Dict[str, WhiteboardModule] = {}
        abouts = {element.id.key: element for element in self._board.labels if element.role == "about"}
        for element in [*self._board.sections, *self._board.shapes]:
            kind = self._types.get(element.role)
            if kind is None:
                continue
            module = self._module(kind, element, abouts)
            if module is not None:
                by_id[element.id] = module
                self._model.modules.append(module)
        self._take_nesting(by_id)
        self._take_arrows(by_id)

    def _module(self, kind: type, element: BoardElement, abouts: Dict[str, BoardElement]) -> Optional[WhiteboardModule]:
        if element.HOLDS_OTHERS:
            about = abouts.get(element.id.key)
            text = _BoardText(f"**{element.text.strip()}**\n{about.text if about is not None else ''}")
        else:
            text = _BoardText(element.text)
        if not text.name:
            return None
        return kind(name=text.name, sequential_order=len(self._model.modules) + 1).take_text(text)

    def _take_nesting(self, by_id: Dict[str, WhiteboardModule]) -> None:
        """A module depends on the smallest section it sits in, as the drawio channel reads a nested cell."""
        sections = [element for element in self._board.sections if element.id in by_id]
        for element in [*sections, *self._board.shapes]:
            if element.id not in by_id:
                continue
            around = [section for section in sections if section is not element and section.holds(element)]
            if around:
                parent = by_id[min(around, key=lambda section: section.box.w * section.box.h).id]
                self._depend(by_id[element.id], parent.name, "")

    def _take_arrows(self, by_id: Dict[str, WhiteboardModule]) -> None:
        for arrow in self._board.arrows:
            source, target = by_id.get(arrow.from_id), by_id.get(arrow.to_id)
            if source is not None and target is not None:
                self._depend(source, target.name, arrow.label)

    def _depend(self, module: WhiteboardModule, name: str, label: str) -> None:
        if name not in module.dependencies:
            module.dependencies.append(name)
        if label:
            module.dependency_labels[name] = label


class _ClassReader:
    """Reads a class view back: each class card is a class of the module its tag names, or of the page section it
    sits in; a card imported from another module's page only names the class its arrows reach."""

    def __init__(self, model: WhiteboardCleanEngineeringModel, board: Whiteboard) -> None:
        self._model = model
        self._board = board
        self._modules: Dict[str, WhiteboardModule] = {}
        self._classes: Dict[str, WhiteboardClass] = {}
        self._names: Dict[str, str] = {}

    def read(self) -> None:
        pages = [element for element in self._board.sections if element.role == "page"]
        for card in (element for element in self._board.shapes if element.role in ("class", "imported")):
            text = _BoardText(card.text)
            if not text.name:
                continue
            self._names[card.id] = text.name
            if card.role == "class":
                page = next((section.text.strip() for section in pages if section.holds(card)), "")
                self._take_class(card.id, text, text.module or page)
        self._take_arrows()

    def _take_class(self, card_id: str, text: _BoardText, module_name: str) -> None:
        module = self._modules.get(module_name)
        if module is None:
            module = self._modules[module_name] = WhiteboardModule(name=module_name, sequential_order=len(self._modules) + 1)
            self._model.modules.append(module)
        oclass = WhiteboardClass(name=text.name, sequential_order=len(self._classes) + 1).take_text(text)
        module.classes.append(oclass)
        self._classes[card_id] = oclass

    def _take_arrows(self) -> None:
        """Each arrow marks the property it stands for with its kind, as the drawio channel reads its edges."""
        for arrow in self._board.arrows:
            source = self._classes.get(arrow.from_id)
            target_name = self._names.get(arrow.to_id)
            if source is None or target_name is None or arrow.role not in KINDS:
                continue
            if arrow.role == INHERITANCE and target_name not in source.bases:
                source.bases.append(target_name)
            for label in DEPENDENCY_LABEL.findall(arrow.label):
                source.arrows.depend_on(target_name, label.strip())
            source.take_arrow(target_name, arrow.role, arrow.label)
        for oclass in self._classes.values():
            for prop in oclass.properties:
                prop.arrow.derive()
