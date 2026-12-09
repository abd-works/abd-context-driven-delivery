"""DrawnAgain. A drawing drawn again from the model the graph holds, over the drawing as it is.

An edit that adds a node, or writes a fact a drawing shows on a node's cell, such as a class's stereotypes, changes
more of a drawing than one cell's label: the new node needs a cell of its own, placed among the others. A drawing is
drawn again instead, through the practice's formats, from the model the graph holds of the file the drawing is beside
(``PracticeFormats.drawn_for``), over the drawing as it is, so every cell a person placed, and every cell only the drawing
holds, stays where it was (*KeptDocument*), but for the cells of a node removed (*DrawnTakenOut*). A whiteboard keeps its
title and the address it was published to, as the Render action saves it. The drawing is written through the text the
graph keeps of it, so a drawing changed by hand is refused (*FileChangedOutside*)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from harness.guidance.kept_document import KeptDocument
from harness.guidance.practice_formats import RenderRequest
from harness.markdown.format import Format
from harness.whiteboard import Whiteboard

if TYPE_CHECKING:
    from harness.graph.drawn_taken_out import DrawnTakenOut
    from harness.graph.file_texts import FileTexts

_WHITEBOARD = "whiteboard"


class DrawnAgain:
    """*DrawnAgain* draws one drawing again, in its format, over the text the graph keeps of it."""

    def __init__(self, texts: FileTexts, drawing: Path, format: Format) -> None:
        self._texts = texts
        self._drawing = drawing
        self._format = format

    def drawn(self, formats: Any, drawn: object, taken_out: DrawnTakenOut | None = None) -> None:
        """Draw drawn, the model the graph holds, over the drawing through formats, the practice's, keeping what only
        the drawing held but for the cells of a node removed (taken_out)."""
        held = "".join(self._texts.of(self._drawing))
        before = taken_out.from_drawing(self._format, held) if taken_out is not None else held
        rendered = formats.render(RenderRequest(self._format, previous=before, drawn=drawn))
        kept = KeptDocument(self._format, rendered.layout_kept, self._drawing, rewritten=rendered.rewritten).onto(before, str(rendered.content)).text
        if self._format.name == _WHITEBOARD:
            kept = Whiteboard.published_to(Whiteboard.titled_for(kept, self._drawing), Whiteboard.board_in(before, self._drawing))
        if kept != held:
            self._texts.write(self._drawing, kept.splitlines(keepends=True))

    def drawn_from_graph(self, formats: Any, graph: Any, files: list[Path]) -> bool:
        """Draw the model graph holds of files, the file the drawing is beside, over the drawing; whether the graph held
        a model of them to draw."""
        drawn = formats.drawn_for(self._format, graph, files)
        if drawn is None:
            return False
        self.drawn(formats, drawn)
        return True
