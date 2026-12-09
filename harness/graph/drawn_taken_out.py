"""DrawnTakenOut. What a removal of a node takes off the drawings that draw it.

A node removed from the model is no longer drawn, so its cells, left in a drawing, would read as if a person had drawn
them, and a drawing drawn again over it keeps every cell the render does not draw (*KeptDocument*). The removal names
them instead, by identity, never by the words on them: in draw.io each cell whose id is one the node's kind gives it
(``PersistentNode.cell_id_of`` and ``redrawn_cell_ids_of``) and each cell drawn inside one (``inner_cell_ids_of``), with
each arrow that starts or ends at one of them; on a whiteboard each element whose id ends with the first digits of a key
the node and the nodes under it were drawn by (``PersistentNode.board_keys_renamed``), with each arrow that joins one.
Every other line of the drawing is as it was."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from harness.markdown.format import Format
from harness.whiteboard.whiteboard import Whiteboard

if TYPE_CHECKING:
    from harness.graph.persistent_node import PersistentNode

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

    @classmethod
    def of(cls, node: PersistentNode, path: str, name: str) -> DrawnTakenOut:
        """What a drawing draws node at path called name by, read before it is taken off the knowledge graph, while
        the nodes under it are still there to key the board's elements of: the cell its kind's id names, each that
        draws it again, the cells drawn inside them, and the keys of its board elements and of every node under it."""
        redrawn = node.redrawn_cell_ids_of(path, name)
        return cls(
            frozenset({node.cell_id_of(path, name), *redrawn}),
            frozenset({node.inner_cell_ids_of(path, name), *(f"{cell}/" for cell in redrawn)}),
            frozenset(node.board_keys_renamed(node.change("remove", {}))[0]),
        )

    def said(self) -> dict[str, list[str]]:
        """The removal as a change keeps it (``NodeChange.written_at``)."""
        return {"cells": sorted(self.cells), "inside": sorted(self.inside), "keys": sorted(self.keys)}

    @classmethod
    def from_said(cls, said: dict[str, Any]) -> DrawnTakenOut:
        """The removal a change keeps (``said``)."""
        return cls(frozenset(said.get("cells", ())), frozenset(said.get("inside", ())), frozenset(said.get("keys", ())))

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
