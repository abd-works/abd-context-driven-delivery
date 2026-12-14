"""DrawnDocuments: the drawings rendered beside what the Clean Engineering practice reads, placed with what they draw. A
drawing is a render format: the graph holds nothing of it (CDR 0006), so a render of it reads it from disk."""

from __future__ import annotations

from pathlib import Path, PurePosixPath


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
