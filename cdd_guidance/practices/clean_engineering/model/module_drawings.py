"""ModuleDrawings. The drawings a module added, renamed or moved draws again: the project's modules drawing, which shows the module,
the modules in it and those that depend on it, and, for a move, the drawing beside each model document of its folder
(card 92a30153e17a)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.change_log import NodeChange
from harness.graph.drawn_again import DrawnAgain, DrawnBefore
from harness.graph.drawn_ids import DrawnKeys
from harness.graph.file_lines import walk
from harness.graph.persistent_node import DRAWN_FORMATS
from harness.graph.practice_drawings import PracticeDrawings
from harness.markdown.format import Format

from cdd_guidance.practices.clean_engineering.model.module_context_files import CARD_NAME

if TYPE_CHECKING:
    from harness.graph.graph import Node

# The ending of a model document's name.
_MODEL_DOCUMENT = "-model.md"


class ModuleDrawings:
    """The drawings that show the module node reads from its folder: what each drew before the move, kept with the
    change, and each drawn again after it, every cell a person placed where it was."""

    def __init__(self, node: "Node") -> None:
        self._node = node
        self._reading = node.practice.reading
        self._graph = self._reading.graph
        self._root = Path(self._reading.in_graph.source_root)
        self._kept_by = PracticeDrawings(node.practice, self._root)

    def modules_before(self, drawing: Path, format: str) -> DrawnBefore:
        """What drawing, the modules drawing in format, draws now of every module it shows (*DrawnBefore*)."""
        self._graph.reads.open_files(self._cards_on_disk)
        return self._before(drawing, format, self._cards(self._reading.in_graph.nodes("Module")))

    def classes_before(self) -> dict[str, dict[str, DrawnBefore]]:
        """What the drawing beside each model document of the folder draws now, by the document and the drawing's format."""
        found: dict[str, dict[str, DrawnBefore]] = {}
        for folder, _, names in walk(self._root / self._node.source.file):
            for name in (each for each in names if each.endswith(_MODEL_DOCUMENT)):
                document = Path(folder) / name
                drawings = {format: drawing for format in DRAWN_FORMATS if (drawing := document.with_suffix(Format(format).extension)).is_file()}
                if not drawings:
                    continue
                self._graph.reads.open_files([document])
                relative = document.relative_to(self._root).as_posix()
                if self._reading.model_documents.model_of(relative) is not None:
                    found[relative] = {format: self._before(drawing, format, [document]) for format, drawing in drawings.items()}
        return found

    def drawn(self, format: str, change: NodeChange, left: str) -> bool:
        """Draw change, the move or the rename of the module from the folder left, in each drawing in format it kept; whether each
        could be drawn."""
        kept = change.written_at.drawings.get(format)
        is_drawn = kept is None or self._modules_drawn(format, DrawnBefore.from_said(kept), left)
        for document in change.written_at.other_drawings:
            said = change.written_at.other_drawing(document, format)
            if said is not None:
                before = DrawnBefore.from_said(said)
                drawing = self._root / self._there(before.drawing, left)
                is_drawn = self._again(drawing, format).renamed(self._kept_by.formats_of(drawing), self._graph, [self._root / self._there(document, left)], before, self._node.path) and is_drawn
        return is_drawn

    def document_drawn(self, format: str, document: str) -> bool:
        """Draw the classes of document, a model document by its path from the project, again in the drawing in format
        beside it; whether it could. A document with no such drawing has nothing to draw."""
        drawing = (self._root / document).with_suffix(Format(format).extension)
        return not drawing.is_file() or self._again(drawing, format).drawn_from_graph(self._kept_by.formats_of(drawing), self._graph, [self._root / document])

    def added(self, drawing: Path, format: str, folder: str) -> bool:
        """Draw the module just added in folder on drawing, the modules drawing in format, with the modules it shows."""
        self._graph.reads.open_files(self._cards_on_disk)
        modules = self._reading.in_graph.nodes("Module")
        again, formats = self._again(drawing, format), self._kept_by.formats_of(drawing)
        stood, keys = self._graph.render_stamps.as_it_is(drawing), again.ids(formats, self._graph, self._cards(modules))
        new = next(node for node in modules if node.source.file == folder)
        shown = [node for node in modules if node is new or node.path in _shown_on(stood, keys)]
        if not again.drawn_from_graph(formats, self._graph, self._cards(shown)):
            return False
        self._boxes_placed(drawing, stood, keys, again.ids(formats, self._graph, self._cards(shown)), new.path)
        return True

    def edited(self, drawing: Path, format: str) -> bool:
        """Draw drawing, the modules drawing in format, again with the modules it shows once the card of the module was
        edited, when it shows that module; a drawing that does not show it is left as it is."""
        self._graph.reads.open_files(self._cards_on_disk)
        modules = self._reading.in_graph.nodes("Module")
        again, formats = self._again(drawing, format), self._kept_by.formats_of(drawing)
        shown = _shown_on(self._graph.render_stamps.as_it_is(drawing), again.ids(formats, self._graph, self._cards(modules)))
        if self._node.path not in shown:
            return True
        return again.drawn_from_graph(formats, self._graph, self._cards([node for node in modules if node.path in shown]))

    def _modules_drawn(self, format: str, before: DrawnBefore, left: str) -> bool:
        """Draw the modules drawing again with the modules it drew, each where it is now, and the module moved, whose box
        goes inside its new parent's; renamed, it stays where it stood."""
        drawing = self._root / self._there(before.drawing, left)
        now = before.drawn_now(self._graph.changes, self._node.path)
        shown = _shown_on(drawing.read_text(encoding="utf-8"), now)
        self._graph.reads.open_files(self._cards_on_disk)
        modules = [node for node in self._reading.in_graph.nodes("Module") if node is self._node or node.path in shown]
        again, formats = self._again(drawing, format), self._kept_by.formats_of(drawing)
        stood = self._graph.render_stamps.as_it_is(drawing)
        if not again.renamed(formats, self._graph, self._cards(modules), before, self._node.path):
            return False
        if left.rpartition("/")[0] != self._node.source.file.rpartition("/")[0]:
            self._boxes_placed(drawing, stood, now, again.ids(formats, self._graph, self._cards(modules)), self._node.path)
        return True

    def _boxes_placed(self, drawing: Path, stood: str, was: DrawnKeys, now: DrawnKeys, path: str) -> None:
        """Stand the box of the module at path inside its parent's on drawing (*ModuleBoxes*), which was stood before it
        was drawn again; was and now are the modules its cells draw, before and after."""
        # The diagram classes the boxes are placed by are made from this model's, so they are not there as it is made.
        from cdd_guidance.practices.clean_engineering.model.module_boxes import BoxesOnDrawing, ModuleBoxes

        stamps = self._graph.render_stamps
        held = stamps.read(drawing)
        placed = ModuleBoxes(BoxesOnDrawing.of(stood), was, BoxesOnDrawing.of(held), now).placed(path)
        if placed != held:
            stamps.write(drawing, placed)
            stamps.redrawn(drawing, held, placed, None)

    def _before(self, drawing: Path, format: str, files: list[Path]) -> DrawnBefore:
        keys = self._again(drawing, format).ids(self._kept_by.formats_of(drawing), self._graph, files)
        return DrawnBefore(*(each.relative_to(self._root).as_posix() for each in (drawing, files[0])), keys, self._node.path, self._graph.changes.last_position)

    def _again(self, drawing: Path, format: str) -> DrawnAgain:
        return DrawnAgain(self._graph.render_stamps, drawing, Format(format), self._kept_by.rendered_by(drawing))

    def _there(self, file: str, left: str) -> str:
        """Where file, by its path from the project before the move, is now."""
        return f"{self._node.source.file}{file[len(left):]}" if file.startswith(f"{left}/") else file

    def _cards(self, modules: list["Node"]) -> list[Path]:
        return [self._root / node.source.file / ".context" / CARD_NAME for node in modules]

    @property
    def _cards_on_disk(self) -> list[Path]:
        return list(self._found(CARD_NAME))

    def _found(self, name: str) -> Iterator[Path]:
        from harness.graph.skipped_folders import WALKS

        yield from (path for path in WALKS.files(self._root, {".md"}, True) if path.name == name)


def _shown_on(text: str, keys: DrawnKeys) -> set[str]:
    """The path of each node a cell of text, a drawing, draws, as keys names the cells."""
    return {path for cell, key in keys.keys.items() if f'"{cell}"' in text for path in key}
