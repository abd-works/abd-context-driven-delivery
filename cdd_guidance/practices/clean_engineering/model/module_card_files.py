"""NewModule and ModuleRemoval. A module added and taken away by its card alone (``module.new_module``,
``module.remove``): the card is written in the module's folder, or taken out of it, and no other file of the folder is
touched (card 92a30153e17a)."""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from harness.graph.file_lines import long_path, walk
from harness.graph.skipped_folders import CONTEXT_FOLDER, skips_folder
from harness.markdown.format import Format

from cdd_guidance.practices.clean_engineering.model.markdown.module_card_lines import ModuleCardLines
from cdd_guidance.practices.clean_engineering.model.module_context_files import CARD_NAME, ModuleContext
from cdd_guidance.practices.clean_engineering.model.moved_folder import path_lines
from cdd_guidance.practices.clean_engineering.model.project_texts import ProjectTexts

if TYPE_CHECKING:
    from harness.graph.graph import Graph

# The name of one folder, as code's languages and every system take it.
_FOLDER_NAME = re.compile(r"[A-Za-z0-9_][\w-]*")
# The names Windows keeps for its devices, which no folder there can have.
_DEVICE_NAME = re.compile(r"(?:con|prn|aux|nul|com\d|lpt\d)", re.IGNORECASE)
# What a dependency a card writes names, before a note on it: `harness/graph` of `harness/graph (the nodes)`.
_NAMED_FIRST = re.compile(r"[`*\s]*([\w./-]+)")


class ModuleNotAddable(ValueError):
    """A module was asked for where none can be added; nothing is written. It names the folder and why."""

    def __init__(self, folder: str, why: str) -> None:
        super().__init__(f"no module can be added at {folder}: {why}")


class ModuleNotRemovable(ValueError):
    """A module was asked to go while something still needs it; nothing is written. It names the module and what does."""

    def __init__(self, module: str, why: str) -> None:
        super().__init__(f"{module} cannot be removed: {why}")


def why_no_folder(name: str) -> str:
    """Why no module's folder can be called name: it is no folder's name, or no read of the project enters one called so;
    empty when one can."""
    if not _FOLDER_NAME.fullmatch(name) or _DEVICE_NAME.fullmatch(name):
        return f"{name!r} is not the name of one folder; give a name of letters, digits, _ and -"
    return f"no read of the project looks in a folder called {name}" if skips_folder(name) else ""


def why_not_there(holder: Path, name: str) -> str:
    """Why nothing can be added in the folder called name in holder, one that may be there already: it is no folder's name
    (``why_no_folder``), a folder there has that name in another casing, or a file has it; empty when it can."""
    if why := why_no_folder(name):
        return why
    beside = next((each.name for each in long_path(holder).iterdir() if each.name.casefold() == name.casefold()), name)
    if beside != name:
        return f"{beside} is there already, which some systems take for the same folder"
    return "a file of that name is there" if long_path(holder / name).is_file() else ""


class NewModule:
    """The module called name that goes in the folder of that name under holder, a module's folder, by its path from the
    project at root, described by description."""

    def __init__(self, graph: "Graph", root: Path, holder: str, name: str, description: str) -> None:
        self._graph, self._root, self._name = graph, root, name
        self._holder, self.folder = holder, f"{holder}/{name}"
        self._description = " ".join(description.split())
        self._card = root / self.folder / CONTEXT_FOLDER / CARD_NAME

    def checked(self) -> "NewModule":
        """This module, once nothing refuses it (*ModuleNotAddable*): a name that is no folder's, one whose folder no
        read of the project enters, a folder of that name in another casing, and a folder that has a card already."""
        if why := why_not_there(self._root / self._holder, self._name):
            raise ModuleNotAddable(self.folder, why)
        if long_path(self._card).is_file():
            raise ModuleNotAddable(self.folder, "it is a module already; change its card with module.edit_description or module.edit_field")
        return self

    def made(self) -> None:
        """Write the module's card, its heading and its purpose, and have the graph read the folder."""
        lines = ModuleCardLines([f"# {self.folder}"])
        lines.write_purpose(self._description)
        self._graph.file_texts.write_now(self._card, "\n".join(lines.lines).rstrip("\n") + "\n")
        self._graph.reads.refresh([str(self._card), str(self._root / self.folder)], apart=False, checks=False)


class ModuleRemoval:
    """The module in folder, by its path from the project at root, taken away: its card goes, and every other file of the
    folder stays, named with the answer."""

    def __init__(self, graph: "Graph", root: Path, folder: str) -> None:
        self._graph, self._root, self._folder = graph, root, folder
        self._card = f"{folder}/{CONTEXT_FOLDER}/{CARD_NAME}"
        self._texts = ProjectTexts(graph, root)
        # Each other file of the folder, which stays; and each line that still names the card, or the folder once it is gone.
        self.files_left: list[str] = []
        self.mentions_left: list[str] = []

    def checked(self) -> "ModuleRemoval":
        """This removal, once nothing refuses it (*ModuleNotRemovable*): code in the folder, a module in it, and a module
        whose card depends on it."""
        self.files_left = [file for file in self._files() if file != self._card]
        nested = [PurePosixPath(file).parent.parent.as_posix() for file in self.files_left if PurePosixPath(file).name == CARD_NAME]
        if nested:
            raise ModuleNotRemovable(self._folder, f"it holds {', '.join(nested)}; remove or move each of those first")
        code = [file for file in self.files_left if Format.from_extension(PurePosixPath(file).suffix).is_code]
        if code:
            raise ModuleNotRemovable(self._folder, f"its folder holds code, {', '.join(code)}; move or delete the code first")
        depending = sorted(self._depending())
        if depending:
            raise ModuleNotRemovable(self._folder, f"{', '.join(depending)} depend{'' if len(depending) > 1 else 's'} on it; take it off with module.set_dependencies first")
        gone = self._card if self.files_left else self._folder
        self.mentions_left = [told for file, text in self._texts.naming(gone) if file != self._card and (told := path_lines(gone, file, text))]
        return self

    def made(self) -> None:
        """Take the card out, with each folder it leaves empty, and have the graph read the folder again."""
        self._graph.file_texts.write_held()
        self._graph.file_texts.take_away(self._root / self._card)
        for folder in (self._root / self._folder / CONTEXT_FOLDER, self._root / self._folder):
            if long_path(folder).is_dir() and not any(long_path(folder).iterdir()):
                long_path(folder).rmdir()
        self._graph.reads.refresh([str(self._root / each) for each in (self._card, f"{self._folder}/{CONTEXT_FOLDER}", self._folder)], apart=False, checks=False)

    def _files(self) -> Iterator[str]:
        for folder, _, names in walk(self._root / self._folder):
            yield from (self._texts.from_root(Path(folder) / name) for name in sorted(names))

    def _depending(self) -> Iterator[str]:
        """The folder of each other module whose card names this one as a dependency, by its path, or by the name its
        own card gives it."""
        own = {self._folder, ModuleContext(self._root / self._folder).name}
        for file, _ in self._texts.naming(PurePosixPath(self._folder).name):
            if PurePosixPath(file).name != CARD_NAME or file == self._card:
                continue
            folder = PurePosixPath(file).parent.parent.as_posix()
            named = (_NAMED_FIRST.match(each) for each in ModuleContext(self._root / folder).bullets().dependencies)
            if any(each and each[1].rstrip("/") in own for each in named):
                yield folder
