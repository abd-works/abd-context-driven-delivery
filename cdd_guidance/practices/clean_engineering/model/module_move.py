"""ModuleMove. A module moved under another (``module.move_under``): its folder with everything in it, and each import,
link and setting of the project that names it (card 92a30153e17a)."""

from __future__ import annotations

import shutil
import sys
from collections.abc import Sequence
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from harness.graph.file_lines import long_path, text_waiting, walk
from harness.graph.edit_in_log import same_text
from harness.graph.file_texts import FileChangedOutside
from harness.graph.files_waiting import text_on_disk
from harness.graph.persistent_node import DRAWN_FORMATS
from harness.graph.skipped_folders import CONTEXT_FOLDER, skips_folder
from harness.markdown.format import Format

from cdd_guidance.practices.clean_engineering.model.moved_cards import CardAt, CardsOfFolder, MovedCards, documents_linking, model_document_in
from cdd_guidance.practices.clean_engineering.model.moved_folder import MovedFolder, lines_told
from cdd_guidance.practices.clean_engineering.model.project_texts import ProjectTexts, is_drawing
from cdd_guidance.practices.clean_engineering.model.python.package_imports import ImportCannotFollow

if TYPE_CHECKING:
    from harness.graph.practice_reading import PracticeReading

# What Python keeps of the code it ran, which it makes again and no move takes along.
_KEPT_BY_PYTHON = "__pycache__"
# The folders no move takes apart file by file.
_NOT_MOVED = frozenset({".git", "node_modules", ".venv", "venv"})


class ModuleNotMovable(ValueError):
    """A module was asked to move where it cannot go, or something stands in the way of moving it; nothing is written. It
    names the module, where it was asked to go, and why."""

    def __init__(self, module: str, to: str, why: str) -> None:
        super().__init__(f"{module} cannot be moved to {to}: {why}")


class ModuleMove:
    """The move of the folder at left, by its path from the project at root, to to, with every change to the project's
    files it asks for worked out before the first is written. reading is the practice's, whose graph reads them again."""

    def __init__(self, reading: "PracticeReading", left: str, to: str) -> None:
        self._reading, self._left, self.to = reading, left, to
        self._graph, self._root = graph, root = reading.graph, Path(reading.in_graph.source_root)
        self._folder = MovedFolder(root, left, to)
        self._texts = ProjectTexts(graph, root)
        # What each text holds now, and what it is to hold, of those that move and those that name the module.
        self._held: dict[str, str] = {}
        self._after: dict[str, str] = {}
        # Each line the move leaves naming the old place, or counting its way out of the folder, by its file.
        self.mentions_left: list[str] = []
        # Each drawing that shows a card the move took to another document.
        self._drawings_behind: list[str] = []

    def checked(self) -> "ModuleMove":
        """This move, once nothing refuses it (*ModuleNotMovable*): a place inside the module itself, one that is there
        already or that no read of the project looks in, a file of the module changed since the graph read it or that
        waits to be written, and an import that cannot name the module where it goes."""
        self._refused_by_place()
        self._refused_by_its_files()
        self._held = dict(self._texts.naming(self._left, whole_folder=self._left))
        self._rewritten()
        self._cards_taken()
        self._refused_by_what_it_writes()
        self.mentions_left = [*self._drawings_behind, *(lines_told(self._folder.there(file), lines) for file, text in sorted(self._after.items()) if not is_drawing(file) and (lines := self._folder.lines_left(file, text)))]
        return self

    def _rewritten(self) -> None:
        """Work out what each file that names the folder says once it is there."""
        self._folder.roots_found(self._held)
        try:
            after = {file: self._folder.rewritten(file, text) for file, text in self._held.items()}
        except ImportCannotFollow as refused:
            raise self._refusal(str(refused)) from refused
        for file, text in after.items():
            self._folder.anchors_kept(self._folder.there(file), self._held[file], text)
        self._after = {file: self._folder.anchors_followed(self._folder.there(file), text) for file, text in after.items()}

    def _refused_by_what_it_writes(self) -> None:
        for file, text in self._after.items():
            if text != self._held[file]:
                self._refused_by_one_waiting(file)
            unreadable = self._folder.unreadable(self._folder.there(file), self._held[file], text)
            if unreadable:
                raise self._refusal(f"{unreadable}; choose another place, or change that line first")

    def made(self, read_with: Sequence[Path] = ()) -> None:
        """Move each file of the folder, write each other file the move changes, take the emptied folder away, and have
        the graph read them all again, with read_with, what the module at its new place is found by. A write that fails is
        taken back by the edit that made the move, which puts every file it wrote as it was and reads the folders again
        (*FilesOfEdit*): a code file is written at its very end, once the graph has read the module at its new place."""
        texts, moved, folders = self._graph.file_texts, self._files, self._folders
        texts.note_folders([self._root / each for each in dict.fromkeys([*folders, *map(self._folder.there, folders)])])
        changed = [file for file, text in self._after.items() if not self._folder.holds(file) and text != self._held[file]]
        try:
            for file in moved:
                texts.move(self._root / file, self._root / self._folder.there(file), self._after.get(file))
            for file in changed:
                texts.write_now(self._root / file, self._after[file], made_from=self._held[file])
        except FileChangedOutside as changed_now:
            # A person saved it between the check and the write: what has moved is put back, as for any write that fails.
            raise self._refusal(f"{self._texts.from_root(changed_now.path)} changed as the module moved; move it again") from changed_now
        shutil.rmtree(long_path(self._root / self._left), ignore_errors=True)
        read_again = [*moved, *map(self._folder.there, moved), *changed, *folders, *map(self._folder.there, folders)]
        self._graph.reads.refresh([*(str(self._root / each) for each in dict.fromkeys(read_again)), *map(str, read_with)], checks=False)

    def _cards_taken(self) -> None:
        """Take the card of each class of the folder that a model document outside it describes no more to the document
        that describes it where it goes, with the links that name it (*MovedCards*), and tell each drawing beside one of
        them, which shows the card where it was; refused when no document does."""
        going = CardsOfFolder(self._reading, self._left, self.to).found
        if not going:
            return
        was = {self._folder.there(file): file for file in self._after}

        def text_now(document: str) -> str:
            file = was.setdefault(document, document)
            if file not in self._after:
                self._held[file] = self._after[file] = self._texts.text(file)
            return self._after[file]

        cards = {card: self._document_there(folder, card) for card, folder in going.items()}
        moved = MovedCards(cards, text_now)
        for document, text in moved.texts(documents_linking(self._root, moved.documents, text_now)).items():
            self._after[was[document]] = text
        drawings = [PurePosixPath(document).with_suffix(Format(format).extension).as_posix() for document in moved.documents for format in DRAWN_FORMATS]
        self._drawings_behind = [f"{drawing} shows a card that moved; draw it again" for drawing in drawings if long_path(self._root / drawing).is_file()]

    def _document_there(self, folder: str, card: CardAt) -> str:
        """The model document that describes folder, a folder of the moved one at its new place: its own, or the nearest
        above it."""
        for each in (PurePosixPath(folder), *PurePosixPath(folder).parents):
            place = each.as_posix()
            stands = f"{self._left}{place[len(self.to):]}" if place == self.to or place.startswith(f"{self.to}/") else place
            if found := model_document_in(self._root / stands):
                return f"{place}/{CONTEXT_FOLDER}/{found.name}"
        raise self._refusal(f"{card.document} describes a class of it, at line {card.line}, and no model document describes {folder}; write one there first")

    def _refusal(self, why: str) -> ModuleNotMovable:
        return ModuleNotMovable(self._left, self.to, why)

    def _refused_by_place(self) -> None:
        if self._folder.holds(self.to):
            raise self._refusal("that is the place it has" if self.to == self._left else "that is inside itself")
        place = self._root / self.to
        if long_path(place).exists():
            raise self._refusal(f"{self.to} is there already")
        if long_path(place.with_name(f"{place.name}.py")).is_file():
            raise self._refusal(f"{self.to}.py is there, and Python would read the folder in its place")
        self._refused_by_name()

    def _refused_by_name(self) -> None:
        unread = next((part for part in PurePosixPath(self.to).parts if part != CONTEXT_FOLDER and skips_folder(part)), None)
        if unread:
            raise self._refusal(f"no read of the project looks in a folder called {unread}, so the graph would lose the module")
        if "/" not in self.to and self.to in sys.stdlib_module_names and any(file.endswith(".py") for file in self._files):
            raise self._refusal(f"Python has a module called {self.to} of its own, which the folder would stand in front of")

    def _refused_by_its_files(self) -> None:
        # An earlier edit of a batch holds its writes until the batch ends, and the graph keeps what they say without
        # reading the files again, as a class rename keeps its new name: written now, a file of the module it wrote reads
        # on disk as the graph holds it, as the move's own writes would write it first.
        self._graph.file_texts.write_held()
        for folder, folders, _ in walk(self._root / self._left):
            kept = next((name for name in folders if name in _NOT_MOVED), None)
            if kept:
                raise self._refusal(f"{self._texts.from_root(folder)} holds {kept}, which belongs where it is; take it away first, and make it again after the move")
        for file in self._files:
            self._refused_by_one_waiting(file)
            path = self._root / file
            try:
                is_as_read = same_text(text_on_disk(path), "".join(self._graph.file_texts.of(path)))
            except UnicodeDecodeError:
                continue
            except FileChangedOutside:
                is_as_read = False
            if not is_as_read:
                raise self._refusal(f"{file} changed since the graph read it; call graph.refresh with it, look at the change, then move the module again")

    def _refused_by_one_waiting(self, file: str) -> None:
        if text_waiting(self._root / file) is not None:
            raise self._refusal(f"an earlier edit of {file} still waits to be written; call graph.synch first")

    @property
    def _files(self) -> list[str]:
        """Each file of the folder, by its path from the project."""
        found = []
        for folder, folders, names in walk(self._root / self._left):
            folders[:] = [each for each in folders if each != _KEPT_BY_PYTHON]
            found += [self._texts.from_root(Path(folder) / name) for name in names]
        return sorted(found)

    @property
    def _folders(self) -> list[str]:
        """The folder with each folder in it, which a read makes nodes of."""
        return [self._texts.from_root(folder) for folder, _, _ in walk(self._root / self._left) if _KEPT_BY_PYTHON not in Path(folder).parts]
