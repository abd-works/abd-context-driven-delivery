"""Miro format story nodes - all seven StoryNode subtypes plus I/O.

load reads a canvas-composer SVG. save writes the nodes you edited.
The thin-slice table is MiroStoryMap.save_thin_slice and load_thin_slice.
"""

from __future__ import annotations

import html
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Dict, Iterator, List, Optional, Tuple

from harness.whiteboard import Box

from cdd_guidance.practices.stories.model.diagram_story_map import (
    DiagramEpic,
    DiagramIncrement,
    DiagramStory,
    DiagramStoryCell,
    DiagramStoryMap,
    LaidOutEpic,
    LaidOutStory,
)
from cdd_guidance.practices.stories.model.story_map import Epic, Story, StoryMap, StoryType
from harness.guidance.drawn_shapes import DrawnShapes
from harness.guidance.practice_formats import Written

# Font sizes, corner radii, and stroke widths a Miro board draws each kind of card with.
_ACTOR_FONT_SIZE = 7
_STORY_FONT_SIZE = 8
_SUB_EPIC_FONT_SIZE = 10
_EPIC_FONT_SIZE = 11
_SUB_EPIC_CORNER = 4
_EPIC_CORNER = 6
_EPIC_STROKE_WIDTH = 2
# How much darker each level of sub-epic is drawn, and the most it darkens.
_DARKEN_PER_LEVEL = 12
_DARKEST = 40
# A thin-slice table's header row and each increment's row, and the room each column takes beyond a story card.
_TABLE_HEADER_HEIGHT = 60
_TABLE_ROW_HEIGHT = 40
_TABLE_COLUMN_PAD = 20
# The id of the thin slice's table, the one shape a thin-slice board draws.
_THIN_SLICE_TABLE = "thin-slice-table"


@dataclass
class _MiroShape:
    """One card a Miro story map draws: its box, colours, text, and the role its kind of node reads it back by."""

    id: str
    box: Box
    rx: int
    fill: str
    stroke: str
    stroke_width: int
    content: str
    role: str
    font_size: int
    actor: str = ""

    def svg_line(self) -> str:
        """The card as the SVG rect line a canvas-composer SVG holds it on, its words and actor escaped."""
        actor_attr = f' data-actor="{html.escape(self.actor, quote=True)}"' if self.actor else ""
        return (
            f'  <rect id="{self.id}" x="{self.box.x}" y="{self.box.y}" '
            f'width="{self.box.w}" height="{self.box.h}" rx="{self.rx}" '
            f'fill="{self.fill}" stroke="{self.stroke}" stroke-width="{self.stroke_width}" '
            f'data-content="{html.escape(self.content, quote=True)}" data-role="{self.role}" '
            f'data-font-size="{self.font_size}"{actor_attr} />'
        )



class MiroIncrement(DiagramIncrement):
    def table_row(self, column_count: int, story_column: Dict[str, int]) -> str:
        cells = [""] * column_count
        cells[0] = self.name
        for story in self.stories:
            column = story_column.get(story.name)
            if column is not None and column < column_count:
                cells[column] = story.name
        return "<tr>" + "".join(
            f"<td>{html.escape(cell, quote=True)}</td>" for cell in cells
        ) + "</tr>"


class MiroStory(LaidOutStory):
    """A Miro board reads at a coarser zoom than a DrawIO page, so story cards and
    their columns are larger here than the shared diagram geometry."""

    pitch = 72
    size = 60
    actor_height = size
    column_pad = 5

    @property
    def drawn_id(self) -> str:
        """Its card's id: its epic's, then its place among the epic's stories and its slug."""
        parent = self.parent
        index = parent.stories.index(self) + 1 if isinstance(parent, Epic) else 1
        return f"{parent.own_id if isinstance(parent, Epic) else ''}/story-{index}-{self.slug}"

    def shapes(self) -> List[_MiroShape]:
        parent = self.parent
        index = parent.stories.index(self) + 1 if isinstance(parent, Epic) else 1
        actor = self.actor
        story_id = self.drawn_id
        shapes: List[_MiroShape] = []
        if actor and actor != self._previous_actor(index):
            shapes.append(self._actor_shape(story_id, actor))
        shapes.append(_MiroShape(
            id=story_id, box=Box(self.x, self.y, self.size, self.size), rx=0,
            fill=self.fill, stroke=self.stroke, stroke_width=1,
            content=self.name, role=f"story:{self.story_type.value}", font_size=_STORY_FONT_SIZE, actor=actor,
        ))
        return shapes

    def _previous_actor(self, index: int) -> str:
        """The actor of the story before this one under the same epic, whose card already names it; empty for none."""
        if not isinstance(self.parent, Epic) or index <= 1:
            return ""
        prior = self.parent.stories[index - 2]
        return prior.actor

    def _actor_shape(self, story_id: str, actor: str) -> _MiroShape:
        return _MiroShape(
            id=f"{story_id}/actor", box=Box(self.x, self.y - self.actor_height - self.actor_gap, self.size, self.actor_height),
            rx=0, fill=self.actor_fill, stroke=self.actor_stroke, stroke_width=1,
            content=actor, role="actor", font_size=_ACTOR_FONT_SIZE,
        )


class MiroEpic(LaidOutEpic):
    """A nested epic is inset from its parent's left edge and sits flush with its
    right edge, so the nesting reads as a bar under the epic that owns it."""

    story_class = MiroStory

    tighten = 10
    # A Miro epic starts at the map's margin, its sub-epics after the stories it holds itself.
    first_x = DiagramEpic.left_margin
    epic_spacing = DiagramEpic.gap
    story_pitch = MiroStory.pitch

    @property
    def fill(self) -> str:
        darken = min(self.depth * _DARKEN_PER_LEVEL, _DARKEST)
        red = int(DiagramEpic.nested_fill[1:3], 16)
        green = int(DiagramEpic.nested_fill[3:5], 16)
        blue = int(DiagramEpic.nested_fill[5:7], 16)
        if not isinstance(self.parent, Epic):
            return DiagramEpic.fill
        return f"#{max(red - darken, 0xa0):02x}{max(green - darken, 0xc0):02x}{max(blue - darken, 0xa0):02x}"

    @property
    def own_id(self) -> str:
        """Its bar's id: a top epic's place among the map's epics and its slug, a sub-epic's under its parent's id."""
        parent = self.parent
        siblings = parent.epics if parent is not None else [self]
        index = siblings.index(self) + 1
        if not isinstance(parent, Epic):
            return f"epic-{index}-{self.slug}"
        return f"{parent.own_id}/sub-{index}-{self.slug}-d{self.depth}"

    def shapes(self) -> List[_MiroShape]:
        if not isinstance(self.parent, Epic):
            return self._top_shapes()
        sub_epic_id = self.own_id
        shapes: List[_MiroShape] = [_MiroShape(
            id=sub_epic_id, box=Box(self.x + self.tighten, self.y, self.width - self.tighten, self.height),
            rx=_SUB_EPIC_CORNER, fill=self.fill, stroke=self.stroke, stroke_width=1,
            content=self.name, role=f"subepic:{self.depth}", font_size=_SUB_EPIC_FONT_SIZE,
        )]
        return shapes + self._children_shapes()

    def _top_shapes(self) -> List[_MiroShape]:
        epic_id = self.own_id
        shapes: List[_MiroShape] = [_MiroShape(
            id=epic_id, box=Box(self.x, self.y, self.width, self.height), rx=_EPIC_CORNER,
            fill=self.fill, stroke=self.stroke, stroke_width=_EPIC_STROKE_WIDTH,
            content=self.name, role="epic", font_size=_EPIC_FONT_SIZE,
        )]
        return shapes + self._children_shapes()

    def _children_shapes(self) -> List[_MiroShape]:
        """The cards of its stories, then of its sub-epics, drawn under its own card."""
        stories = [shape for story in self.stories for shape in story.shapes()]
        return stories + [shape for child in self.epics for shape in child.shapes()]


# -- Root node + I/O -----------------------------------------------------------

class MiroParseError(Exception):
    """Raised when the payload is not a valid Miro story map SVG."""


class _MiroCell(DiagramStoryCell):
    """A rect of a canvas-composer SVG as a story-map cell: its role, bar depth and story kind from its data-role, its
    words and actor, its id, and its box. A rect no story map draws has no role."""

    ROLES = ("epic", "subepic", "story", "actor")

    def __init__(self, element: ET.Element) -> None:
        super().__init__()
        role, _, detail = element.get("data-role", "").partition(":")
        if role not in self.ROLES:
            return
        self.role = role
        self.depth = int(detail) if role == "subepic" and detail.isdigit() else -1
        self.kind = detail if role == "story" else ""
        self.text = element.get("data-content", "").strip()
        self.actor = element.get("data-actor", "").strip()
        self.cell_id = element.get("id", "")
        self.x, self.y = float(element.get("x", 0)), float(element.get("y", 0))
        self.width, self.height = float(element.get("width", 0)), float(element.get("height", 0))


class MiroStoryMap(DiagramStoryMap):
    epic_class = MiroEpic
    increment_class = MiroIncrement
    """Miro story-map I/O. IS the format-typed tree root.

    parse reads a file into these nodes. save writes the nodes you edited.
    The thin-slice table is save_thin_slice and load_thin_slice, over this map's own increments.
    """

    def render(self, canonical: StoryMap, written: Written = Written()) -> str:
        """Draw canonical as a Miro canvas-composer SVG."""
        return self.copy_of(canonical).save()

    def save_thin_slice(self) -> str:
        """This map's increments as a thin-slice table: one column per epic or sub-epic, one row per increment."""
        headers = ["Increment"]
        story_column: Dict[str, int] = {}
        for epic in self.epics:
            for header, stories in self._thin_slice_columns(epic):
                headers.append(header)
                story_column.update({story.name: len(headers) - 1 for story in stories})
        return self._thin_slice_svg(headers, story_column)

    def _thin_slice_columns(self, epic: Epic) -> List[Tuple[str, List[Story]]]:
        """The columns epic takes in a thin-slice table, each with the stories under it: one for its own stories, then
        one per sub-epic, or per innermost sub-epic of a sub-epic that has its own."""
        columns = [(epic.name, list(epic.stories))] if epic.stories else []
        for sub_epic in epic.epics:
            leaves = sub_epic.leaf_epics()
            names = [f"{epic.name} / {sub_epic.name}"] if not sub_epic.epics else [f"{epic.name} / … / {leaf.name}" for leaf in leaves]
            columns.extend((name, list(leaf.stories)) for name, leaf in zip(names, leaves))
        return columns

    def _thin_slice_svg(self, headers: List[str], story_column: Dict[str, int]) -> str:
        header_cells = "".join(f"<th>{html.escape(header, quote=True)}</th>" for header in headers)
        rows = "\n        ".join(increment.table_row(len(headers), story_column) for increment in self.increments)
        table_width = MiroIncrement.label_width + (len(headers) - 1) * (MiroStory.pitch + _TABLE_COLUMN_PAD)
        table_height = _TABLE_HEADER_HEIGHT + len(self.increments) * _TABLE_ROW_HEIGHT
        table = (
            f'<foreignObject id="{_THIN_SLICE_TABLE}" x="0" y="0" '
            f'width="{table_width}" height="{table_height}" '
            f'data-type="table" data-title="Thin Slicing">'
            f"<table><thead><tr>{header_cells}</tr></thead>"
            f"<tbody>\n        {rows}\n      </tbody></table>"
            f"</foreignObject>"
        )
        record = DrawnShapes([_THIN_SLICE_TABLE]).line
        return "<?xml version='1.0' encoding='utf-8'?>\n" '<svg xmlns="http://www.w3.org/2000/svg">\n' f"  {table}\n  {record}\n" "</svg>"

    def load_thin_slice(self, text: str) -> "MiroStoryMap":
        """Read a thin-slice table into this map's increments, each delivering the map's own stories its row names,
        and return this map."""
        increments: List[MiroIncrement] = []
        for row in self._table_rows(text):
            cells = [(cell.text or "").strip() for cell in row if self._local_name(cell) == "td"]
            if cells and cells[0]:
                increments.append(MiroIncrement(cells[0], len(increments) + 1, self.descendants.stories_named(cells[1:])))
        self.increments.refill(increments)
        return self

    def _table_rows(self, text: str) -> List[ET.Element]:
        """The rows of the body of the thin-slice table the SVG text holds; refused with MiroParseError when it holds
        no table."""
        foreign = self._foreign_object(self._svg_root(text), "table")
        if foreign is None:
            raise MiroParseError("No table foreignObject found in thin-slice SVG")
        body = next((element for element in foreign.iter() if self._local_name(element) == "tbody"), None)
        return [] if body is None else [row for row in body if self._local_name(row) == "tr"]

    def save(self) -> str:
        """Write this story map's nodes as a Miro canvas-composer SVG, with the record of the shapes it drew
        (*DrawnShapes*), which tells them from a person's when it is drawn again over the board."""
        shapes = [shape for epic in self.epics for shape in epic.shapes()]
        lines = [shape.svg_line() for shape in shapes]
        lines.append(f"  {DrawnShapes([shape.id for shape in shapes]).line}")
        return (
            "<?xml version='1.0' encoding='utf-8'?>\n"
            '<svg xmlns="http://www.w3.org/2000/svg">\n'
            + "\n".join(lines)
            + "\n</svg>"
        )

    def parse(self, text: str, file: str = "") -> "MiroStoryMap":
        """Read a canvas-composer SVG into a Miro story map, by where its cards sit, as every drawn format reads its
        map; the format-adapter entry point Stories renders through."""
        cells = [cell for cell in (_MiroCell(element) for element in self._cards_in_order(self._svg_root(text))) if cell.role]
        if not cells:
            raise MiroParseError("No story-map nodes found in SVG (missing data-role attributes)")
        story_map = MiroStoryMap()
        story_map.place_cells(cells)
        return story_map

    def _svg_root(self, text: str) -> ET.Element:
        try:
            return ET.fromstring(text.split("\n", 1)[1] if text.startswith("<?") else text)
        except ET.ParseError as err:
            raise MiroParseError(f"Not valid SVG: {err}") from err

    def _cards_in_order(self, element: ET.Element) -> Iterator[ET.Element]:
        """Each rect with a data-role under element, in document (depth-first) order."""
        for child in element:
            if self._local_name(child) == "rect" and child.get("data-role"):
                yield child
            yield from self._cards_in_order(child)

    def _local_name(self, element: ET.Element) -> str:
        tag = element.tag
        return tag.split("}")[-1] if "}" in tag else tag

    def _foreign_object(self, root_el: ET.Element, data_type: str) -> Optional[ET.Element]:
        for element in root_el.iter():
            if self._local_name(element) == "foreignObject" and element.get("data-type") == data_type:
                return element
        return None
