"""RemovalWritten. A removal of a node written in a format other than the node's own, from what the change keeps.

A removal takes the node off the knowledge graph, so a format that writes it after, whether right after the edit is
answered or later through ``graph.synch`` once a failed write is fixed, cannot find the node to ask where it was drawn
or declared. The removal's change keeps that instead (``NodeChange.written_at``), read while the node was still on the
graph: for a drawing, the drawing beside the node's file and the ids the practice's adapter gave its cells then
(*DrawnBefore*), so the drawing takes off the cells a render after the removal no longer gives; for code, the files that
declare it. Each format writes the removal from there alone, so
the formats stay independent of each other and of the graph. For a file that writes the node's own lines besides
the one its tools named, such as the card a model document gives a class code declares, the change keeps the file, and
the graph finds the node there again by its path (``Graph._card_taken_out``)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from harness.graph.drawn_again import DrawnBefore
from harness.markdown.format import Format

if TYPE_CHECKING:
    from harness.graph.change_log import NodeChange
    from harness.graph.file_texts import FileTexts

# The group of the formats that draw a model, whose removal takes the node's cells or elements off the drawing.
_DRAWINGS = "diagram"


class RemovalWritten:
    """*RemovalWritten* writes one removal, the change, in the files of the project at root, a drawing through formats,
    the practice's, from the model graph holds once the node is off it."""

    def __init__(self, texts: FileTexts, root: Path, change: NodeChange, formats: Any, graph: Any) -> None:
        self._texts = texts
        self._root = root
        self._change = change
        self._formats = formats
        self._graph = graph

    def written_in(self, format: str) -> bool:
        """Write the removal in format; whether it could. A drawing takes off the cells or elements a render no longer
        gives (*DrawnAgain* ``taken_out``), every other line as it was, and passes when nothing beside the node's file
        drew it. Code passes a node no code
        declared, and cannot yet take out one it did. Any other format, such as the card a model document gave a class,
        is written by the graph, which finds the node in the file the change keeps by its path (``card_of``)."""
        place = self._change.written_at.get(format)
        if Format(format).is_code:
            return not place
        if Format(format).group != _DRAWINGS:
            return False
        if not place:
            return True
        before = DrawnBefore.from_said(place)
        before.again(self._texts, self._root, Format(format)).taken_out(self._formats, self._graph, [before.file_in(self._root)], list(before.ids))
        return True

    def card_of(self, format: str) -> str:
        """The file that wrote the node's own lines in format besides the file its tools named, as the change keeps it,
        from the project's root; empty when it keeps none."""
        place = self._change.written_at.get(format)
        return place.get("card", "") if isinstance(place, dict) else ""

    @classmethod
    def kept_for(cls, drawings: dict[str, DrawnBefore], code: dict[str, list[Path]], root: Path, cards: dict[str, Path]) -> dict:
        """What a removal's change keeps (``NodeChange.written_at``): what each drawing drew before it, by its format,
        each code format's files that declare the node, and each other format's file that writes its own lines (cards),
        each path from root."""
        kept: dict = {format: before.said() for format, before in drawings.items()}
        kept.update({format: [_relative(file, root) for file in files] for format, files in code.items() if files})
        kept.update({format: {"card": _relative(file, root)} for format, file in cards.items()})
        return kept


def _relative(path: Path, root: Path) -> str:
    return Path(path).resolve().relative_to(root.resolve()).as_posix()
