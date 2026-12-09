"""DrawnIds. The ids a render gives a drawing's cells or a board's elements, kept across an edit of the model it draws.

A format's adapter works out each cell's id, or each board element's key, from the node it draws, so a node renamed is
drawn under new ids, and so is every node under it, while a node removed is drawn under none. No practice spells those
ids by hand: the adapter that draws the cells is the only one that names them. So the model the knowledge graph holds is
rendered through the adapter before the graph takes the edit and again after it (*DrawnAgain*), and the two lists of
ids say what the edit changed. For a rename, the ids the two renders write at the same place are paired (``paired``),
since the renders differ only in the names the rename changed, and the drawing's own cells are given their new ids first
(``rekeyed``), so the drawing drawn again finds each where the person left it. For a removal, the ids the second render
no longer writes are the node's, and each cell or element keyed by one, with each that names one, is taken off the
drawing (``taken_out``). Every other line of the drawing is as it was."""

from __future__ import annotations

import re
from collections.abc import Collection
from difflib import SequenceMatcher

from harness.markdown.format import Format
from harness.whiteboard.whiteboard import Whiteboard

# The id of a draw.io cell, written on its own or wrapped to carry a link, in the order the drawing writes its cells.
_CELL_ID = re.compile(r'<(?:mxCell|UserObject)\b[^>]*?(?<![\w-])id="([^"]*)"')
# An attribute of a cell that names a cell by its id: its own, the cell it sits in, and the ends of a link.
_NAMING = re.compile(r'(?<![\w-])(id|parent|source|target)="([^"]*)"')
# A draw.io cell, written on its own or wrapped to carry a link, with what it holds, the indent before it and the line
# break after it, so taking it out leaves every other line as it was.
_CELL = re.compile(r'[ \t]*<(mxCell|UserObject)\b[^>]*?(?:/>|>.*?</\1>)[ \t]*(?:\r?\n)?', re.DOTALL)
_DRAWIO = "drawio"


class DrawnIds:
    """*DrawnIds* read, pair, give and take off the ids of drawings in one format: a draw.io drawing's cells, or a
    whiteboard's elements."""

    def __init__(self, format: Format) -> None:
        self._format = format

    def of(self, text: str) -> list[str]:
        """The ids text, a drawing in the format, gives its cells or elements, in the order it writes them; none for an
        empty drawing."""
        if not text.strip():
            return []
        if self._format.name == _DRAWIO:
            return _CELL_ID.findall(text)
        return [str(element.id) for element in Whiteboard.from_text(text).elements]

    def paired(self, was: list[str], now: list[str]) -> dict[str, str]:
        """Each id the render before an edit gave (was) that the render after it gives as another (now), by the place
        both write it at: ids both write stay, and each run of ids one render writes in place of as many of the
        other's is paired in order."""
        keys: dict[str, str] = {}
        for tag, start, end, now_start, now_end in SequenceMatcher(None, was, now, autojunk=False).get_opcodes():
            if tag == "replace" and end - start == now_end - now_start:
                keys.update(zip(was[start:end], now[now_start:now_end]))
        return keys

    def rekeyed(self, text: str, keys: dict[str, str]) -> str:
        """text, a drawing in the format, with each cell or element keyed by one of keys given its new id, and every
        cell, arrow, order and version that names it naming the new one; text itself when keys name none."""
        if not keys or not text.strip():
            return text
        if self._format.name == _DRAWIO:
            return _NAMING.sub(lambda named: f'{named.group(1)}="{keys.get(named.group(2), named.group(2))}"', text)
        board = Whiteboard.from_text(text)
        return board.save() if board.ids_moved(keys) else text

    def taken_out(self, text: str, ids: Collection[str]) -> str:
        """text, a drawing in the format, without each cell or element keyed by one of ids, each cell drawn inside one
        and each arrow that joins one; text itself when it draws none of them."""
        gone = set(ids)
        if not gone or not text.strip():
            return text
        if self._format.name == _DRAWIO:
            return _CELL.sub(lambda cell: "" if any(named in gone for _, named in _NAMING.findall(cell.group(0))) else cell.group(0), text)
        board = Whiteboard.from_text(text)
        return board.save() if board.taken_off(gone) else text
