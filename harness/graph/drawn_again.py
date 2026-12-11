"""DrawnAgain. A drawing drawn again from the model the graph holds, over the drawing as it is.

An edit that adds a node, or writes a fact a drawing shows on a node's cell, such as a class's stereotypes, changes
more of a drawing than one cell's label: the new node needs a cell of its own, placed among the others. A drawing is
drawn again instead, through the practice's formats, from the model the graph holds of the file the drawing is beside
(``PracticeFormats.drawn_for``), over the drawing as it is, so every cell a person placed, and every cell only the drawing
holds, stays where it was (*KeptDocument*). A whiteboard keeps its
title and the address it was published to, as the Render action saves it. The drawing is written through the text the
graph keeps of it, so a drawing changed by hand is refused (*FileChangedOutside*).

A rename or a removal changes the ids the practice's adapter gives the cells of the node and of every node under it
(*DrawnIds*). Either keeps with its change the ids a render of the model gave before the graph took it, each keyed by the
paths of the nodes it draws (``ids``), since only those tell the node's cells from cells a person drew. A rename pairs
each with the id a render after it gives the cell drawn for the same nodes, the renamed node's path written as it is
now, and gives the drawing's cells their new ids before it is drawn again, so each stays where the person placed it
(``renamed``). A removal keeps only the ids of the cells drawn for the removed node and the nodes under it, and takes
those off the drawing, every other line as it was, with no render after it (``taken_out``)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any

from harness.graph.drawn_ids import DrawnIds, DrawnKeys, DrawnPaths
from harness.guidance.kept_document import KeptDocument
from harness.guidance.practice_formats import RenderRequest
from harness.markdown.format import Format
from harness.whiteboard import Whiteboard

if TYPE_CHECKING:
    from harness.graph.file_texts import FileTexts

_WHITEBOARD = "whiteboard"


@dataclass(frozen=True)
class DrawnBefore:
    """What a drawing drew before an edit, as the edit's change keeps it (``NodeChange.written_at``), read before the
    graph took the edit: the drawing and the file it is beside, each a path from the project's root, the ids the
    practice's adapter gave its cells then, each keyed by the paths of the nodes it draws (``DrawnAgain.ids``), and the
    path the edited node had on the knowledge graph then, which a rename finds its cells' keys under."""

    drawing: str
    file: str
    drawn: DrawnKeys
    path: str = ""

    @property
    def ids(self) -> tuple[str, ...]:
        """The ids the render before the edit gave, in the order it wrote them."""
        return self.drawn.ids

    @property
    def draws_its_node(self) -> bool:
        """Whether the render before the edit drew a cell for the edited node or a node under it, rather than drawing it
        only inside another node's cell, as a UX drawing draws a control in its region's strip of actions."""
        return bool(self.drawn.under(self.path).ids)

    def said(self) -> dict[str, Any]:
        """This as a change keeps it."""
        return {"drawing": self.drawing, "file": self.file, "path": self.path, **self.drawn.said()}

    @classmethod
    def from_said(cls, said: dict[str, Any]) -> DrawnBefore:
        """What a change keeps (``said``)."""
        return cls(str(said["drawing"]), str(said["file"]), DrawnKeys.from_said(said), str(said.get("path", "")))

    def of_its_node(self) -> DrawnBefore:
        """This with only the ids of the cells drawn for the edited node or a node under it (*DrawnKeys* ``under``): what
        a removal of it takes off the drawing, kept with the removal alone, since every other cell stays."""
        return replace(self, drawn=self.drawn.under(self.path))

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

    def drawn(self, formats: Any, drawn: object) -> None:
        """Draw drawn, the model the graph holds, over the drawing through formats, the practice's, keeping what only
        the drawing held."""
        held = self._held
        self._kept_onto(held, formats.render(RenderRequest(self._format, previous=held, drawn=drawn)))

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

    def before(self, formats: Any, graph: Any, file: Path, root: Path, path: str) -> DrawnBefore:
        """What the drawing draws of file, the file it is beside, before an edit the graph has yet to take of the node
        at path, each file's path from root, the project's folder (*DrawnBefore*)."""
        return DrawnBefore(_relative(self._drawing, root), _relative(file, root), self.ids(formats, graph, [file]), path)

    def ids(self, formats: Any, graph: Any, files: list[Path]) -> DrawnKeys:
        """The ids the practice's adapter gives the cells of the model graph holds of files, the file the drawing is
        beside, rendered alone onto no drawing, in the order it writes them, each keyed by the paths of the nodes it
        draws; none when graph holds no model of them."""
        drawn = formats.drawn_for(self._format, graph, files)
        return self._drawn_keys(formats, drawn)[0] if drawn is not None else DrawnKeys()

    def renamed(self, formats: Any, graph: Any, files: list[Path], before: DrawnBefore, now: str) -> bool:
        """Draw a rename of the node at the path it had before (before), at now since, over the drawing from the model graph now holds of
        files, rendered alone: each cell of the drawing keyed by an id the render before the rename gave first
        given the id this render gives the cell drawn for the same nodes, with every cell that names it (*DrawnIds*
        ``paired``), each cell the render before drew for no node that this render no longer draws taken off (*DrawnIds*
        ``unpaired``), then the render written onto the drawing, each cell where the person placed it and what only the
        drawing held kept (*KeptDocument*); whether the graph held a model of files to draw. The render is made onto no
        drawing, since an adapter reading the drawing as it was would find the old name on a cell and keep it as
        something only the drawing held."""
        drawn = formats.drawn_for(self._format, graph, files)
        if drawn is None:
            return False
        after, rendered = self._drawn_keys(formats, drawn)
        ids, drawn_before = DrawnIds(self._format), before.drawn.renamed(before.path, now)
        held = ids.taken_out(self._held, ids.unpaired(drawn_before, after))
        self._kept_onto(ids.rekeyed(held, ids.paired(drawn_before, after)), rendered)
        return True

    def removed(self, formats: Any, graph: Any, files: list[Path], before: DrawnBefore) -> bool:
        """Draw a removal of a node the drawing drew no cell of its own for (before, *DrawnBefore* ``draws_its_node``),
        such as a control drawn in its region's strip of actions, over the drawing from the model graph now holds of
        files: the cells that drew it drawn again without it, each cell given the id the render before gave the cell
        drawn for the same nodes (``renamed``, the node's path unchanged); whether the graph held a model of files to
        draw. A node with cells of its own is taken off with no render (``taken_out``)."""
        return self.renamed(formats, graph, files, before, before.path)

    def taken_out(self, removed: DrawnBefore) -> None:
        """Take a removal off the drawing: each cell the render before it drew for the removed node or a node under it
        (removed, *DrawnBefore* ``of_its_node``), each cell drawn inside one and each arrow that joins one, every other
        line as it was. Nothing is rendered after the removal, since the cells it takes off are known by their paths."""
        self._written(DrawnIds(self._format).taken_out(self._held, removed.of_its_node().ids))

    def _drawn_keys(self, formats: Any, drawn: object) -> tuple[DrawnKeys, Any]:
        """drawn rendered alone onto no drawing, and the ids it gives its cells, each keyed by the paths of the nodes
        the adapter says it draws (*DrawnPaths*)."""
        with DrawnPaths.gathering() as keys:
            rendered = formats.render(RenderRequest(self._format, previous="", drawn=drawn))
        return DrawnIds(self._format).keyed(str(rendered.content), keys), rendered

    @property
    def _held(self) -> str:
        return "".join(self._texts.of(self._drawing))

    def _written(self, text: str) -> None:
        """Write text as the drawing, through the text the graph keeps of it, when it differs."""
        if text != self._held:
            self._texts.write(self._drawing, text.splitlines(keepends=True))


def _relative(path: Path, root: Path) -> str:
    return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
