"""RealizationDocuments: the realization documents kept in the .context folders beside what a practice reads."""

from __future__ import annotations

from pathlib import Path, PurePosixPath
from harness.graph.file_lines import text_at

# How a realization document is named, whichever practice wrote it: a BDD realization (``{scope}-bdd-realization.md``)
# and a scenario realization (``{scope}-scenario-realization.md``) alike. The practice that reads one decides from what
# it holds whether it realizes what that practice read, since a document named for one may hold the other's.
_REALIZATION_ENDING = "-realization.md"
_CONTEXT = ".context"


def is_realization_document(file: Path) -> bool:
    """Whether file is named as a realization document of any practice."""
    return file.name.endswith(_REALIZATION_ENDING)


class RealizationDocuments:
    """The realization documents in the ``.context`` folders at and above each file one read of a practice read, under
    the folder it reads from, each named from that folder. A realization draws the calls of what a practice read, the
    spec tree of a BDD spec or the steps of a story's scenarios, so the practice whose nodes it names places it at the
    fidelity that writes it, besides any nodes a practice reads from it, as BDD reads a spec from its own, and no
    fidelity has to find it by its declared pattern. Each folder is looked in once, and each document read once, for one read of the practice."""

    def __init__(self, root: Path) -> None:
        self._root = root
        # The realization documents in each .context folder, by the folder's path from the root.
        self._in_folder: dict[str, list[str]] = {}
        # Each realization document's lines, by its path from the root.
        self._lines: dict[str, list[str]] = {}

    def near(self, file: str) -> list[str]:
        """The realization documents in the ``.context`` folders of the folders holding file, nearest first: a folder
        that is a ``.context`` itself and the ``.context`` inside each folder, up to the root."""
        found: list[str] = []
        for folder in PurePosixPath(file).parents:
            if ".." in folder.parts:
                continue
            for context in self._context_folders(folder):
                found.extend(document for document in self._documents_in(context) if document not in found)
        return found

    def lines_of(self, document: str) -> list[str]:
        """The lines of the realization document at document, from the root; none when it cannot be read."""
        if document not in self._lines:
            try:
                self._lines[document] = text_at(self._root / document, errors="replace").splitlines()
            except OSError:
                self._lines[document] = []
        return self._lines[document]

    def _context_folders(self, folder: PurePosixPath) -> list[str]:
        own = [folder.as_posix()] if folder.name == _CONTEXT else []
        return [*own, (folder / _CONTEXT).as_posix()]

    def _documents_in(self, context: str) -> list[str]:
        if context not in self._in_folder:
            folder = self._root / context
            documents = sorted(folder.glob(f"*{_REALIZATION_ENDING}")) if folder.is_dir() else []
            self._in_folder[context] = [PurePosixPath(context, document.name).as_posix() for document in documents if document.is_file()]
        return self._in_folder[context]
