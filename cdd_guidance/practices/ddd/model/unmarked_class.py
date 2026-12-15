"""The code that declares the name of a building block or an event, and that nothing marks as it: no decorator, and no name
the naming convention reads. A read joins the block to no such class, so an edit of the block that wrote code would
declare its name a second time. The edit leaves that code as it is and tells the person which class to mark (cards
73f62b9364a9 and 593fe059c14b)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Iterator

from cdd_guidance.practices.clean_engineering.model.class_stereotypes import pascal_case_decorator, snake_case_decorator
from cdd_guidance.practices.clean_engineering.model.parameter_list import CodeText
from cdd_guidance.practices.ddd.model.aggregate_parts import AggregateParts
from cdd_guidance.practices.ddd.model.stereotypes import STEREOTYPES_OF_KIND
from cdd_guidance.practices.source_code import JAVASCRIPT, PYTHON, TYPESCRIPT
from harness.annotations.name import Name

if TYPE_CHECKING:
    from harness.graph.graph import Node

_CODE = (*PYTHON.suffixes, *TYPESCRIPT.suffixes, *JAVASCRIPT.suffixes)
# How a file declares {name}, or takes it from another file, at its top level.
_PYTHON_DECLARES = r"^(?:(?P<word>class|def|async def)\s+{name}\b|{name}\s*(?::[^=\n]+)?=(?!=))"
_SCRIPT_DECLARES = r"^(?:export\s+)?(?:default\s+)?(?:declare\s+)?(?:abstract\s+)?(?P<word>class|interface|type|enum|const|let|var|function)\s+{name}(?![\w$])"
_PYTHON_IMPORTS = r"^from\s+[\w.]+\s+import\s+(?:\([^)]*?|[^(\n]*?)(?<![\w.]){name}\b(?!\s+as\b)"
_SCRIPT_IMPORTS = r"^import\s[^;'\"`]*?(?<![\w$]){name}(?![\w$])(?!\s+as\b)"


class UnmarkedClass:
    """*UnmarkedClass* is where the code of aggregate declares name, the name of a block of kind it holds or is given,
    with nothing to mark it as that block. written is the code file an edit would declare the block in, whose imports
    of the name count too, since a class declared beside one would take its place."""

    def __init__(self, aggregate: Node, name: str, kind: str, written: str = "") -> None:
        self._parts = AggregateParts(aggregate)
        self._aggregate = aggregate
        self._reading = aggregate.practice.reading
        self._root = Path(self._reading.in_graph.source_root)
        self._name = name
        self._kind = kind
        self._written = written

    @classmethod
    def of(cls, block: Node) -> UnmarkedClass | None:
        """The unmarked class of block, one of the graph's; none for a block its class is joined to (``isA``), which is
        marked, and for one no aggregate holds."""
        index = block.practice.reading.in_graph.edge_index
        aggregate = index.direct_parent(block)
        is_marked = any(edge.child.source is not None for edge in index.from_parent("isA", block))
        return None if is_marked or aggregate is None or aggregate.type != "Aggregate" else cls(aggregate, block.name, block.type, AggregateParts(aggregate).code_file)

    @classmethod
    def left_without(cls, aggregate: Node, name: str) -> list[str]:
        """Where the code of aggregate is, for name, a block an edit puts in its document alone since nothing marks a
        class of that code; empty when a class is marked, or the aggregate has no code."""
        parts = AggregateParts(aggregate)
        root = parts.root
        return cls(aggregate, root.name, root.type).told_of(name) if root is not None and not parts.code_file else []

    @property
    def told(self) -> list[str]:
        """Each place that declares the name, by its file and its line, with how to mark it; empty when no code of the
        aggregate does."""
        return [self._said(file, line, word) for file in self._files for line, word in self._declared_in(file)]

    def told_of(self, undeclared: str) -> list[str]:
        """The same, for undeclared, a block an edit puts in the document and in no code, since the code it would stand
        beside declares this one."""
        return [
            f"{file} line {line}: {undeclared} is declared in no code, since nothing marks {self._name} as the {STEREOTYPES_OF_KIND[self._kind][0]}; mark it with {self._marks_in(file)}, and declare {undeclared} beside it"
            for file in self._files for line, _word in self._declared_in(file)
        ]

    def _marks_in(self, file: str) -> str:
        """What marks the block, as the language of file writes it: its decorators, or, for JavaScript, which node runs
        with no decorators, its stereotypes in the comment above the class, as CDD's own JavaScript render writes them."""
        label = STEREOTYPES_OF_KIND[self._kind]
        if file.endswith(JAVASCRIPT.suffixes):
            return f"`{' '.join(f'<<{each}>>' for each in label)}`, first in the comment above it"
        return " and ".join(f"@{snake_case_decorator(each)}" if file.endswith(PYTHON.suffixes) else f"@{pascal_case_decorator(each)}()" for each in label)

    def _said(self, file: str, line: int, word: str) -> str:
        label, marks = STEREOTYPES_OF_KIND[self._kind], self._marks_in(file)
        how = f"mark it with {marks}" if word == "class" else f"declare it as a class marked with {marks}"
        return f"{file} line {line}: {self._name} stays as it was, since nothing marks this {word} as the {label[0]}; {how}, and change it there"

    def _declared_in(self, file: str) -> Iterator[tuple[int, str]]:
        """Each line of file that declares the name, with the word it declares it by."""
        is_python = file.endswith(PYTHON.suffixes)
        code = CodeText("\n".join(line.rstrip("\r\n") for line in self._reading.graph.file_texts.of(self._root / file)), is_python)
        declares, imports = (_PYTHON_DECLARES, _PYTHON_IMPORTS) if is_python else (_SCRIPT_DECLARES, _SCRIPT_IMPORTS)
        found = list(self._matches(declares, code.code))
        yield from ((code.line_at(each.start()) + 1, each["word"] or "name") for each in found)
        if not found and file == self._written:
            yield from ((code.line_at(each.end() - 1) + 1, "import") for each in self._matches(imports, code.code))

    def _matches(self, pattern: str, code: str) -> Iterator[re.Match[str]]:
        return re.finditer(pattern.format(name=re.escape(self._name)), code, re.MULTILINE)

    @property
    def _files(self) -> list[str]:
        """Each file of the aggregate's production code, by its path from the project."""
        practices = self._reading.graph.practices.opened
        test_code = practices["clean_engineering"].reading.test_code if "clean_engineering" in practices else None
        files = {file.relative_to(self._root).as_posix() for folder in self._folders for file in folder.rglob("*") if file.suffix in _CODE and file.is_file()}
        return sorted(file for file in {*files, *([self._written] if self._written else [])} if test_code is None or not test_code.is_test_code(file))

    @property
    def _folders(self) -> set[Path]:
        """The folders that hold the aggregate's code: those of the classes its parts are, the one the aggregate is
        read from, and the one called as it is in the folder of its bounded context."""
        held = {(self._root / each.source.file).parent for each in self._parts.classes}
        own = self._root / self._aggregate.source.file if self._aggregate.source is not None else None
        context = self._reading.in_graph.edge_index.direct_parent(self._aggregate)
        marked = [(self._root / place.file).parent.parent for place in (context.places.values() if context is not None else ()) if place.file.endswith(".context/bounded-context.md")]
        named = {each for folder in marked if folder.is_dir() for each in folder.iterdir() if each.is_dir() and Name(each.name).kebab == self._aggregate.local_name}
        return {*held, *named, *([own] if own is not None and own.is_dir() else [])} - {self._root}
