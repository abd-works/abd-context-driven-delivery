"""DrawnTakenOut. What a removal of a node takes off the drawings of its file before they are drawn again.

A model's drawing, such as a story map's, is drawn again after an edit over the drawing already there, and the drawing
keeps every cell the render does not draw (*KeptDocument*), since a person may have drawn it. A node removed from the
model is no longer drawn, so its cells would be kept as if a person had drawn them. The removal names them instead, by
identity, never by the words on them: in draw.io the cell whose id is the node's path and each cell drawn inside it (its
id and a `/`), with each arrow that starts or ends at one of them; on a whiteboard each element whose id ends with the
first digits of a key the node and the nodes under it were drawn by (*WhiteboardNode* ``board_keys_renamed``)."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from harness.markdown.format import Format
from harness.whiteboard.whiteboard import ElementId


@dataclass(frozen=True)
class DrawnTakenOut:
    """The cells and elements of the node at path, removed, and of every node under it, which the board keyed by keys."""

    path: str
    keys: frozenset[str] = frozenset()

    def from_drawing(self, format: Format, text: str) -> str:
        """text, a drawing in format, without this removal's cells or elements; text itself when it holds none."""
        if not text.strip():
            return text
        if format.name == "drawio":
            return self._from_drawio(text)
        if format.name == "whiteboard":
            return self._from_whiteboard(text)
        return text

    def _is_taken_out(self, cell_id: str) -> bool:
        return cell_id == self.path or cell_id.startswith(f"{self.path}/")

    def _from_drawio(self, text: str) -> str:
        root = ET.fromstring(text)
        taken = False
        for parent in list(root.iter()):
            for cell in [child for child in parent if child.tag == "mxCell" and self._cell_goes(child)]:
                parent.remove(cell)
                taken = True
        return ET.tostring(root, encoding="unicode") if taken else text

    def _cell_goes(self, cell: ET.Element) -> bool:
        return any(self._is_taken_out(cell.get(attribute) or "") for attribute in ("id", "source", "target"))

    def _from_whiteboard(self, text: str) -> str:
        board = json.loads(text)
        elements = board.get("elements", {})
        gone = {name for name in elements if self._is_keyed(name)}
        if not gone:
            return text
        board["elements"] = {name: element for name, element in elements.items() if name not in gone}
        board["order"] = [name for name in board.get("order", []) if name not in gone]
        return json.dumps(board)

    def _is_keyed(self, name: str) -> bool:
        digits = name.rpartition(ElementId.SEPARATOR)[2]
        return bool(digits) and any(key.startswith(digits) for key in self.keys)
