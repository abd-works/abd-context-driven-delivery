"""The imports of one Python file, read from its syntax tree, and the file's lines with an import put in among them.

A base given to a class through its tools, such as ``ooad-class.set_bases``, needs its import, or the module no longer
loads; *PythonImports* says which names the file already has, and where an import goes: after the file's last import at
its top level, parted by a blank line from a group of another top-level package, else after its doc comment and its
``from __future__`` import, else at the top (card 88e7d1e8f98d)."""

from __future__ import annotations

import ast
import builtins


class PythonImports:
    """The imports of a Python file whose lines are lines, each without its line ending."""

    def __init__(self, lines: list[str]) -> None:
        self._lines = list(lines)
        self._tree = ast.parse("\n".join(lines))

    def has(self, name: str) -> bool:
        """Whether name can be read in the file without an import: a builtin, or a name the file imports, declares or
        assigns at its top level."""
        return hasattr(builtins, name) or name in self._names()

    def with_import(self, module: str, name: str) -> list[str]:
        """The file's lines with `from module import name` put in where its imports end; as they are when the file has
        name already."""
        if self.has(name):
            return list(self._lines)
        line = f"from {module} import {name}"
        last = self._last_import()
        if last is None:
            at = self._after_preamble()
            return [*self._lines[:at], line, "", *self._lines[at:]] if at else [line, "", *self._lines]
        apart = [""] if _top_package(last) != module.split(".")[0] else []
        return [*self._lines[:last.end_lineno], *apart, line, *self._lines[last.end_lineno:]]

    def _names(self) -> set[str]:
        names: set[str] = set()
        for statement in self._tree.body:
            if isinstance(statement, (ast.Import, ast.ImportFrom)):
                names.update((alias.asname or alias.name).split(".")[0] for alias in statement.names)
            elif isinstance(statement, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                names.add(statement.name)
            elif isinstance(statement, ast.Assign):
                names.update(target.id for target in statement.targets if isinstance(target, ast.Name))
            elif isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name):
                names.add(statement.target.id)
        return names

    def _last_import(self) -> ast.Import | ast.ImportFrom | None:
        """The last import of the file's opening imports, those before its first other statement, but for
        `from __future__`, which every other import follows anyway."""
        last = None
        for statement in self._tree.body:
            if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant) and last is None:
                continue
            if not isinstance(statement, (ast.Import, ast.ImportFrom)):
                break
            if not (isinstance(statement, ast.ImportFrom) and statement.module == "__future__"):
                last = statement
        return last

    def _after_preamble(self) -> int:
        """The count of lines the file's doc comment and `from __future__` import take, with the blank line after them."""
        end = 0
        for statement in self._tree.body:
            is_doc = isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant) and isinstance(statement.value.value, str)
            is_future = isinstance(statement, ast.ImportFrom) and statement.module == "__future__"
            if not (is_doc or is_future):
                break
            end = statement.end_lineno or end
        if end and end < len(self._lines) and not self._lines[end].strip():
            end += 1
        return end


def _top_package(statement: ast.Import | ast.ImportFrom) -> str:
    """The top-level package an import reads from; empty for a relative import."""
    if isinstance(statement, ast.Import):
        return statement.names[0].name.split(".")[0]
    return (statement.module or "").split(".")[0] if not statement.level else ""
