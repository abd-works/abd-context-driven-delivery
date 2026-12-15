"""PythonLoads. Which files of a project importing one Python file loads, so an import that would close a ring of files,
each needing the next before it has loaded itself, is refused before it is written."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path, PurePosixPath

from cdd_guidance.practices.clean_engineering.model.python.python_imports import PythonImports
from cdd_guidance.practices.source_code import ImportRoots
from harness.graph.file_lines import text_at


class PythonLoads:
    """The files of the project at root a Python file loads when it is imported: those its imports name outside a
    function and outside ``if TYPE_CHECKING:``, and the ``__init__.py`` of each package they are in. A file of written,
    by its path from the project, is read as the lines given for it, as an edit not made yet will leave it."""

    def __init__(self, root: Path, written: dict[str, list[str]] | None = None) -> None:
        self._root = root
        self._written = written or {}
        self._roots = ImportRoots(root)

    def way(self, file: str, to: str) -> list[str]:
        """The files from file to to, each by its path from the project, each loading the next; none when importing
        file does not load to. The packages to is in are loading before it is, so one named only as a package on the
        way to another module leads nowhere."""
        under_way = {f"{package}/__init__.py" for package in PurePosixPath(to).parents}
        came_from: dict[str, str] = {file: ""}
        asked = [file]
        while asked:
            each = asked.pop(0)
            if each == to:
                return self._way_back(came_from, to)
            for loaded in self._loaded_by(each, under_way):
                if loaded not in came_from:
                    came_from[loaded] = each
                    asked.append(loaded)
        return []

    @staticmethod
    def _way_back(came_from: dict[str, str], to: str) -> list[str]:
        files = [to]
        while came_from[files[0]]:
            files.insert(0, came_from[files[0]])
        return files

    def _loaded_by(self, file: str, under_way: set[str]) -> Iterator[str]:
        lines = self._written.get(file)
        if lines is None:
            lines = text_at(self._root / file, encoding="utf-8-sig").splitlines()
        for module in PythonImports(lines, file).modules_loaded():
            folder = self._roots.root_of(module.replace(".", "/"), file)
            path = PurePosixPath(folder, *module.split("."))
            packages = [f"{package}/__init__.py" for package in reversed(path.parents) if package.parts]
            yield from (each for each in packages if each not in under_way and self._is_there(each))
            yield from (each for each in (f"{path}.py", f"{path}/__init__.py") if self._is_there(each))

    def _is_there(self, file: str) -> bool:
        return file in self._written or (self._root / file).is_file()
