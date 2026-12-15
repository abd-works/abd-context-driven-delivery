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
from harness.graph.skipped_folders import CONTEXT_FOLDER, skips_folder

from cdd_guidance.practices.clean_engineering.model.moved_folder import MovedFolder, lines_told
from cdd_guidance.practices.clean_engineering.model.project_texts import ProjectTexts, is_drawing
from cdd_guidance.practices.clean_engineering.model.python.package_imports import ImportCannotFollow

if TYPE_CHECKING:
    from harness.graph.graph import Graph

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
    files it asks for worked out before the first is written."""

    def __init__(self, graph: "Graph", root: Path, left: str, to: str) -> None:
        self._graph, self._root, self._left, self.to = graph, root, left, to
        self._folder = MovedFolder(root, left, to)
        self._texts = ProjectTexts(graph, root)
        # What each text holds now, and what it is to hold, of those that move and those that name the module.
        self._held: dict[str, str] = {}
        self._after: dict[str, str] = {}
        # Each line the move leaves naming the old place, or counting its way out of the folder, by its file.
        self.mentions_left: list[str] = []

    def checked(self) -> "ModuleMove":
        """This move, once nothing refuses it (*ModuleNotMovable*): a place inside the module itself, one that is there
        already or that no read of the project looks in, a file of the module changed since the graph read it or that
        waits to be written, and an import that cannot name the module where it goes."""
        self._refused_by_place()
        self._refused_by_its_files()
        self._held = dict(self._texts.naming(self._left, whole_folder=self._left))
        self._folder.roots_found(self._held)
        try:
            after = {file: self._folder.rewritten(file, text) for file, text in self._held.items()}
        except ImportCannotFollow as refused:
            raise self._refusal(str(refused)) from refused
        for file, text in after.items():
            self._folder.anchors_kept(self._folder.there(file), self._held[file], text)
        self._after = {file: self._folder.anchors_followed(self._folder.there(file), text) for file, text in after.items()}
        for file, text in self._after.items():
            if text != self._held[file]:
                self._refused_by_one_waiting(file)
            unreadable = self._folder.unreadable(self._folder.there(file), self._held[file], text)
            if unreadable:
                raise self._refusal(f"{unreadable}; choose another place, or change that line first")
        self.mentions_left = [lines_told(self._folder.there(file), lines) for file, text in sorted(self._after.items()) if not is_drawing(file) and (lines := self._folder.lines_left(file, text))]
        return self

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
        self._graph.reads.refresh([*(str(self._root / each) for each in dict.fromkeys(read_again)), *map(str, read_with)], apart=False, checks=False)

    def _refusal(self, why: str) -> ModuleNotMovable:
        return ModuleNotMovable(self._left, self.to, why)

    def _refused_by_place(self) -> None:
        if self._folder.holds(self.to):
            raise self._refusal("that is the place it has" if self.to == self._left else "that is inside the module itself")
        place = self._root / self.to
        if long_path(place).exists():
            raise self._refusal(f"{self.to} is there already")
        if long_path(place.with_name(f"{place.name}.py")).is_file():
            raise self._refusal(f"{self.to}.py is there, and Python would read the folder in its place")
        unread = next((part for part in PurePosixPath(self.to).parts if part != CONTEXT_FOLDER and skips_folder(part)), None)
        if unread:
            raise self._refusal(f"no read of the project looks in a folder called {unread}, so the graph would lose the module")
        if "/" not in self.to and self.to in sys.stdlib_module_names and any(file.endswith(".py") for file in self._files):
            raise self._refusal(f"Python has a module called {self.to} of its own, which the folder would stand in front of")

    def _refused_by_its_files(self) -> None:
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
