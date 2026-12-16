"""A document or a drawing rendered onto one that is already there: what only the file held stays in it.

A format's adapter is handed the file as it was (``previous``) and keeps what it knows how to keep: a drawing's layout,
a document's own words. What it does not keep would be lost when the render is saved, so the Render action puts it back
before it writes the file, whatever the adapter did:

- **Markdown**: each line of the file that carried content and is nowhere in the rendered document is kept below the
  document, under a heading saying it is no longer in the model, in the order the file had it.
- **A draw.io drawing**, page by page (*KeptDrawing*): each cell the file drew that the render does not is added back to
  the page that draws it, a page of a person's own stays its own page, and a cell both draw keeps the place on the page
  the file gave it, since people lay a drawing out by hand; unless the render placed the file's cells itself
  (``Rendered.layout_kept``), such as a thin slice that moves columns over to make room for a new one, when each stays
  where the render put it.
- **A whiteboard**: the same, for its elements, each with the size a person gave it when that is larger than the render's,
  as in a draw.io drawing.
- **A Miro board**, an SVG page a render draws whole every time: each shape a person drew is put back after the render's,
  one with no id named by its kind and words, and each shape an earlier render drew that this one does not is dropped
  and named. A render's shape is told by its id, which a render works out from the node's place on the map.
- **The document a drawing or board was drawn from**, which it keeps hidden (``KeepsDocumentInDrawing``,
  ``Whiteboard.DOCUMENT``): kept when the render keeps none, as a render of the model the graph holds keeps none when a
  node edit draws it (card 61dc55ac7e6a); a render that keeps one of its own, from the source, keeps its own. A node
  edit's draw then puts the file it is drawn from, as it is now, in its place (``with_document``, card 76b4ee2bb43f),
  so the document never stays as the last whole render read it.

A cell or element is the one the render drew when both have one name: its cell id or element id, which each format
works out from the node's path, so a node the source renamed is at another path and drawn as a new one; a markdown line
is the render's when the render wrote the same line.

A cell or element the render does not draw under the name the file gives it is kept, with one exception: a format that
names its cells anew on every render draws the same cards again under other names, and adding the file's cells back
would draw them twice. So a file's cell is left out when the render drew a cell saying the same words under another
name, one the file did not hold. On a whiteboard the element left out is one whose id a render gave
(``ElementId.is_given_by_a_render``): an element a person drew there, or one whose id does not tell, is kept, since a
card too many can be deleted and a lost one is gone. In a draw.io drawing too, a cell a person drew is kept, told by
the form of the id the draw.io editor gives it. A cell a render drew with no words on it, such as an arrow, cannot be
told drawn again by its words: it is kept when the render drew at least half of the file's other cells under the names
the file gives them, which is a format that keeps its names, and left out otherwise; a person's own, such as a sketch,
is always kept. A cell or element the render names by its id as one it
takes off (``Rendered.rewritten``), such as the actor of a story that has none now, is left out too, wherever a person
moved it and whatever they wrote on it, and named as dropped; except a person's card saying the words of a story drawn,
which the read took off as a second card of it (*SecondCards*): a render deletes only what a render drew, so it stays,
set apart below the map when it covers a card drawn, and the answer says where. What is kept joins only what is in the file: a person's
arrow on a card left out goes to the one drawn again in its place. With none, its end stays where it was in a draw.io
drawing; a board's arrow has no end but the element it names, so it is left out and named as dropped. Nothing else here
asks who made a cell or a line.

What is kept this way is named in the result, each line, cell or element by itself, with what the render wrote that the
file did not hold, which may have replaced it: an agent decides each by reading it against what the source now holds.
"""

from __future__ import annotations

import copy
import json
import re
import xml.etree.ElementTree as ET
from dataclasses import replace
from pathlib import Path
from typing import Optional

from harness.drawio.drawio import KeepsDocumentInDrawing
from harness.guidance.kept_drawing import KeptDrawing
from harness.guidance.practice_formats import ExistingText, KeptMark, Reshaped
from harness.guidance.second_cards import TAKEN_OFF, SecondCards, set_apart
from harness.markdown.format import Format, SourceDocument
from harness.whiteboard import Arrow, ElementId, Whiteboard

_HEADING = f"## Kept from this file, {KeptMark.WORDS}"
_HEADING_NOTE = "The lines below were in this file and the render did not write them. Move each to where it belongs, then delete it from here."
_PLACE = ("x", "y")
_SIZE = ("w", "h")
_ARROW_ENDS = ("from", "to")
# What a board saved writes after its meta: its elements' records, then the versions they were read at.
_BOARD_RECORDS = ("elements", "versions")


class ExistingFileUnreadable(ValueError):
    """The drawing or board a render would be saved onto cannot be read for what it holds, so saving the render would
    write over every card a person placed there and name none of them. The file is left as it was."""

    def __init__(self, path: Optional[Path], reason: str) -> None:
        self.path = path
        self.reason = reason
        named = path.as_posix() if path is not None else "the file the render is saved onto"
        super().__init__(f"{named} cannot be read ({reason}), so the render was not saved over it; repair the file, or move it aside to draw it afresh")


class KeptDocument:
    """One format's way to keep, in a rendered document or drawing, what only the file already there held."""

    def __init__(self, format: Format, layout_kept: bool = False, path: Optional[Path] = None, rewritten: tuple[str, ...] = ()) -> None:
        self._format = format
        # Whether the render placed the file's cells itself (``Rendered.layout_kept``), so each stays where it put it.
        self._layout_kept = layout_kept
        # The file the render is saved onto, which a refusal names.
        self._path = path
        # The lines of the file the render wrote again in other words (``Rendered.rewritten``), such as the heading of a
        # story renamed in a drawing: a rename is a move, so the old line is not put back. For a drawing or a board, the
        # id of each cell or element the render takes off, such as the actor of a story that has none now.
        self._rewritten = frozenset(line.strip() for line in rewritten)

    def onto(self, existing: str, rendered: str) -> Reshaped:
        """rendered with what only existing held put back, and what was put back named; rendered itself, untouched,
        when existing is empty or held nothing more. A drawing or board that cannot be read is refused
        (*ExistingFileUnreadable*), since rendered alone would write over all it holds."""
        if not existing.strip():
            return Reshaped(rendered, [], [])
        if self._format.name == "markdown":
            return self._markdown(existing, rendered)
        try:
            if self._format.name == "miro":
                return self._miro(existing, rendered)
            return self._drawio(existing, rendered) if self._format.name == "drawio" else self._whiteboard(existing, rendered)
        except (ET.ParseError, json.JSONDecodeError, KeyError, TypeError) as unreadable:
            raise ExistingFileUnreadable(self._path, str(unreadable)) from unreadable

    def with_document(self, text: str, document: SourceDocument) -> str:
        """text, a drawing or board that keeps the document it was drawn from, keeping document in its place: the file
        it is drawn from as it is now, so a node edit's draw never keeps the story map the last whole render read
        (card 76b4ee2bb43f). text as it is, every character, when it keeps document already, or keeps none, since the
        format's render says which drawings keep one, and for a format that keeps no document."""
        if self._format.name == "drawio":
            drawing = KeepsDocumentInDrawing()
            kept = drawing.document_kept_in(text)
            return text if kept is None or kept == document else str(drawing.keeping(text, document))
        if self._format.name != "claude_artifact":
            return text
        try:
            board = json.loads(text)
        except json.JSONDecodeError as unreadable:
            raise ExistingFileUnreadable(self._path, str(unreadable)) from unreadable
        said = {"format": str(document.format), "text": document.text}
        if not isinstance(board, dict) or Whiteboard.DOCUMENT not in board or board[Whiteboard.DOCUMENT] == said:
            return text
        board[Whiteboard.DOCUMENT] = said
        return json.dumps(board, indent=1, ensure_ascii=False) if "\n" in text.strip() else json.dumps(board)

    def _markdown(self, existing: str, rendered: str) -> Reshaped:
        lines = existing.splitlines()
        marked = next((index for index, line in enumerate(lines) if line.strip() == _HEADING), len(lines))
        carried = [line for line in lines[marked + 1:] if line.strip() and line.strip() != _HEADING_NOTE]
        apart = [
            line for line in ExistingText("\n".join([*carried, *lines[:marked]])).lines_not_in(rendered)
            if line.strip() not in self._rewritten
        ]
        if not apart:
            return Reshaped(rendered, [], [])
        below = "\n\n".join(apart)
        text = f"{rendered.rstrip(chr(10))}\n\n{_HEADING}\n\n{_HEADING_NOTE}\n\n{below}\n"
        written = ExistingText(rendered).lines_not_in("\n".join(lines[:marked]))
        return Reshaped(text, [line.strip() for line in apart], [line.strip() for line in written], set_apart=len(apart))

    def _drawio(self, existing: str, rendered: str) -> Reshaped:
        reshaped = KeptDrawing(existing, rendered, self._layout_kept, taken_off=self._rewritten).reshaped()
        drawing = KeepsDocumentInDrawing()
        document = drawing.document_kept_in(existing)
        if document is None or drawing.document_kept_in(reshaped.text) is not None:
            return reshaped
        return replace(reshaped, text=drawing.keeping(reshaped.text, document))

    def _miro(self, existing: str, rendered: str) -> Reshaped:
        """rendered, a Miro board, which a render draws whole every time, with each shape a person drew on the board
        already there put back, a card saying a story's words set apart (*SecondCards*), and each shape an earlier render
        drew that it does not draw again named as dropped, with its kind, so nothing the file held leaves it unseen."""
        held, drawn = _MiroShapes(existing), _MiroShapes(rendered)
        gone = [key for key in held.drawn_by_a_render() if key not in drawn.words]
        second = SecondCards(held.words, drawn.words, gone, held.boxes, drawn.boxes)
        dropped = [f"{key} '{held.words[key]}' ({held.roles[key]}), {second.why_taken_off(key)}" for key in gone]
        people = [key for key in held.drawn_by_a_person() if key not in drawn.words]
        if not people:
            return Reshaped(rendered, [], [], dropped=dropped)
        kept = [held.kept_on(key, second, drawn) for key in people]
        text = rendered.rstrip().removesuffix("</svg>").rstrip("\n") + "".join(f"\n  {held.written(key)}" for key in people) + "\n</svg>"
        added = [f"{key} '{words}'" for key, words in drawn.words.items() if words and words not in held.words.values()]
        return Reshaped(text, kept, added, dropped=dropped)

    def _are_mostly_drawn(self, held: dict, drawn: dict) -> bool:
        """Whether the render drew at least half of what the file holds under the names the file gives it: a format that
        keeps its names. One that names its cells anew draws few or none of them."""
        return bool(held) and 2 * sum(1 for name in held if name in drawn) >= len(held)

    def _drawn_again(self, held: dict, drawn: dict) -> dict[str, str]:
        """Each element only the file holds that the render drew again under another id, with that id: one a render gave
        its id, saying the words of an element the file did not hold. A person's own element, and one of an older board
        whose id does not tell whose it is, is never one: a card too many can be deleted, and a lost one is gone."""
        new = {str(element.get("text") or ""): name for name, element in drawn.items() if name not in held}
        words = {name: str(element.get("text") or "") for name, element in held.items() if name not in drawn}
        return {name: new[said] for name, said in words.items() if said and said in new and ElementId.read(name).is_given_by_a_render}

    def _whiteboard(self, existing: str, rendered: str) -> Reshaped:
        before, after = json.loads(existing), json.loads(rendered)
        if Whiteboard.DOCUMENT in before and Whiteboard.DOCUMENT not in after:
            after, rendered = self._document_kept(before, after)
        drawn = after["elements"]
        held = dict(before["elements"])
        again = self._drawn_again(held, drawn)
        keeps_names = self._are_mostly_drawn(held, drawn)
        noted = [name for name in held if name in self._rewritten and name not in drawn]
        second = SecondCards(_board_words(held), _board_words(drawn), noted, _board_boxes(held), _board_boxes(drawn))
        # A second card of a story that a person drew stays: a render deletes only what a render drew.
        taken_off = [name for name in noted if ElementId.read(name).is_given_by_a_render or not second.drawn_as(name)]
        only_in_file = [
            name for name in before.get("order", list(held))
            if name in held and name not in drawn and name not in taken_off and name not in again and (held[name].get("text") or keeps_names or not ElementId.read(name).is_given_by_a_render)
        ]
        placed = {} if self._layout_kept else {name: self._place_kept(held, drawn, name) for name in held if name in drawn}
        moved = {name: place for name, place in placed.items() if any(drawn[name].get(side) != at for side, at in place.items())}
        dropped = [f"{name} '{held[name].get('text', '')}'{_board_kind(name, second.why_taken_off(name))}, {second.why_taken_off(name)}" for name in taken_off]
        dropped += [f"{name} '{held[name].get('text', '')}', drawn again as {new}" for name, new in again.items() if name not in taken_off]
        if not only_in_file and not moved:
            return Reshaped(rendered, [], [], dropped=dropped)
        for name, place in moved.items():
            drawn[name].update(place)
        only_in_file, gone = self._joined(held, drawn, only_in_file, again)
        dropped += gone
        apart = self._set_apart_on_board(held, drawn, [name for name in only_in_file if name in self._rewritten], second)
        drawn.update({name: held[name] for name in only_in_file})
        after["order"] = [*after.get("order", []), *only_in_file]
        kept = [f"{name} '{held[name].get('text', '')}'{apart.get(name, '')}" for name in only_in_file]
        return Reshaped(json.dumps(after), kept, self._placed_new(held, drawn) if kept else [], dropped=dropped)

    def _set_apart_on_board(self, held: dict, drawn: dict, cards: list[str], second: SecondCards) -> dict[str, str]:
        """What the answer adds for each of cards, a person's card saying a story's words that the read took off and the
        board keeps: set apart below the map, held at its new place, when it covers an element drawn, else where it
        stands."""
        boxes, held_boxes = _board_boxes(drawn), _board_boxes(held)
        said = {}
        for name in cards:
            box = held_boxes.get(name)
            if box is None or not second.drawn_as(name):
                continue
            moved = set_apart(box, boxes.values())
            if moved is not None:
                held[name] = {**held[name], "x": moved[0], "y": moved[1]}
            said[name] = f", {second.why_kept(name, moved or box, moved is not None)}"
        return said

    def _document_kept(self, before: dict, after: dict) -> tuple[dict, str]:
        """after, a render that keeps no document, keeping the document before, the board as it was, keeps in its meta
        (``Whiteboard.DOCUMENT``), where a board saved writes it, ahead of its elements; with its text."""
        meta = {key: value for key, value in after.items() if key not in _BOARD_RECORDS}
        rest = {key: value for key, value in after.items() if key in _BOARD_RECORDS}
        kept = {**meta, Whiteboard.DOCUMENT: before[Whiteboard.DOCUMENT], **rest}
        return kept, json.dumps(kept)

    def _place_kept(self, held: dict, drawn: dict, name: str) -> dict[str, float]:
        """Where the element called name stands and how large it is, once written onto the board: at the place the file
        has it, and at its size there when that is larger than the render's. A bar too wide for one element keeps the
        render's size, since its pieces stand side by side."""
        place = {side: held[name][side] for side in _PLACE if side in held[name]}
        if any(f"{ElementId.read(name).whole}~2" in elements for elements in (held, drawn)):
            return place
        return {**place, **{side: max(held[name][side], drawn[name][side]) for side in _SIZE if side in held[name] and side in drawn[name]}}

    def _joined(self, held: dict, drawn: dict, kept: list[str], again: dict[str, str]) -> tuple[list[str], list[str]]:
        """The elements of kept once each arrow joins what the board holds, an end on an element drawn again under
        another id on that one; and, named, each arrow left out because an end of it is gone."""
        there, gone = {*drawn, *kept}, {}
        for name in kept:
            for end in _ARROW_ENDS:
                joined = held[name].get(end) if held[name].get("type") == Arrow.TYPE else None
                if joined is None or joined in there:
                    continue
                # A bar too wide for one element is drawn in pieces, and the render may draw fewer than the file held.
                whole = ElementId.read(joined).whole
                if joins := next((each for each in (again.get(joined), whole, again.get(whole)) if each in there), None):
                    held[name] = {**held[name], end: joins}
                else:
                    gone[name] = f"{name} '{held[name].get('label', '')}', an arrow on {joined}, which is gone"
        return [name for name in kept if name not in gone], list(gone.values())

    def _placed_new(self, held: dict, drawn: dict) -> list[str]:
        """Each element the render drew whose words no element of the file says, by its id and words: what may have
        replaced an element kept."""
        before = {str(element.get("text") or "") for element in held.values()}
        return [f"{name} '{element.get('text')}'" for name, element in drawn.items() if element.get("text") and str(element.get("text")) not in before]


def _board_words(elements: dict) -> dict[str, str]:
    return {name: str(element.get("text") or "") for name, element in elements.items()}


def _board_boxes(elements: dict) -> dict[str, tuple[float, float, float, float]]:
    """Where each element of a board that stands somewhere stands, and how large it is."""
    sides = (*_PLACE, *_SIZE)
    return {name: tuple(float(element[side]) for side in sides) for name, element in elements.items() if all(isinstance(element.get(side), (int, float)) for side in sides)}


def _board_kind(name: str, why: str) -> str:
    """The kind of a board's card a render takes off, as a second card of a story, written after its words: its role
    and what its id names before its key, ``(story:system)`` for ``story.system.0123456789``; nothing for another."""
    if why == TAKEN_OFF:
        return ""
    element = ElementId.read(name)
    return f" ({':'.join([element.role, *element.parts[:-1]])})"


class _MiroShapes:
    """The shapes of a Miro board, an SVG page, each by its id, or, for one with none, by its place on the page: the words
    each says (``data-content``, else its text), its kind (``data-role``) and where it stands. Each shape a render draws
    has an id worked out from its node's place on the map (*MiroStory* ``drawn_id``, *MiroEpic* ``own_id``), or is the
    thin slice's table; any other shape is a person's."""

    def __init__(self, text: str) -> None:
        self._shapes = {_miro_key(index, shape): shape for index, shape in enumerate(ET.fromstring(text))}
        self.words = {key: shape.get("data-content") or "".join(shape.itertext()).strip() for key, shape in self._shapes.items()}
        self.roles = {key: shape.get("data-role") or "" for key, shape in self._shapes.items()}
        self.boxes = {key: box for key, shape in self._shapes.items() if (box := _miro_box(shape)) is not None}

    def drawn_by_a_render(self) -> list[str]:
        return [key for key in self._shapes if _MIRO_RENDER_ID.fullmatch(key)]

    def drawn_by_a_person(self) -> list[str]:
        return [key for key in self._shapes if not _MIRO_RENDER_ID.fullmatch(key)]

    def kept_on(self, key: str, second: SecondCards, drawn: "_MiroShapes") -> str:
        """What the answer says of the shape called key, a person's, kept on the board drawn: its name and words, and for
        a card saying the words of a story drawn, where it stands, set apart below the map when it covers a card drawn."""
        shape = self._shapes[key]
        named = key if shape.get("id") else f"a {_local(shape)} with no id"
        said = f"{named} '{self.words[key]}'"
        if not self.roles[key].startswith("story") or not second.drawn_as(key) or key not in self.boxes:
            return said
        moved = set_apart(self.boxes[key], drawn.boxes.values())
        if moved is not None:
            shape.set("x", f"{moved[0]:g}")
            shape.set("y", f"{moved[1]:g}")
        return f"{said}, {second.why_kept(key, moved or self.boxes[key], moved is not None)}"

    def written(self, key: str) -> str:
        """The shape called key as a line of the board, in the page's own namespace."""
        shape = copy.deepcopy(self._shapes[key])
        for each in shape.iter():
            each.tag = _local(each)
        shape.tail = None
        return ET.tostring(shape, encoding="unicode")


# The id a render gives a shape: an epic's bar, a sub-epic's under it, a story's card under its bar, and a card's actor,
# each by its place and its name's slug; or the thin slice's table.
_MIRO_RENDER_ID = re.compile(r"thin-slice-table|(?=.)(epic-\d+-[^/]+(/sub-\d+-[^/]+-d\d+)*)?(/story-\d+-[^/]+)?(/actor)?")


def _miro_key(index: int, shape: ET.Element) -> str:
    return shape.get("id") or f"<shape {index + 1} with no id>"


def _local(shape: ET.Element) -> str:
    return shape.tag.rpartition("}")[2]


def _miro_box(shape: ET.Element) -> Optional[tuple[float, float, float, float]]:
    """Where the shape stands and how large it is, for one that says both."""
    try:
        return tuple(float(shape.get(side) or "") for side in ("x", "y", "width", "height"))
    except ValueError:
        return None
