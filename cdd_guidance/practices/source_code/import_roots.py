"""ImportRoots. The folder each import of a project is read from: a project keeps its code in `src/`, whose files say `from
shop.ledger import Ledger` of `src/shop/ledger.py`, or runs the files of a folder such as a fixture's from that folder. The
class links, the renames and the moves all ask it, so a file one of them finds to import a class, each other finds too
(card e8ba6f4fecb3)."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path, PurePosixPath
from typing import Iterable, Iterator, List

from cdd_guidance.practices.source_code.script_imports import ClassReference, imported_files
from harness.graph.file_lines import text_at
from harness.graph.skipped_folders import skips_folder

# The module a Python import statement names from a source root, in dots; a relative import names none.
_MODULE = re.compile(r"^[ \t]*(?:from|import)[ \t]+(?P<module>[A-Za-z_][\w.]*)", re.M)
_PACKAGE = "__init__.py"
_PYTHON = ".py"
# The folder a project keeps its code in by convention, when no import says otherwise.
_SOURCE = "src"


class ImportRoots:
    """The folders the imports of the project at root are read from, as its files stand when it is made: what a folder
    holds is looked at once. Each folder is given by its path from the project with a stroke after it, `src/`, and the
    project's own as an empty text."""

    def __init__(self, root: Path) -> None:
        self._root = Path(root)
        self._held: dict[str, tuple[frozenset[str], frozenset[str]]] = {}
        self._found: dict[tuple[str, str, bool], str | None] = {}
        self._holders: dict[str, dict[str, list[str]]] = {}
        self._read_from: dict[str, bool | None] = {}

    def files_of(self, reference: ClassReference, importer: str) -> List[str]:
        """The files the module reference names its class from may be, by their paths from the project, where importer,
        the file that makes it, imports it."""
        if reference.through_adapter():
            return reference.files()
        folder = self.root_of(reference.source, importer)
        return [f"{folder}{file}" for file in reference.files()]

    def root_of(self, module: str, importer: str) -> str:
        """The folder importer reads module, a path such as `shop/ledger`, from: the project's own when the module is
        there; else the first folder above importer it is in; else, for Python, the one folder beside those above
        importer it is in, as `tests/test_ledger.py` reads `src/shop/ledger.py`. A folder the project's files import
        as a package themselves, `from src.shop.ledger import Ledger`, is none. The project's own when it is in none, or
        in two folders alike."""
        return self._folder_of(module, importer) or ""

    def is_of_project(self, module: str, importer: str) -> bool:
        """Whether module, as importer names it, is one of the project's, though it may be in two folders alike."""
        folder = self._folder_of(module, importer)
        return folder != "" or self._is_file_in("", module, importer.endswith(_PYTHON)) or self._holds("", module, 1)

    def is_in_two(self, module: str, importer: str) -> bool:
        """Whether two folders alike hold module, so nothing says which of them importer reads."""
        return self._folder_of(module, importer) is None

    @property
    def root(self) -> Path:
        return self._root

    def _folder_of(self, module: str, importer: str) -> str | None:
        """``root_of``; none for a module in two folders alike."""
        folder, is_python = PurePosixPath(importer).parent.as_posix(), importer.endswith(_PYTHON)
        asked = (module, folder, is_python)
        if asked not in self._found:
            self._found[asked] = self._root_found(module, folder, is_python)
        return self._found[asked]

    def modules_of(self, file: str, importer: str) -> dict[str, str]:
        """Each module an import in importer reaches file, a Python file, by, as a path with strokes, with the folder
        it is read from: `{"shop/ledger": "src/"}`."""
        found = {}
        for folder in ("", *_folders_above(file)):
            module = _module_path(file[len(folder):])
            if module and self.root_of(module, importer) == folder and (self._root / file).is_file() and self._is_file_in(folder, module, True):
                found[module] = folder
        return found

    def own_root_of(self, file: str, importer: str = "") -> str:
        """The folder the modules of file's own package are read from: the one importer's imports, when given, already
        read a module beside it from, else the one the files around it read theirs from, else `src/`, when the outermost
        package file is in, or file itself, is in a folder of that name which is no package."""
        above = _folders_above(file)
        if importer:
            used = {self.root_of(module, importer): module for module in self._modules_named(importer)}
            if found := next((folder for folder in above if folder in used), None):
                return found
        packages = next((at for at, folder in enumerate(above) if _PACKAGE in self._listed(folder)[0]), len(above))
        for folder in above[:packages]:
            if (is_read_from := self._is_read_from(folder)) is not None:
                return folder if is_read_from else ""
        return next((folder for folder in above[:packages] if PurePosixPath(folder).name == _SOURCE), "")

    ## how a root is found

    def _root_found(self, module: str, folder: str, is_python: bool) -> str | None:
        if self._is_file_in("", module, is_python):
            return ""
        above = _folders_above(f"{folder}/x") if folder != "." else []
        if not is_python:
            # A script names a package by one word, `react`, which no file of the project of that name is.
            return next((each for each in above if self._is_file_in(each, module, False)), "") if "/" in module else ""
        if not module or module.split("/")[0] in sys.stdlib_module_names:
            return ""
        for holds in (self._is_file_in, self._is_folder_in):
            if holds is self._is_folder_in and self._is_folder_in("", module, True):
                return ""
            if found := next((each for each in above if holds(each, module, True) and self._may_be_read_from(each)), None):
                return found
            for each in reversed(["", *above]):
                beside = [one for one in self._holding(each, module.split("/")[0]) if one not in above and holds(one, module, True) and self._may_be_read_from(one)]
                if beside:
                    return beside[0] if len(beside) == 1 else None
        return ""

    def _holding(self, folder: str, name: str) -> list[str]:
        """The folders in folder that are no package and hold a Python file or a folder called name."""
        if folder not in self._holders:
            held: dict[str, list[str]] = {}
            for one in (f"{folder}{each}/" for each in sorted(self._listed(folder)[1]) if not skips_folder(each)):
                files, folders = self._listed(one)
                if _PACKAGE not in files:
                    for each in {*folders, *(file.removesuffix(_PYTHON) for file in files if file.endswith(_PYTHON))}:
                        held.setdefault(each, []).append(one)
            self._holders[folder] = held
        return self._holders[folder].get(name, [])

    def _is_file_in(self, folder: str, module: str, is_python: bool) -> bool:
        names = [f"{module}{_PYTHON}", f"{module}/{_PACKAGE}"] if is_python else imported_files(module)
        return any(self._holds(folder, name, 0) for name in names)

    def _is_folder_in(self, folder: str, module: str, _is_python: bool) -> bool:
        """Whether module is a folder with no `__init__.py` that holds Python code."""
        return self._holds(folder, module, 1) and any(name.endswith(_PYTHON) for name in self._listed(f"{folder}{module}/")[0])

    def _holds(self, folder: str, path: str, kind: int) -> bool:
        """Whether path, from folder, is there: a file for the kind 0, a folder for 1; each folder on the way is looked
        at from the top, so a package from outside the project is found missing at the first."""
        *parents, name = path.split("/")
        for parent in parents:
            if parent not in self._listed(folder)[1]:
                return False
            folder = f"{folder}{parent}/"
        return name in self._listed(folder)[kind]

    def _listed(self, folder: str) -> tuple[frozenset[str], frozenset[str]]:
        """The names of the files and of the folders in folder."""
        if folder not in self._held:
            files, folders = [], []
            try:
                with os.scandir(self._root / folder) as entries:
                    for entry in entries:
                        (folders if entry.is_dir() else files).append(entry.name)
            except OSError:
                pass
            self._held[folder] = (frozenset(files), frozenset(folders))
        return self._held[folder]

    ## what the files under a folder say it is

    def _may_be_read_from(self, folder: str) -> bool:
        return self._is_read_from(folder) is not False

    def _is_read_from(self, folder: str) -> bool | None:
        """Whether the Python files under folder read each other's modules from it, as the first import among them that
        names one of the project's modules says; not when it names one by its path through folder; none when none does."""
        if folder not in self._read_from:
            self._read_from[folder] = next(self._said_by_files_of(folder), None)
        return self._read_from[folder]

    def _said_by_files_of(self, folder: str) -> Iterator[bool]:
        top = folder.split("/")[0]
        for file in self._python_files_under(folder):
            for module in self._modules_named(file):
                if module.split("/")[0] == top and (self._is_file_in("", module, True) or self._holds("", module, 1)):
                    yield False
                elif module.split("/")[0] not in sys.stdlib_module_names and self._is_file_in(folder, module, True):
                    yield True

    def _python_files_under(self, folder: str) -> Iterator[str]:
        waiting = [folder]
        for each in waiting:
            files, folders = self._listed(each)
            yield from (f"{each}{name}" for name in sorted(files) if name.endswith(_PYTHON))
            waiting.extend(f"{each}{name}/" for name in sorted(folders) if not skips_folder(name))

    def _modules_named(self, file: str) -> Iterable[str]:
        """Each module a Python file imports by no relative path, as a path with strokes."""
        try:
            text = text_at(self._root / file, errors="replace")
        except OSError:
            return []
        return list(dict.fromkeys(found["module"].replace(".", "/") for found in _MODULE.finditer(text)))


def module_name(file: str) -> str:
    """The word a file's module is called by in an import: `ledger` for `shop/ledger.py`, `shop` for a package's own
    file, `shop/__init__.py` or `shop/index.ts`."""
    path = PurePosixPath(file)
    return path.parent.name if path.stem in ("__init__", "index") else path.stem


def _folders_above(file: str) -> list[str]:
    """The folders file is in below the project's, from the top down: `["src/", "src/shop/"]` for `src/shop/ledger.py`."""
    parts = file.split("/")[:-1]
    return [f"{'/'.join(parts[: depth + 1])}/" for depth in range(len(parts))]


def _module_path(file: str) -> str:
    """The module a Python file is, by its path from the folder it is read from."""
    path = PurePosixPath(file)
    return (path.parent if path.name == _PACKAGE else path.with_suffix("")).as_posix().removeprefix(".")
