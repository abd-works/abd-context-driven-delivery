"""DrawingContent, PageCells, BoardElements. What each element of a drawing says and looks like, apart from where it stands:
its words, its colours, its link and what an arrow joins, so what a person changed of it is told from what a tool drew
(*DrawingMerge*). Where an element stands is the person's in every draw (*KeptDocument*) and is no part of this."""

from __future__ import annotations

import copy
import html
import json
import re
import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod
from typing import Any, Iterable

from harness.drawio.drawio import DrawioFile, UnreadableDrawio
from harness.graph.drawn_ids import PAGE_CELLS
from harness.graph.text_join import JoinedText
from harness.markdown.format import Format

WORDS = "words"
"""The field that holds an element's words; a board's arrow says its own in its label."""
ENDS = ("source", "target")
"""The fields that name what an arrow joins, each an element's id."""

# An element's key: the page it is on, empty on a board, and its id, empty for the page itself.
ElementKey = tuple[str, str]
Fields = dict[str, Any]

_PAGE_NAME = "name"
_STYLE = "style "
_HOLDERS = ("UserObject", "object")
# The attributes of a cell that say what it is or where it stands, not what it says or looks like.
_OF_THE_CELL = frozenset({"id", "parent", "vertex", "edge", "value", "label", "style"})
# Where on a card's side an arrow meets it, which each draw works out and a person gives by dragging its end.
_MEETS = re.compile(r"(?:exit|entry)(?:X|Y|Dx|Dy|Perimeter)")
_TAG = re.compile(r"<[^>]*>")
# What ends a line of a cell's words, and the mark a line of their own text ends with while they are joined.
_LINE_ENDS = re.compile(r"(<br[^>]*>|</p>|</div>|<hr[^>]*>)")
_OWN_LINE = "\ue000\n"
_PLACE = frozenset({"x", "y", "w", "h"})
_BOARD_ENDS = {"from": "source", "to": "target"}
_BOARD_WORDS = ("text", "label")


class DrawingUnreadable(ValueError):
    """A drawing whose elements cannot be read, so what a person changed on it cannot be told."""


class DrawingContent(ABC):
    """The elements of one drawing, each by its key with its fields, and the drawing's text once they are changed."""

    @classmethod
    def of(cls, format: Format, text: str) -> DrawingContent:
        """The elements of text, a drawing in format; *DrawingUnreadable* when it is none."""
        said = text.removeprefix("\ufeff")
        return PageCells(said) if format.name == "drawio" else BoardElements(said)

    @property
    @abstractmethod
    def elements(self) -> dict[ElementKey, Fields]:
        """Each element's fields, by its key, in the order the drawing writes them."""

    @abstractmethod
    def change(self, key: ElementKey, fields: Fields) -> None:
        """Give the element at key each of fields; one that is none is taken from it."""

    @abstractmethod
    def put_back(self, key: ElementKey, held: DrawingContent) -> None:
        """Put in the element at key as held, another drawing of the same format, has it."""

    @abstractmethod
    def take_off(self, key: ElementKey) -> None:
        """Take the element at key off, a page with every cell on it."""

    @abstractmethod
    def hangs_on(self, key: ElementKey) -> tuple[ElementKey, ...]:
        """What the element at key cannot be drawn without: its page, the cell it is in and the cells it joins."""

    def joined_as_in(self, key: ElementKey, held: DrawingContent, there: ElementKey) -> None:
        """Lead the arrow at key to its ends by the way the arrow at there goes in held."""

    @property
    @abstractmethod
    def text(self) -> str:
        """The drawing as it is now."""


class PageCells(DrawingContent):
    """The cells of a draw.io drawing, page by page."""

    def __init__(self, text: str) -> None:
        try:
            DrawioFile.from_text(text)
            self._document = ET.fromstring(text.strip())
        except (UnreadableDrawio, ET.ParseError) as reason:
            raise DrawingUnreadable(str(reason)) from reason
        diagrams = [self._document] if self._document.tag == "mxGraphModel" else self._document.findall("diagram")
        self._pages = {diagram.get("id") or diagram.get("name") or "": diagram for diagram in diagrams}
        packed = [page for page, diagram in self._pages.items() if self._root(diagram) is None]
        if packed:
            raise DrawingUnreadable(f"the page {packed[0]} is packed, so its cells cannot be read")
        self._cells = {(page, cell.get("id") or ""): cell for page, diagram in self._pages.items() for cell in self._root(diagram) if cell.get("id") and cell.get("id") not in PAGE_CELLS}

    @staticmethod
    def _root(diagram: ET.Element) -> ET.Element | None:
        return diagram.find("root") if diagram.tag == "mxGraphModel" else diagram.find("mxGraphModel/root")

    @property
    def elements(self) -> dict[ElementKey, Fields]:
        pages = {(page, ""): {_PAGE_NAME: diagram.get("name") or ""} for page, diagram in self._pages.items()}
        return {**pages, **{key: self._fields_of(cell) for key, cell in self._cells.items()}}

    def _fields_of(self, element: ET.Element) -> Fields:
        cell = self._cell_in(element)
        said = {name: value for each in (element, cell) for name, value in each.attrib.items() if name not in _OF_THE_CELL}
        style = {f"{_STYLE}{name}": value for name, value in self._style_of(cell).items() if not _MEETS.fullmatch(name)}
        return {WORDS: element.get("label") or cell.get("value") or "", **said, **style}

    @staticmethod
    def _cell_in(element: ET.Element) -> ET.Element:
        held = element if element.tag == "mxCell" else element.find("mxCell")
        if held is None:
            raise DrawingUnreadable(f"{element.get('id')} holds no cell")
        return held

    @staticmethod
    def _style_of(cell: ET.Element) -> dict[str, str | None]:
        """Each word of the cell's style with its value; one that stands alone, such as ``ellipse``, has an empty one."""
        return {name: value if says else "" for name, says, value in (each.partition("=") for each in (cell.get("style") or "").split(";") if each)}

    def change(self, key: ElementKey, fields: Fields) -> None:
        page, name = key
        if not name:
            self._pages[page].set("name", fields[_PAGE_NAME])
            return
        element = self._cells[key]
        if element.tag == "mxCell" and any(field not in (WORDS, *ENDS) and not field.startswith(_STYLE) and field not in element.attrib for field, value in fields.items() if value is not None):
            element = self._held_in_object(key)
        cell = self._cell_in(element)
        style = {field[len(_STYLE):]: value for field, value in fields.items() if field.startswith(_STYLE)}
        if style:
            self._restyle(cell, style)
        for field, value in fields.items():
            if field.startswith(_STYLE):
                continue
            if field == WORDS:
                element.set("value" if element is cell else "label", value or "")
                continue
            on = cell if field in ENDS or field in cell.attrib else element
            if value is None:
                on.attrib.pop(field, None)
            else:
                on.set(field, value)

    def _held_in_object(self, key: ElementKey) -> ET.Element:
        """The cell at key moved into a UserObject, as draw.io writes a cell with a link or a field of its own."""
        cell, root = self._cells[key], self._root(self._pages[key[0]])
        holder = ET.Element("UserObject", attrib={"label": cell.attrib.pop("value", ""), "id": cell.attrib.pop("id")})
        root.insert(list(root).index(cell), holder)
        root.remove(cell)
        holder.append(cell)
        self._cells[key] = holder
        return holder

    def _restyle(self, cell: ET.Element, changed: dict[str, str | None]) -> None:
        style = {name: value for name, value in {**self._style_of(cell), **changed}.items() if value is not None}
        cell.set("style", "".join(f"{name}={value};" if value else f"{name};" for name, value in style.items()))

    def put_back(self, key: ElementKey, held: DrawingContent) -> None:
        page, name = key
        if not name:
            self._pages[page] = copy.deepcopy(held._pages[page])
            self._document.append(self._pages[page])
            self._cells.update({(page, cell.get("id") or ""): cell for cell in self._root(self._pages[page]) if cell.get("id") and cell.get("id") not in PAGE_CELLS})
        elif key not in self._cells:
            self._cells[key] = copy.deepcopy(held._cells[key])
            self._root(self._pages[page]).append(self._cells[key])

    def take_off(self, key: ElementKey) -> None:
        page, name = key
        if not name:
            self._document.remove(self._pages.pop(page))
            self._cells = {each: cell for each, cell in self._cells.items() if each[0] != page}
        else:
            self._root(self._pages[page]).remove(self._cells.pop(key))

    def hangs_on(self, key: ElementKey) -> tuple[ElementKey, ...]:
        page, name = key
        if not name:
            return ()
        cell = self._cell_in(self._cells[key])
        named = (cell.get(each) for each in ("parent", *ENDS))
        return ((page, ""), *((page, each) for each in named if each and each not in PAGE_CELLS))

    def joined_as_in(self, key: ElementKey, held: DrawingContent, there: ElementKey) -> None:
        cell, other = self._cell_in(self._cells[key]), self._cell_in(held._cells[there])
        own, theirs = self._style_of(cell), self._style_of(other)
        self._restyle(cell, {name: theirs.get(name) for name in (*own, *theirs) if _MEETS.fullmatch(name)})
        for geometry in cell.findall("mxGeometry"):
            cell.remove(geometry)
        cell.extend(copy.deepcopy(geometry) for geometry in other.findall("mxGeometry"))

    @property
    def text(self) -> str:
        return DrawioFile(self._document).save()


class BoardElements(DrawingContent):
    """The elements of a ``.whiteboard`` file."""

    def __init__(self, text: str) -> None:
        try:
            self._board = json.loads(text)
            self._records: dict[str, Fields] = self._board["elements"]
            if not all(isinstance(record, dict) for record in self._records.values()):
                raise TypeError("an element is no object")
        except (ValueError, TypeError, KeyError, AttributeError) as reason:
            raise DrawingUnreadable(f"not a whiteboard file: {reason}") from reason

    @property
    def elements(self) -> dict[ElementKey, Fields]:
        return {("", name): {self._field(each): value for each, value in record.items() if each not in _PLACE} for name, record in self._records.items()}

    @staticmethod
    def _field(name: str) -> str:
        return WORDS if name in _BOARD_WORDS else _BOARD_ENDS.get(name, name)

    def change(self, key: ElementKey, fields: Fields) -> None:
        record = self._records[key[1]]
        named = {self._field(each): each for each in (*_BOARD_ENDS, "label" if record.get("type") == "arrow" else "text")}
        for field, value in fields.items():
            if value is None:
                record.pop(named.get(field, field), None)
            else:
                record[named.get(field, field)] = value

    def put_back(self, key: ElementKey, held: DrawingContent) -> None:
        self._records[key[1]] = copy.deepcopy(held._records[key[1]])
        self._board["order"] = [*self._board.get("order", []), key[1]]

    def take_off(self, key: ElementKey) -> None:
        del self._records[key[1]]
        self._board["order"] = [name for name in self._board.get("order", []) if name != key[1]]

    def hangs_on(self, key: ElementKey) -> tuple[ElementKey, ...]:
        record = self._records[key[1]]
        return tuple(("", record[end]) for end in _BOARD_ENDS if record.get(end))

    @property
    def text(self) -> str:
        return json.dumps(self._board, indent=1, ensure_ascii=False)


def plain(words: Any) -> str:
    """words as a person reads them: with no tags, on one line."""
    return " ".join(html.unescape(_TAG.sub(" ", str(words if words is not None else ""))).split())


def words_joined(was: Any, drawn: Any, by_hand: Any) -> str | None:
    """The words a person gave an element (by_hand) with what the model changed in them since (drawn), both from was,
    joined line by line (*JoinedText*); none when both changed one line."""
    joined = JoinedText.of(*(_in_lines(words) for words in (was, drawn, by_hand)), each_line_alone=True)
    return None if joined is None else joined.text.replace(_OWN_LINE, "\ue000").replace("\n", "").replace("\ue000", "\n")


def lines_not_in(was: Any, now: Any) -> str:
    """The lines of now that was does not have, as a person reads them; all of now when it has only lost lines."""
    before = set(_in_lines(was).split("\n"))
    return plain(" ".join(line for line in _in_lines(now).split("\n") if line not in before)) or plain(now)


def _in_lines(words: Any) -> str:
    """words with each line of them on a line of its own, a tag that ends a line closing it."""
    return _LINE_ENDS.sub(r"\1\n", str(words if words is not None else "").replace("\r\n", "\n").replace("\n", _OWN_LINE))


def changed_fields(was: Fields, now: Fields) -> Iterable[str]:
    """Each field that was and now do not hold alike."""
    return [field for field in dict.fromkeys((*was, *now)) if was.get(field) != now.get(field)]
