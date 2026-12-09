"""DrawnAgain. A drawing drawn again from the model the graph holds, over the drawing as it is.

An edit that adds a node, or writes a fact a drawing shows on a node's cell, such as a class's stereotypes, changes
more of a drawing than one cell's label: the new node needs a cell of its own, placed among the others. A drawing is
drawn again instead, through the practice's formats, from the model the graph holds of the file the drawing is beside
(``PracticeFormats.drawn_for``), over the drawing as it is, so every cell a person placed, and every cell only the drawing
holds, stays where it was (*KeptDocument*), but for the cells of a node removed (*DrawnTakenOut*). A whiteboard keeps its
title and the address it was published to, as the Render action saves it. The drawing is written through the text the
graph keeps of it, so a drawing changed by hand is refused (*FileChangedOutside*).

A rename or a removal changes the ids the practice's adapter gives the cells of the node and of every node under it
(*DrawnIds*). A rename pairs the ids the drawing holds, which the render before it gave, with those a render after it
gives, and gives the drawing's cells their new ids before it is drawn again, so each stays where the person placed it
(``renamed``). A removal keeps with its change the ids a render of the model gave before the graph took it (``ids``),
since only those tell the node's cells from cells a person drew, and takes off the cells whose ids a render after it no
longer gives, every other line as it was (``taken_out``)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from harness.graph.drawn_ids import DrawnIds
from harness.guidance.kept_document import KeptDocument
from harness.guidance.practice_formats import RenderRequest
from harness.markdown.format import Format
from harness.whiteboard import Whiteboard

if TYPE_CHECKING:
    from harness.graph.drawn_taken_out import DrawnTakenOut
    from harness.graph.file_texts import FileTexts

_WHITEBOARD = "whiteboard"


@dataclass(frozen=True)
class DrawnBefore:
    """What a drawing drew before an edit, as the edit's change keeps it (``NodeChange.written_at``), read before the
    graph took the edit: the drawing and the file it is beside, each a path from the project's root, and the ids the
    practice's adapter gave its cells then (``DrawnAgain.ids``)."""

    drawing: str
    file: str
    ids: tuple[str, ...]

    def said(self) -> dict[str, Any]:
        """This as a change keeps it."""
        return {"drawing": self.drawing, "file": self.file, "ids": list(self.ids)}

    @classmethod
    def from_said(cls, said: dict[str, Any]) -> DrawnBefore:
        """What a change keeps (``said``)."""
        return cls(str(said["drawing"]), str(said["file"]), tuple(said.get("ids", ())))

    def again(self, texts: FileTexts, root: Path, format: Format) -> DrawnAgain:
        """The drawing, drawn again over the text texts keeps of it, root the project's folder."""
        return DrawnAgain(texts, root / self.drawing, format)

    def file_in(self, root: Path) -> Path:
        """The file the drawing is beside, in the project at root."""
        return root / self.file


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
        self._kept_onto(before, formats.render(RenderRequest(self._format, previous=before, drawn=drawn)))

    def _kept_onto(self, before: str, rendered: Any) -> None:
        """Write rendered, a render of the model, onto before, the drawing as it is to be drawn over, keeping each cell
        a person placed where they placed it and what only the drawing held (*KeptDocument*)."""
        kept = KeptDocument(self._format, rendered.layout_kept, self._drawing, rewritten=rendered.rewritten).onto(before, str(rendered.content)).text
        if self._format.name == _WHITEBOARD:
            kept = Whiteboard.published_to(Whiteboard.titled_for(kept, self._drawing), Whiteboard.board_in(before, self._drawing))
        self._written(kept)

    def drawn_from_graph(self, formats: Any, graph: Any, files: list[Path]) -> bool:
        """Draw the model graph holds of files, the file the drawing is beside, over the drawing; whether the graph held
        a model of them to draw."""
        drawn = formats.drawn_for(self._format, graph, files)
        if drawn is None:
            return False
        self.drawn(formats, drawn)
        return True

    def before(self, formats: Any, graph: Any, file: Path, root: Path) -> DrawnBefore:
        """What the drawing draws of file, the file it is beside, before an edit the graph has yet to take, each path
        from root, the project's folder (*DrawnBefore*)."""
        return DrawnBefore(_relative(self._drawing, root), _relative(file, root), tuple(self.ids(formats, graph, [file])))

    def ids(self, formats: Any, graph: Any, files: list[Path]) -> list[str]:
        """The ids the practice's adapter gives the cells of the model graph holds of files, the file the drawing is
        beside, rendered alone onto no drawing, in the order it writes them; none when graph holds no model of them."""
        drawn = formats.drawn_for(self._format, graph, files)
        return self._ids_of(formats, drawn) if drawn is not None else []

    def renamed(self, formats: Any, graph: Any, files: list[Path]) -> bool:
        """Draw a rename over the drawing from the model graph now holds of files, rendered alone: each cell of the
        drawing keyed by an id this render gives as another, at the same place among the ids both write, first given
        the new one, with every cell that names it (*DrawnIds* ``paired``), then the render written onto the drawing,
        each cell where the person placed it and what only the drawing held kept (*KeptDocument*); whether the graph
        held a model of files to draw. A drawing is written by a render of the graph's model, so the ids it holds are
        those a render gave before the rename, and pairing them needs no render of the model as it was. The render is
        made onto no drawing, since an adapter reading the drawing as it was would find the old name on a cell and keep
        it as something only the drawing held."""
        drawn = formats.drawn_for(self._format, graph, files)
        if drawn is None:
            return False
        rendered = formats.render(RenderRequest(self._format, previous="", drawn=drawn))
        ids = DrawnIds(self._format)
        held = self._held
        self._kept_onto(ids.rekeyed(held, ids.paired(ids.of(held), ids.of(str(rendered.content)))), rendered)
        return True

    def taken_out(self, formats: Any, graph: Any, files: list[Path], was: list[str]) -> None:
        """Take a removal off the drawing: each cell keyed by an id the render before the removal gave (was) that a
        render of the model graph now holds of files no longer gives, each cell drawn inside one and each arrow that
        joins one, every other line as it was."""
        drawn = formats.drawn_for(self._format, graph, files)
        now = set(self._ids_of(formats, drawn)) if drawn is not None else set()
        self._written(DrawnIds(self._format).taken_out(self._held, [cell for cell in was if cell not in now]))

    def _ids_of(self, formats: Any, drawn: object) -> list[str]:
        return DrawnIds(self._format).of(str(formats.render(RenderRequest(self._format, previous="", drawn=drawn)).content))

    @property
    def _held(self) -> str:
        return "".join(self._texts.of(self._drawing))

    def _written(self, text: str) -> None:
        """Write text as the drawing, through the text the graph keeps of it, when it differs."""
        if text != self._held:
            self._texts.write(self._drawing, text.splitlines(keepends=True))


def _relative(path: Path, root: Path) -> str:
    return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
