"""The names the code of one class uses, asked by an edit that would take away what they name (card 73f62b9364a9)."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from textwrap import dedent
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.code_names import CodeNames
from cdd_guidance.practices.clean_engineering.model.python.python_imports import annotations_of

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model import Operation


class ClassNamesUsed:
    """*ClassNamesUsed* are the names the code of a class uses on lines, those that declare it, each told by the line it
    is on, counted from the first. What a comment or a string says is no use. This one reads a brace language."""

    def __init__(self, lines: list[str]) -> None:
        self._code = CodeNames([f"{line}\n" for line in lines], "", Path()).code

    @classmethod
    def from_file(cls, lines: list[str], file: str) -> ClassNamesUsed:
        """The names used on lines, the class's in file, as the language of file writes them."""
        return PythonNamesUsed(lines) if file.endswith(".py") else cls(lines)

    def naming(self, name: str) -> list[int]:
        """Each line that names the class called name."""
        return self._used(name, 0, len(self._code))

    def reading(self, operation: Operation, parameters: list[str]) -> list[int]:
        """Each line of the body of operation, one of the class's, that reads a local called one of parameters."""
        start = self._start_of(operation.line)
        body, end = self._after_parameters(start), self._start_of((operation.end_line or operation.line) + 1)
        return sorted({line for name in parameters for line in self._used(name, body, end)})

    def _start_of(self, line: int) -> int:
        """How far into the code line begins."""
        return sum(len(each) for each in self._code.splitlines(keepends=True)[:line - 1])

    def _after_parameters(self, start: int) -> int:
        """How far into the code the parameters of the operation declared at start end."""
        depth = 0
        for found in re.finditer(r"[()]", self._code[start:]):
            depth += 1 if found.group(0) == "(" else -1
            if depth == 0:
                return start + found.end()
        return start

    def _used(self, name: str, start: int, end: int) -> list[int]:
        """The lines between start and end that use name, but as the key of an object or the member of another."""
        written = re.compile(rf"(?:(?<![\w$.])|(?<=\.\.\.)){re.escape(name)}(?![\w$])(?!\s*:(?!:))|(?<=[?(:=]\s){re.escape(name)}(?=\s*:)")
        return sorted({self._code.count("\n", 0, found.start()) + 1 for found in written.finditer(self._code, start, end)})


class PythonNamesUsed(ClassNamesUsed):
    """The names a Python class uses, read from its syntax tree, its types written as text among them."""

    def __init__(self, lines: list[str]) -> None:
        self._tree = ast.parse(dedent("\n".join(lines)))

    def naming(self, name: str) -> list[int]:
        types = [each for each in annotations_of(self._tree) if isinstance(each, ast.Constant) and re.search(rf"\b{re.escape(name)}\b", str(each.value))]
        return sorted({each.lineno for each in (*_names_in(self._tree, name), *types)})

    def reading(self, operation: Operation, parameters: list[str]) -> list[int]:
        declared = [each for each in ast.walk(self._tree) if isinstance(each, (ast.FunctionDef, ast.AsyncFunctionDef)) and each.name == operation.name]
        return sorted({used.lineno for each in declared for line in each.body for name in parameters for used in _names_in(line, name)})


def _names_in(node: ast.AST, name: str) -> list[ast.Name]:
    return [each for each in ast.walk(node) if isinstance(each, ast.Name) and each.id == name]
