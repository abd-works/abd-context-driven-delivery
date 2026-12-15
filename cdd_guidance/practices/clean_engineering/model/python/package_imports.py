"""The imports of a Python file once a package is moved to another folder: each names the package where it is now, so the
code that read it goes on reading it. A folder moved by a node tool, such as an aggregate's by ``aggregate.move_under``,
has the imports of its own files and of every other file that reads it rewritten here."""

from __future__ import annotations

import ast
import io
import re
import tokenize
from pathlib import PurePosixPath


class ImportCannotFollow(ValueError):
    """An import cannot be written to name a package where it is moved to, or the file holding it is not valid Python,
    so its imports cannot be read; it names the file, the line and what to do first."""


class PackageImports:
    """The imports of one Python file as they read once the package a folder holds is moved from old to new, both
    folders by their paths from the project, and the file itself from file to now. An import under another root than the
    project's, such as `src`, is known when both folders stand under that root. roots are the folders whose names the
    code is known to leave out of its imports, such as `src` in `from shop.ledger import book`: a relative import that a
    move has to name whole leaves it out too, and an import of the package under a root it leaves cannot follow. One
    inside the package, such as its own `src`, goes along with it and changes no import."""

    def __init__(self, file: str, now: str, old: str, new: str, roots: tuple[str, ...] = ()) -> None:
        self._file, self._now = file, now
        self._old, self._new, self._roots = old, new, sorted((each for each in roots if PurePosixPath(each) in PurePosixPath(old).parents), key=len, reverse=True)
        shared = [base for base in PurePosixPath(old).parents if base in PurePosixPath(new).parents and (base != PurePosixPath(old).parent or base == PurePosixPath("."))]
        # The package's name before and after the move, under each root it may be imported from.
        self._names = {_dotted(PurePosixPath(old).relative_to(base)): _dotted(PurePosixPath(new).relative_to(base)) for base in shared}
        for root in self._roots:
            if PurePosixPath(root) in PurePosixPath(new).parents:
                self._names[_dotted(PurePosixPath(old).relative_to(root))] = _dotted(PurePosixPath(new).relative_to(root))
        # The package's name under each root the move takes it out of, which names nothing after it.
        self._left = {_dotted(PurePosixPath(old).relative_to(root)): root for root in self._roots if PurePosixPath(root) not in PurePosixPath(new).parents}

    def rewritten(self, text: str) -> str:
        """text with each import of the package, or of a module in it, naming it where it is now, and each relative
        import of a file that moved still reaching the module it reached; refused when an import names the package by
        its whole dotted name with no `as`, or a line reads it through a package above it, as `shop.ledger.page` after
        `import shop`, since every line that reads it spells that name."""
        try:
            tree = ast.parse(text)
        except SyntaxError as error:
            raise ImportCannotFollow(f"{self._file} is not valid Python at line {error.lineno}, so its imports cannot follow") from error
        self._refused_if_spelled_out(tree)
        lines = text.splitlines(keepends=True)
        for statement in sorted((each for each in ast.walk(tree) if isinstance(each, (ast.Import, ast.ImportFrom))), key=lambda each: each.lineno, reverse=True):
            if isinstance(statement, ast.Import):
                self._import_rewritten(lines, statement)
            else:
                self._from_rewritten(lines, statement)
        return "".join(lines)

    def _refused_if_spelled_out(self, tree: ast.Module) -> None:
        """Refuse a line that reads the package through the name an import of a package above it gives the file."""
        bound = {alias.asname or alias.name.split(".")[0]: alias.name if alias.asname else alias.name.split(".")[0] for each in ast.walk(tree) if isinstance(each, ast.Import) for alias in each.names}
        above = {name: module for name, module in bound.items() if any(old.startswith(f"{module}.") for old in self._names)}
        if not above:
            return
        for each in ast.walk(tree):
            spelled = _spelled(each) if isinstance(each, ast.Attribute) else ""
            name, _, rest = spelled.partition(".")
            if name in above and f"{above[name]}.{rest}" in self._names:
                raise ImportCannotFollow(f"{self._file} line {each.lineno} reads {spelled} through its import of {above[name]}; import what it reads from the module it is in first")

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
        moved = self._moved(module)
        taken = [alias for alias in statement.names if moved is None and self._moved(f"{module}.{alias.name}") is not None]
        if taken:
            self._package_taken_apart(lines, statement, taken, module)
            return
        if statement.level and self._file != self._now:
            holder, holder_now = self._reached(statement, self._file), self._reached(statement, self._now)
            # From inside the package it still reaches what it did, and from a folder that holds the package at both
            # places all but the package, when the move gave it another name.
            if holder.is_relative_to(self._old) if moved is not None else holder == holder_now:
                return
            if moved is not None and PurePosixPath(self._old).name == PurePosixPath(self._new).name and holder == PurePosixPath(self._old).parent:
                return
        elif moved is None:
            return
        lines[at] = re.sub(r"(\bfrom\s+)[.\w]+(\s+import\b)", rf"\g<1>{moved or module}\g<2>", lines[at], count=1)

    def _package_taken_apart(self, lines: list[str], statement: ast.ImportFrom, taken: list[ast.alias], module: str) -> None:
        """Write `from ordering import basket, other` as an import of the package where it is now, under each name the
        file reads it by (taken), as `basket, basket as chosen` gives it two, and one of the other names, with what
        stood beside it."""
        indent = lines[statement.lineno - 1][: statement.col_offset]
        ending = "\r\n" if lines[statement.lineno - 1].endswith("\r\n") else "\n"
        holder, _, name = self._moved(f"{module}.{taken[0].name}").rpartition(".")
        bound = [alias.asname or alias.name for alias in taken]
        spelled = ", ".join(name if name == each else f"{name} as {each}" for each in bound)
        written = [f"{indent}from {holder} import {spelled}" if holder else f"{indent}import {spelled}"]
        kept = [f"{alias.name} as {alias.asname}" if alias.asname else alias.name for alias in statement.names if alias not in taken]
        if kept:
            written.insert(0, f"{indent}from {module} import {', '.join(kept)}")
        lines[statement.lineno - 1: statement.end_lineno] = [f"{line}{ending}" for line in with_what_stood_beside(written, lines, statement, indent)]

    def _reached(self, statement: ast.ImportFrom, file: str) -> PurePosixPath:
        """The folder the dots of statement, a relative import, reach from file."""
        folder = PurePosixPath(file).parent
        return PurePosixPath(*folder.parts[: max(0, len(folder.parts) - statement.level + 1)])

    def _moved(self, module: str) -> str | None:
        """What module is imported as after the move; none for one outside the package."""
        for old, new in self._names.items():
            if module == old or module.startswith(f"{old}."):
                return f"{new}{module[len(old):]}"
        for old, root in self._left.items():
            if module == old or module.startswith(f"{old}."):
                raise ImportCannotFollow(f"{self._file} imports {module} by its name under {root}, which it would leave, so the import would name nothing")
        return None

    def _absolute(self, statement: ast.ImportFrom) -> str:
        if not statement.level:
            return statement.module or ""
        folder = PurePosixPath(self._file).parent
        package = next((folder.relative_to(root) for root in self._roots if folder.is_relative_to(root)), folder).parts
        return ".".join([*package[: len(package) - statement.level + 1], *([statement.module] if statement.module else [])])


def _spelled(node: ast.expr) -> str:
    """What an expression of names and the attributes read of them spells, `shop.ledger`; empty for any other."""
    if isinstance(node, ast.Name):
        return node.id
    above = _spelled(node.value) if isinstance(node, ast.Attribute) else ""
    return f"{above}.{node.attr}" if above else ""


def _dotted(path: PurePosixPath) -> str:
    return ".".join(path.parts)


def with_what_stood_beside(written: list[str], lines: list[str], statement: ast.ImportFrom, indent: str) -> list[str]:
    """written, the lines an import statement of lines is written anew as, with each comment that stood inside it or
    after it, and any statement after it on its line: a person wrote them, and the names alone do not hold them. On a
    line of their own, at indent, when the import goes and nothing is written."""
    last = lines[statement.end_lineno - 1].rstrip("\r\n").encode("utf-8")
    after = last[statement.end_col_offset:].decode("utf-8").rstrip()
    inside = [*(line.rstrip("\r\n") for line in lines[statement.lineno - 1: statement.end_lineno - 1]), last[: statement.end_col_offset].decode("utf-8")]
    beside = after + "".join(f"  {comment}" for comment in _comments_in("\n".join(inside).strip()))
    if not beside:
        return written
    return [*written[:-1], f"{written[-1]}{beside}"] if written else [f"{indent}{beside.lstrip('; ')}"]


def _comments_in(statement: str) -> list[str]:
    return [token.string for token in tokenize.generate_tokens(io.StringIO(statement).readline) if token.type == tokenize.COMMENT]
