"""RemovalWritten. A removal of a node written in a format other than the node's own, from what the change keeps.

A removal takes the node off the knowledge graph, so a format that writes it after, whether right after the edit is
answered or later through ``graph.synch`` once a failed write is fixed, cannot find the node to ask where it was drawn
or declared. The removal's change keeps that instead (``NodeChange.written_at``), read while the node was still on the
graph: for a drawing, the drawing beside the node's file and the cells and board elements that drew it and every node
under it (*DrawnTakenOut*); for code, the files that declare it. Each format writes the removal from there alone, so
the formats stay independent of each other and of the graph."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.drawn_taken_out import DrawnTakenOut
from harness.markdown.format import Format

if TYPE_CHECKING:
    from harness.graph.change_log import NodeChange
    from harness.graph.file_texts import FileTexts

# The group of the formats that draw a model, whose removal takes the node's cells or elements off the drawing.
_DRAWINGS = "diagram"


class RemovalWritten:
    """*RemovalWritten* writes one removal, the change, in the files of the project at root."""

    def __init__(self, texts: FileTexts, root: Path, change: NodeChange) -> None:
        self._texts = texts
        self._root = root
        self._change = change

    def written_in(self, format: str) -> bool:
        """Write the removal in format; whether it could. A drawing takes off the cells or elements that drew the node,
        every other line as it was, and passes when nothing beside the node's file drew it. Code passes a node no code
        declared, and cannot yet take out one it did. A format the change keeps no place of, such as the card a model
        document gave a class, cannot be written once the node is gone."""
        place = self._change.written_at.get(format)
        if Format(format).is_code:
            return not place
        if Format(format).group != _DRAWINGS:
            return False
        if not place:
            return True
        drawing = self._root / place["drawing"]
        text = "".join(self._texts.of(drawing))
        left = DrawnTakenOut.from_said(place).from_drawing(Format(format), text)
        if left != text:
            self._texts.write(drawing, left.splitlines(keepends=True))
        return True

    @classmethod
    def kept_for(cls, drawings: dict[str, tuple[Path, DrawnTakenOut]], code: dict[str, list[Path]], root: Path) -> dict:
        """What a removal's change keeps (``NodeChange.written_at``): each drawing by its format, with what the removal
        takes off it, and each code format's files that declare the node, each path from root."""
        kept: dict = {format: {"drawing": _relative(drawing, root), **taken_out.said()} for format, (drawing, taken_out) in drawings.items()}
        kept.update({format: [_relative(file, root) for file in files] for format, files in code.items() if files})
        return kept


def _relative(path: Path, root: Path) -> str:
    return Path(path).resolve().relative_to(root.resolve()).as_posix()
