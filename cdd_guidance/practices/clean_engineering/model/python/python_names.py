"""PythonNames. Where the code of one Python file names a class or a member of an object, read from its syntax tree: an
import, a use, a type annotation written as text, a name `__all__` lists, and the parts of an f-string."""

from __future__ import annotations

import ast
import re
from collections.abc import Iterator
from pathlib import Path

from cdd_guidance.practices.clean_engineering.model.base_class_model import UnreadableSource
from cdd_guidance.practices.clean_engineering.model.code_names import CodeNames, CodePlace, ImportedName
from cdd_guidance.practices.clean_engineering.model.python.python_imports import annotations_of

_FUTURE = "__future__"


class PythonNames(CodeNames):
    """The names a Python file writes; a file that is not valid Python is refused (*UnreadableSource*)."""

    def __init__(self, lines: list[str], file: str, root: Path) -> None:
        super().__init__(lines, file, root)
        try:
            self._nodes = list(ast.walk(ast.parse("".join(lines))))
        except SyntaxError as error:
            raise UnreadableSource(f"{file} is not valid Python at line {error.lineno}, so the names it writes cannot be changed: {error.msg}") from error

    def members_named(self, name: str) -> set[CodePlace]:
        return {self._end_named(node) for node in self._nodes if isinstance(node, ast.Attribute) and node.attr == name}

    def _imported_from(self, files: set[str]) -> list[ImportedName]:
        statements = [each for each in self._from_imports() if self._reads(f"from {_module(each)} import Named", files)]
        return [ImportedName(alias.name, alias.asname or alias.name, self._at(alias.lineno, alias.col_offset)) for each in statements for alias in each.names]

    def _binds(self, name: str) -> bool:
        return any((alias.asname or alias.name) == name for each in self._from_imports() for alias in each.names)

    def _uses(self, name: str) -> set[CodePlace]:
        named = {self._at(node.lineno, node.col_offset) for node in self._nodes if isinstance(node, ast.Name) and node.id == name}
        written = re.compile(rf"(?<![\w.]){re.escape(name)}(?!\w)")
        return named | {place for text in self._names_as_text() for place in self._in_text(text, written)}

    def _through_modules(self, name: str, files: set[str]) -> set[CodePlace]:
        modules = dict(self._modules())
        found = {}
        for node in self._nodes:
            if isinstance(node, ast.Attribute) and node.attr == name and (module := _reached(node.value, modules)):
                found.setdefault(module, set()).add(self._end_named(node))
        return {place for module, places in found.items() if self._reads(f"from {module} import Named", files) for place in places}

    def _from_imports(self) -> list[ast.ImportFrom]:
        return [node for node in self._nodes if isinstance(node, ast.ImportFrom) and node.module != _FUTURE]

    def _modules(self) -> Iterator[tuple[str, str]]:
        """Each name the file gives a module it imports, with the module, in dots."""
        for node in self._nodes:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    named = alias.name if alias.asname else alias.name.split(".")[0]
                    yield alias.asname or named, named
        for node in self._from_imports():
            module = _module(node)
            yield from ((alias.asname or alias.name, f"{module}{'' if module.endswith('.') else '.'}{alias.name}") for alias in node.names)

    def _names_as_text(self) -> Iterator[ast.Constant]:
        """Each string that names classes: in a type annotation, or among the names `__all__` lists."""
        assigned = (node for node in self._nodes if isinstance(node, (ast.Assign, ast.AugAssign)))
        listed = [node.value for node in assigned if any(isinstance(each, ast.Name) and each.id == "__all__" for each in getattr(node, "targets", None) or [node.target])]
        # The syntax tree of the whole file is the first node of the walk.
        for holder in (*annotations_of(self._nodes[0]), *listed):
            yield from (node for node in ast.walk(holder) if isinstance(node, ast.Constant) and isinstance(node.value, str))

    def _in_text(self, text: ast.Constant, written: re.Pattern) -> Iterator[CodePlace]:
        first, last = self._at(text.lineno, text.col_offset), self._at(text.end_lineno, text.end_col_offset)
        for line in range(first.line, last.line + 1):
            start = first.column if line == first.line else 0
            end = last.column if line == last.line else len(self._lines[line - 1])
            yield from (CodePlace(line, found.start()) for found in written.finditer(self._lines[line - 1], start, end))

    def _end_named(self, node: ast.Attribute) -> CodePlace:
        """Where the member node reaches is written, the last name of it."""
        end = self._at(node.end_lineno, node.end_col_offset)
        return CodePlace(end.line, end.column - len(node.attr))

    def _at(self, line: int, offset: int) -> CodePlace:
        """The place at offset, which a syntax tree counts in bytes."""
        return CodePlace(line, len(self._lines[line - 1].encode("utf-8")[:offset].decode("utf-8")))


def _module(statement: ast.ImportFrom) -> str:
    """The module a `from` import names, as it is written, its leading dots and all."""
    return "." * statement.level + (statement.module or "")


def _reached(value: ast.expr, modules: dict[str, str]) -> str:
    """The module value is, in dots, when it is one the file imports or one under it, `shop.ledger`; none otherwise."""
    if isinstance(value, ast.Name):
        return modules.get(value.id, "")
    if isinstance(value, ast.Attribute) and (holder := _reached(value.value, modules)):
        return f"{holder}.{value.attr}"
    return ""
