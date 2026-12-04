"""DrawnDocuments: the drawings rendered beside what the Clean Engineering practice reads, placed with what they draw;
and DrawingsRead, the model each of those drawings holds, which the graph's reading keeps."""

from __future__ import annotations

from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any, Callable

from harness.graph.documents_read import DocumentsRead
from harness.markdown.format import Format

if TYPE_CHECKING:
    from harness.guidance.practice_formats import PracticeFormats

# The formats a module map or a model document is drawn in beside its markdown, which draw the nodes the markdown holds.
_DRAWING_SUFFIXES = (".drawio", ".whiteboard")
# The drawing of a project's modules, named from the folder the practice reads from, as the modules fidelity writes it.
_MODULES_DRAWING = ".context/modules"


class DrawnDocuments:
    """The drawings rendered from what one read of the practice read, under the folder it reads from: the drawio and
    whiteboard beside each model document, and the project's drawio and whiteboard of its modules. No reading reads a
    drawing, so each is placed at the fidelity of the nodes it draws, and no fidelity has to find it by its declared
    pattern. Each drawing is looked for once, so a graph of many nodes asks the file system once for each document."""

    def __init__(self, root: Path) -> None:
        self._root = root
        # The drawings found beside each file, by the file's path from the root.
        self._found: dict[str, list[str]] = {}

    def beside(self, document: str) -> list[str]:
        """The drawings beside the markdown document at document, named as it is; none for any other file."""
        if not document.endswith(".md"):
            return []
        return self._drawings_of(PurePosixPath(document).with_suffix("").as_posix())

    def of_modules(self) -> list[str]:
        """The drawings of the project's modules, while they are there."""
        return self._drawings_of(_MODULES_DRAWING)

    def _drawings_of(self, stem: str) -> list[str]:
        if stem not in self._found:
            drawings = [f"{stem}{suffix}" for suffix in _DRAWING_SUFFIXES]
            self._found[stem] = [drawing for drawing in drawings if (self._root / drawing).is_file()]
        return self._found[stem]


def is_drawing(file: Path) -> bool:
    """Whether file is in a format a drawing beside a document is rendered in."""
    return Path(file).suffix in _DRAWING_SUFFIXES


class DrawingsRead:
    """The model each drawing beside a document the reading reads holds, by the drawing's path from the reading's root,
    read in the practice's format of the drawing. A render of the drawing draws that model rather than reading the
    drawing again. A drawing is read the first time it is asked for, since a refresh read in a worker process, or a graph
    read back from a saved file, read none here, and again once it was written since (*DocumentsRead*). Each part of the
    model carries the identity it was drawn with, by which the reading links it to its node."""

    def __init__(self, root: Path, formats: PracticeFormats, kept: Callable[[Path], bool]) -> None:
        self.root = root
        self._formats = formats
        # Whether the reading keeps the drawing at a path: one drawn beside a document it reads.
        self._kept = kept
        self._held: dict[str, Any] = {}
        self._read = DocumentsRead()

    def of(self, relative: str) -> Any | None:
        """The model the drawing at relative, named from the root, holds; none for a file that is no drawing the
        reading keeps, or is not there."""
        file = self.root / relative
        if not (is_drawing(file) and self._kept(file) and file.is_file()):
            return None
        if relative not in self._held or self._read.is_written_since(relative, file):
            self._read.read(relative, file)
            self._held[relative] = self._formats.parse(Format.from_extension(file.suffix), file.read_text(encoding="utf-8"))
        return self._held[relative]
