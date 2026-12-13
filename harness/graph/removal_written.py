"""RemovalWritten. A removal of a node written in a format other than the node's own, from what the change keeps.

A removal takes the node off the knowledge graph, so a format that writes it after, whether right after the edit is
answered or later through ``graph.synch`` once a failed write is fixed, cannot find the node to ask where it was drawn
or declared. The removal's change keeps that instead (``NodeChange.written_at``, *RemovalPlaces*), read while the node
was still on the graph: for a drawing, the drawing beside the node's file and the ids the practice's adapter gave its
cells then, of the node and the nodes under it alone (*DrawnBefore*), so the drawing takes those cells off. Each format
writes the removal from there alone, so the formats stay independent of each other and of the graph. A file that
writes the node's own lines besides the one its tools named, such as the card a model document gives a class code
declares, and the code that declares it, are written by the node's kind, which finds the node there again by its path
(``PersistentNode.removed_from_card``, ``removed_from_code``)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, TYPE_CHECKING

from harness.graph.drawn_again import DrawnBefore
from harness.markdown.format import Format

if TYPE_CHECKING:
    from harness.graph.change_log import NodeChange
    from harness.graph.file_texts import FileTexts

# The group of the formats that draw a model, whose removal takes the node's cells or elements off the drawing.
_DRAWINGS = "diagram"


class RemovalWritten:
    """*RemovalWritten* writes one removal, the change, in the files of the project at root, a drawing from the cells
    the change keeps of the removed node."""

    def __init__(self, texts: FileTexts, root: Path, change: NodeChange, graph: Any = None) -> None:
        self._texts = texts
        self._root = root
        self._change = change
        # The graph whose last render of each drawing is kept without the removal (*RendersKept* ``taken_out``).
        self._graph = graph

    def written_in(self, format: str) -> bool:
        """Write the removal in format, a drawing; whether it could. A drawing takes off the cells or elements the render
        before the removal drew for the node and the nodes under it (*DrawnAgain* ``taken_out``), every other line as
        it was, and passes when nothing beside the node's file drew it. Any other format is not written here: code takes the node's declaration out through its
        kind, which spans it (``PersistentNode.removed_from_code``)."""
        places = self._change.written_at
        if Format(format).group != _DRAWINGS:
            return False
        drawn = places.drawings.get(format)
        if not drawn:
            return True
        before = DrawnBefore.from_said(drawn)
        before.again(self._texts, self._root, Format(format)).taken_out(before, self._graph)
        return True
