"""The import of a decorator a new class of an aggregate's code is marked with, from where that code imports the
decorators of its other classes: a class added under a decorator its file never imported left a file that does not load
(card 593fe059c14b)."""

from __future__ import annotations

import ast
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

from cdd_guidance.practices.clean_engineering.model.python.python_imports import PythonImports
from cdd_guidance.practices.ddd.model.aggregate_parts import AggregateRuleBroken
from harness.graph.file_lines import text_at


class DecoratorImports:
    """*DecoratorImports* are the imports code, a Python file of the project at root by its path from it, whose lines are
    held, has of the decorators of its classes."""

    def __init__(self, root: Path, code: str, held: list[str]) -> None:
        self._root = root
        self._code = code
        self._tree = ast.parse("\n".join(held))
        self._imports = PythonImports(held, code)

    def needed_by(self, name: str, lines: list[str]) -> list[str]:
        """The import of each decorator of lines, those of a new class called name, the code does not have; none when it
        imports none of its other classes' decorators, as code whose decorators are still to be given. Refused when the
        module they come from, a file of the project, has no such decorator (*AggregateRuleBroken*)."""
        missing = [line[1:] for line in lines if line.startswith("@") and not self._imports.has(line[1:])]
        module = self._module if missing else ""
        if not module:
            return []
        file = self._file_of(module)
        for mark in missing:
            if file is not None and not PythonImports(text_at(file).splitlines(), str(file)).has(mark):
                raise AggregateRuleBroken(f"declaring {name} in {self._code}", f"its class is marked @{mark}, and {file.relative_to(self._root).as_posix()}, which gives {self._code} the decorators of its other classes, has none of that name; write it there first")
        return [f"from {module} import {mark}" for mark in missing]

    @property
    def _module(self) -> str:
        """The module the code imports most of its classes' decorators from, as it writes it; empty when it imports
        none."""
        marks = set(self._marks)
        modules = Counter(module for module, name in self._imported if name in marks)
        return modules.most_common(1)[0][0] if modules else ""

    @property
    def _marks(self) -> Iterator[str]:
        """The name of each decorator of the code's classes."""
        for declared in ast.walk(self._tree):
            if isinstance(declared, ast.ClassDef):
                yield from (mark.id for mark in declared.decorator_list if isinstance(mark, ast.Name))

    @property
    def _imported(self) -> Iterator[tuple[str, str]]:
        """Each name the code imports from a module, with that module as the code writes it."""
        for statement in self._tree.body:
            if isinstance(statement, ast.ImportFrom):
                yield from (("." * statement.level + (statement.module or ""), alias.asname or alias.name) for alias in statement.names)

    def _file_of(self, module: str) -> Path | None:
        """The file of the project the code imports as module; none for a library's."""
        level = len(module) - len(module.lstrip("."))
        folder = (self._root / self._code).parents[level - 1] if level else self._root
        path = folder.joinpath(*filter(None, module.split(".")))
        return next((file for file in (path.with_name(f"{path.name}.py"), path / "__init__.py") if file.is_file()), None)
