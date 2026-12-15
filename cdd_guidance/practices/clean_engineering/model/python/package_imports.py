"""The imports of a Python file once a package is moved to another folder: each names the package where it is now, so the
code that read it goes on reading it. A folder moved by a node tool, such as an aggregate's by ``aggregate.move_under``,
has the imports of its own files and of every other file that reads it rewritten here."""

from __future__ import annotations

import ast
import re
from pathlib import PurePosixPath


class ImportCannotFollow(ValueError):
    """An import cannot be written to name a package where it is moved to, or the file holding it is not valid Python,
    so its imports cannot be read; it names the file, the line and what to do first."""


class PackageImports:
    """The imports of one Python file as they read once the package a folder holds is moved from old to new, both
    folders by their paths from the project, and the file itself from file to now. An import under another root than the
    project's, such as `src`, is known when both folders stand under that root."""

    def __init__(self, file: str, now: str, old: str, new: str) -> None:
        self._file, self._now = file, now
        shared = [base for base in PurePosixPath(old).parents if base in PurePosixPath(new).parents and (base != PurePosixPath(old).parent or base == PurePosixPath("."))]
        # The package's name before and after the move, under each root it may be imported from.
        self._names = {_dotted(PurePosixPath(old).relative_to(base)): _dotted(PurePosixPath(new).relative_to(base)) for base in shared}

    def rewritten(self, text: str) -> str:
        """text with each import of the package, or of a module in it, naming it where it is now, and each relative
        import of a file that moved still reaching the module it reached; refused when an import names the package by
        its whole dotted name with no `as`, since every line that reads it spells that name."""
        try:
            tree = ast.parse(text)
        except SyntaxError as error:
            raise ImportCannotFollow(f"{self._file} is not valid Python at line {error.lineno}, so its imports cannot follow") from error
        lines = text.splitlines(keepends=True)
        for statement in sorted((each for each in ast.walk(tree) if isinstance(each, (ast.Import, ast.ImportFrom))), key=lambda each: each.lineno, reverse=True):
            if isinstance(statement, ast.Import):
                self._import_rewritten(lines, statement)
            else:
                self._from_rewritten(lines, statement)
        return "".join(lines)

    def _import_rewritten(self, lines: list[str], statement: ast.Import) -> None:
        for alias in statement.names:
            moved = self._moved(alias.name)
            if moved is None:
                continue
            if not alias.asname:
                raise ImportCannotFollow(f"{self._file} line {statement.lineno} imports {alias.name} by its whole name, which its other lines spell out; import the class from it first")
            at = statement.lineno - 1
            lines[at] = re.sub(rf"\b{re.escape(alias.name)}(?=\s+as\b)", moved, lines[at])

    def _from_rewritten(self, lines: list[str], statement: ast.ImportFrom) -> None:
        module, at = self._absolute(statement), statement.lineno - 1
        package = next((alias for alias in statement.names if self._moved(f"{module}.{alias.name}") is not None and self._moved(module) is None), None)
        if package is not None:
            self._package_taken_apart(lines, statement, package, module)
            return
        moved = self._moved(module)
        stays = statement.level and self._file != self._now and moved is not None
        if stays or (moved is None and not (statement.level and self._file != self._now)):
            return
        lines[at] = re.sub(r"(\bfrom\s+)[.\w]+(\s+import\b)", rf"\g<1>{moved or module}\g<2>", lines[at], count=1)

    def _package_taken_apart(self, lines: list[str], statement: ast.ImportFrom, package: ast.alias, module: str) -> None:
        """Write `from ordering import basket, other` as an import of the package where it is now, under the name the
        file reads it by, and one of the other names."""
        indent = lines[statement.lineno - 1][: statement.col_offset]
        ending = "\r\n" if lines[statement.lineno - 1].endswith("\r\n") else "\n"
        holder, _, name = self._moved(f"{module}.{package.name}").rpartition(".")
        bound = package.asname or package.name
        spelled = name if name == bound else f"{name} as {bound}"
        written = [f"{indent}from {holder} import {spelled}{ending}" if holder else f"{indent}import {spelled}{ending}"]
        kept = [f"{alias.name} as {alias.asname}" if alias.asname else alias.name for alias in statement.names if alias is not package]
        if kept:
            written.insert(0, f"{indent}from {module} import {', '.join(kept)}{ending}")
        lines[statement.lineno - 1: statement.end_lineno] = written

    def _moved(self, module: str) -> str | None:
        """What module is imported as after the move; none for one outside the package."""
        for old, new in self._names.items():
            if module == old or module.startswith(f"{old}."):
                return f"{new}{module[len(old):]}"
        return None

    def _absolute(self, statement: ast.ImportFrom) -> str:
        if not statement.level:
            return statement.module or ""
        package = PurePosixPath(self._file).parent.parts
        return ".".join([*package[: len(package) - statement.level + 1], *([statement.module] if statement.module else [])])


def _dotted(path: PurePosixPath) -> str:
    return ".".join(path.parts)
