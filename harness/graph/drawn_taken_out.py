"""DrawnTakenOut. What a removal of a node takes off the drawings that draw it.

A node removed from the model is no longer drawn, so its cells, left in a drawing, would read as if a person had drawn
them, and a drawing drawn again over it keeps every cell the render does not draw (*KeptDocument*). The removal names
them instead, by identity, never by the words on them: in draw.io each cell whose id is one of the cells the drawing
drew the node by and each cell drawn inside one, with each arrow that starts or ends at one of them; on a whiteboard
each element whose id ends with the first digits of a key the node and the nodes under it were drawn by, with each arrow
that joins one. Every other line of the drawing is as it was."""

from __future__ import annotations

import re
from dataclasses import dataclass

from harness.markdown.format import Format
from harness.whiteboard.whiteboard import Whiteboard

# A draw.io cell, written on its own or wrapped to carry a link, with what it holds, the indent before it and the line
# break after it, so taking it out leaves every other line as it was.
_CELL = re.compile(r'[ \t]*<(mxCell|UserObject)\b[^>]*?(?:/>|>.*?</\1>)[ \t]*(?:\r?\n)?', re.DOTALL)
# An attribute of a cell that names a cell by its id: its own, and the ends of a link.
_NAMING = re.compile(r'(?<![\w-])(?:id|source|target)="([^"]*)"')


@dataclass(frozen=True)
class DrawnTakenOut:
    """The cells and elements of a node removed, and of every node under it: the cells whose ids are cells, the cells
    whose ids start as one of inside does, and the board's elements keyed by keys."""

    cells: frozenset[str] = frozenset()
    inside: frozenset[str] = frozenset()
    keys: frozenset[str] = frozenset()

    def from_drawing(self, format: Format, text: str) -> str:
        """text, a drawing in format, without this removal's cells or elements; text itself when it holds none."""
        if not text.strip():
            return text
        if format.name == "drawio":
            return _CELL.sub(lambda cell: "" if self._cell_goes(cell.group(0)) else cell.group(0), text)
        if format.name == "whiteboard":
            board = Whiteboard.from_text(text)
            return board.save() if board.taken_out(self.keys) else text
        return text

    def _cell_goes(self, cell: str) -> bool:
        """Whether cell, as the drawing writes it, is or names one of the cells taken out."""
        return any(self._is_taken_out(named) for named in _NAMING.findall(cell))

    def _is_taken_out(self, cell_id: str) -> bool:
        return cell_id in self.cells or any(cell_id.startswith(start) for start in self.inside)
