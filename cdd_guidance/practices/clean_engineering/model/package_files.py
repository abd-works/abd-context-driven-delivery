"""NewPackage and PackageRemoval. A package added and taken away by the one file that opens it (``module.new_package``,
``package.remove``): an `__init__.py` beside Python code, an `index.ts` or `index.js` beside scripts (card 456322f0d755)."""

from __future__ import annotations

import ast
import keyword
import re
import sys
from collections import Counter
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from harness.graph.file_lines import long_path, walk
from harness.graph.files_waiting import text_on_disk
from harness.graph.skipped_folders import CONTEXT_FOLDER, skips_folder
from harness.markdown.format import Format

from cdd_guidance.practices.clean_engineering.model.module_card_files import why_not_there
from cdd_guidance.practices.clean_engineering.model.module_context_files import CARD_NAME
from cdd_guidance.practices.clean_engineering.model.moved_folder import MovedFolder, path_lines
from cdd_guidance.practices.clean_engineering.model.project_texts import ProjectTexts
from cdd_guidance.practices.clean_engineering.model.python.package_imports import ImportCannotFollow

if TYPE_CHECKING:
    from harness.graph.graph import Graph

# The file that opens a package of each language of code, by the language's name as a format.
_OPENED_BY = {"python": "__init__.py", "typescript": "index.ts", "javascript": "index.js"}
# What a script that opens a package holds besides comments: nothing exported, so it is a module all the same.
_NOTHING_EXPORTED = "export {};"
_SCRIPT_COMMENT = re.compile(r"/\*.*?\*/|//[^\n]*", re.DOTALL)


class PackageNotAddable(ValueError):
    """A package was asked for where none can be added; nothing is written. It names the folder and why."""

    def __init__(self, folder: str, why: str) -> None:
        super().__init__(f"no package can be added at {folder}: {why}")


class PackageNotRemovable(ValueError):
    """A package was asked to go while something still needs it; nothing is written. It names the package and what does."""

    def __init__(self, package: str, why: str) -> None:
        super().__init__(f"{package} cannot be removed: {why}")


def code_files_in(folder: Path) -> list[Path]:
    """The code files straight in folder, by name."""
    return sorted(each for each in folder.iterdir() if each.is_file() and language_of(each.name)) if folder.is_dir() else []


class NewPackage:
    """The package called name that goes in the folder of that name under holder, a module's or a package's folder, by its
    path from the project at root, opened by a file that says description."""

    def __init__(self, graph: "Graph", root: Path, holder: str, name: str, description: str) -> None:
        self._graph, self._root, self._name = graph, root, name
        self._holder = holder if holder != "." else ""
        self.folder = f"{self._holder}/{name}".lstrip("/")
        self._description = " ".join(description.split())
        self._language = ""

    def checked(self) -> "NewPackage":
        """This package, once nothing refuses it (*PackageNotAddable*): a name no folder can have or no read of the project
        enters, one Python cannot import, and a folder that has a card or code already, or that no code is near, which
        says no language."""
        place = self._root / self.folder
        why = why_not_there(self._root / self._holder, self._name) or self._why_there_already(place)
        if not why:
            self._language = language_near(self._root, self._holder)
            why = self._why_not_python(place) if self._language == "python" else "" if self._language else "no code is near it, so nothing says in which language; add its first code file by hand"
        if why:
            raise PackageNotAddable(self.folder, why)
        return self

    def made(self) -> None:
        """Write the file that opens the package, and have the graph read the folder."""
        opening = self._root / self.folder / _OPENED_BY[self._language]
        self._graph.file_texts.write_now(opening, self._opening_text)
        self._graph.reads.refresh([str(opening), str(self._root / self.folder)], apart=False, checks=False)

    @property
    def _opening_text(self) -> str:
        if self._language != "python":
            return (f"/** {self._description.replace('*/', '* /')} */\n" if self._description else "") + f"{_NOTHING_EXPORTED}\n"
        if not self._description:
            return ""
        text = self._description.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')
        return f'"""{text[:-1]}\\""""\n' if text.endswith('"') else f'"""{text}"""\n'

    def _why_there_already(self, place: Path) -> str:
        if long_path(place / CONTEXT_FOLDER / CARD_NAME).is_file():
            return "it is a module already"
        code = code_files_in(place)
        return f"it is a package already: it holds {code[0].name}" if code else ""

    def _why_not_python(self, place: Path) -> str:
        if not self._name.isidentifier() or keyword.iskeyword(self._name):
            return f"Python cannot import a package called {self._name}; give a name of letters, digits and _, no word of Python's own"
        if long_path(place.with_name(f"{self._name}.py")).is_file():
            return f"{self._name}.py is there, and Python would read the folder in its place"
        if not self._holder and self._name in sys.stdlib_module_names:
            return f"Python has a module called {self._name} of its own, which the folder would stand in front of"
        return ""


class PackageRemoval:
    """The package in folder, by its path from the project at root, taken away: the file that opens it goes, and every
    other file of the folder stays, named with the answer."""

    def __init__(self, graph: "Graph", root: Path, folder: str) -> None:
        self._graph, self._root, self._folder = graph, root, folder
        self._texts = ProjectTexts(graph, root)
        self._opening: list[Path] = []
        # Each other file of the folder, which stays; and each line that still names the folder.
        self.files_left: list[str] = []
        self.mentions_left: list[str] = []

    def checked(self) -> "PackageRemoval":
        """This removal, once nothing refuses it (*PackageNotRemovable*): code in the folder, and code that imports it."""
        self._files_parted()
        code = [file for file in self.files_left if language_of(file)]
        if code:
            raise PackageNotRemovable(self._folder, f"its folder holds code, {', '.join(code)}; move or delete the code first")
        outside = [(file, text) for file, text in self._texts.naming(self._folder) if not file.startswith(f"{self._folder}/")]
        importing = sorted(self._importing(dict(outside)))
        if importing:
            raise PackageNotRemovable(self._folder, f"{', '.join(importing)} import{'' if len(importing) > 1 else 's'} it; take that out first")
        self.mentions_left = [told for file, text in outside if (told := path_lines(self._folder, file, text))]
        return self

    def _files_parted(self) -> None:
        """Tell the file that opens the package, when it says nothing else, from every other file of its folder."""
        place = self._root / self._folder
        self._opening = [each for each in code_files_in(place) if each.name in _OPENED_BY.values() and _says_nothing(each)]
        opening = {self._texts.from_root(each) for each in self._opening}
        files = (self._texts.from_root(Path(folder) / name) for folder, _, names in walk(place) for name in sorted(names))
        self.files_left = [file for file in files if file not in opening]

    def made(self) -> None:
        """Take the file that opens the package out, with the folder when that leaves it empty, and have the graph read the
        folder again."""
        self._graph.file_texts.write_held()
        for each in self._opening:
            self._graph.file_texts.take_away(each)
        place = long_path(self._root / self._folder)
        if place.is_dir() and not any(place.iterdir()):
            place.rmdir()
        self._graph.reads.refresh([*map(str, self._opening), str(self._root / self._folder)], apart=False, checks=False)

    def _importing(self, texts: dict[str, str]) -> Iterator[str]:
        """Each code file of texts that imports the package: one a move of the folder would change."""
        moved = MovedFolder(self._root, self._folder, f"{self._folder}_gone")
        moved.roots_found(texts)
        for file, text in texts.items():
            if not language_of(file):
                continue
            try:
                if moved.rewritten(file, text) != text:
                    yield file
            except ImportCannotFollow:
                yield file


def language_near(root: Path, holder: str) -> str:
    """The language of the code nearest to what goes in holder, a folder by its path from the project at root: most of the
    files of that folder, else of the first folder above it with any, else of the folders in it; empty when there is
    none."""
    above = [root / each for each in (PurePosixPath(holder), *PurePosixPath(holder).parents)]
    for folder in above:
        if found := _most_written(each.name for each in code_files_in(folder)):
            return found
    return _most_written(name for _, names in _read_in(above[0]) for name in names)


def language_of(file: str) -> str:
    """The language of code file is written in; empty for a file of no code."""
    written = Format.from_extension(PurePosixPath(file).suffix)
    return written.name if written.is_code else ""


def _most_written(files: Iterator[str]) -> str:
    """The language most of files are written in; empty when none is code."""
    counted = Counter(language for file in files if (language := language_of(file)))
    return counted.most_common(1)[0][0] if counted else ""


def _read_in(place: Path) -> Iterator[tuple[str, list[str]]]:
    """Each folder in place a read of the project enters, with the names of its files."""
    for folder, folders, names in walk(place):
        folders[:] = [each for each in folders if not skips_folder(each)]
        yield folder, names


def _says_nothing(opening: Path) -> bool:
    """Whether opening, a file that opens a package, holds no code: only what it says of the package."""
    text = text_on_disk(opening)
    if opening.suffix != ".py":
        return _SCRIPT_COMMENT.sub("", text).strip() in ("", _NOTHING_EXPORTED)
    try:
        return all(isinstance(each, ast.Expr) and isinstance(each.value, ast.Constant) for each in ast.parse(text).body)
    except SyntaxError:
        return False
