"""ImportedModules. The source files of the modules some Python files import, among the project's own packages, followed
through what each of those imports in turn: the code a graph build may run besides the folders it starts from, such as
the shared source readers every practice imports.

An import inside a function counts, since a build may call that function. An import under ``if TYPE_CHECKING:`` does
not, since it never runs. The standard library and installed packages are left out: they are not under the folder the
project's packages are in, and a change to them comes with a new install, which a server restart picks up.
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Iterable
from harness.graph.file_lines import bytes_at
from harness.process.whole_path import whole_path

_TYPE_CHECKING_NAMES = frozenset({"TYPE_CHECKING", "typing.TYPE_CHECKING"})


class ImportedModules:
    """The modules imported from files, each a source file of a package under code_root, the folder Python finds the
    project's packages in."""

    def __init__(self, code_root: Path) -> None:
        self._code_root = whole_path(code_root)
        # The names of the packages and modules at code_root: an import whose first part is none of them is not the
        # project's own, so no file is looked for.
        self._own = {entry.stem if entry.suffix == ".py" else entry.name for entry in self._code_root.iterdir()} if self._code_root.is_dir() else set()
        # The package or module file each dotted name is, looked for once for every file that imports it.
        self._files_by_name: dict[str, list[Path]] = {}

    def of_files(self, files: Iterable[Path]) -> set[Path]:
        """The files, with the source file of every module they import, followed through every module each of those
        imports in turn, and the package of each such module."""
        found: set[Path] = set()
        waiting = [whole_path(path) for path in files]
        while waiting:
            path = waiting.pop()
            if path in found:
                continue
            found.add(path)
            waiting.extend(imported for imported in self._imported_by(path) if imported not in found)
        return found

    def _imported_by(self, path: Path) -> list[Path]:
        """The source files of the modules path imports where its code runs; none for a file that does not parse, which
        the fingerprint still holds itself."""
        try:
            tree = ast.parse(bytes_at(path), filename=str(path))
        except (SyntaxError, ValueError):
            return []
        return [file for name in _RunImports(self._package_of(path)).names(tree) for file in self._files_of(name)]

    def _package_of(self, path: Path) -> list[str]:
        """The dotted parts of the package path belongs to, from code_root; none for a file outside it."""
        try:
            parts = list(path.relative_to(self._code_root).with_suffix("").parts)
        except ValueError:
            return []
        return parts[:-1]

    def _files_of(self, dotted: str) -> list[Path]:
        """The source files importing the module dotted runs: the package of each of its parts, and the module itself;
        none for a module that is not one of the project's own."""
        parts = dotted.split(".")
        if parts[0] not in self._own:
            return []
        return [file for depth in range(1, len(parts) + 1) for file in self._files_at(".".join(parts[:depth]))]

    def _files_at(self, dotted: str) -> list[Path]:
        """The package or module file dotted names itself, looked for once."""
        known = self._files_by_name.get(dotted)
        if known is None:
            folder = self._code_root.joinpath(*dotted.split("."))
            known = self._files_by_name[dotted] = [file for file in (folder / "__init__.py", folder.with_suffix(".py")) if file.is_file()]
        return known


class _RunImports:
    """The dotted names of the modules a parsed file imports where its code runs, its relative imports resolved against
    the package it is in; an import may name a module or a name inside one, so both are listed. Only statements are
    walked, since an import is always one."""

    def __init__(self, package: list[str]) -> None:
        self._package = package
        self._names: list[str] = []

    def names(self, tree: ast.Module) -> list[str]:
        self._walk(tree.body)
        return self._names

    def _walk(self, statements: list[ast.stmt]) -> None:
        for statement in statements:
            if isinstance(statement, ast.Import):
                self._names.extend(alias.name for alias in statement.names)
            elif isinstance(statement, ast.ImportFrom):
                self._take_from(statement)
            elif isinstance(statement, ast.If) and ast.unparse(statement.test) in _TYPE_CHECKING_NAMES:
                self._walk(statement.orelse)
            else:
                self._walk_inside(statement)

    def _walk_inside(self, statement: ast.stmt) -> None:
        """Walk the statements a compound statement holds: a function's or class's body, each branch, each handler."""
        for field in ("body", "orelse", "finalbody"):
            inner = getattr(statement, field, None)
            if isinstance(inner, list):
                self._walk(inner)
        for part in [*getattr(statement, "handlers", []), *getattr(statement, "cases", [])]:
            self._walk(part.body)

    def _take_from(self, node: ast.ImportFrom) -> None:
        base = self._base_of(node)
        if base is None:
            return
        self._names.append(base)
        self._names.extend(f"{base}.{alias.name}" for alias in node.names if alias.name != "*")

    def _base_of(self, node: ast.ImportFrom) -> str | None:
        """The module a from-import imports from, its dots resolved against the package; none when it climbs above it."""
        if node.level == 0:
            return node.module
        if node.level - 1 > len(self._package):
            return None
        parts = self._package[: len(self._package) - (node.level - 1)]
        return ".".join([*parts, *([node.module] if node.module else [])]) or None
