"""JoinChecked. Whether a file's text joined with a tool's still works, before it is written."""

from __future__ import annotations

import ast
import json
import re
import warnings
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

from harness.graph.text_join import AddedTwice, JoinedText

_HEADING = re.compile(r"(#{1,6})\s+(.*)")
_FENCE = re.compile(r"\s*(```|~~~)")
# A member as a class card writes it: `+ record(what: str): None` or `- held: int`.
_CARD_MEMBER = re.compile(r"[+-] (?:<<[^>]*>> )?([A-Za-z_]\w*)\s*[(:]")
# What a heading writes around a node's name: who does a story and its mark, and a class's base, stereotype or file.
_BEFORE_NAME = re.compile(r"^(?:\([A-Z]+\)\s*)?(?:.*-->\s*)?")
_AFTER_NAME = re.compile(r"\s+(?::|<<|\[|\().*$")
# What a line declares in a language of braces: a class, a type or a function by its word, or a method by its body.
_BRACE_DECLARED = re.compile(r"\s*(?:export\s+)?(?:default\s+)?(?:declare\s+)?(?:abstract\s+)?(?:async\s+)?(?:class|interface|enum|type|function|const|let)\s+([A-Za-z_$][\w$]*)"
                             r"|\s+(?:(?:public|private|protected|static|async|readonly|override)\s+)*([A-Za-z_$][\w$]*)\s*\([^;]*\{\s*$")
# How the lines of a class or an operation start in Python, and the line that closes its parameters.
_DECLARED = re.compile(r"(?:async def|def|class)\s|@|\)")
_PYTHON, _BRACES, _MARKDOWN, _JSON = (".py",), (".ts", ".tsx", ".js", ".jsx", ".mjs"), (".md",), (".json",)
# Words of a brace language that stand where a method's name does.
_NO_METHOD = ("if", "for", "while", "switch", "catch", "with", "return")
# An operation written more than once on purpose: a property's setter, and one signature of several.
_MANY = ("setter", "getter", "deleter", "overload", "register")


class _Named(NamedTuple):
    """A part of a text others are told from by its name: the line it starts at, counted from 1, its name, and what
    holds it."""

    line: int
    name: str
    parent: object


class JoinChecked:
    """A joined text of the file at path, checked as far as its own format tells without the graph, which makes one node
    of two that one parent holds by one name and so would not show them. ``why_not`` says why the text is not to be
    written; empty for one that is. Only what the join brought together is looked at: what was wrong in the file before
    is no reason to keep a tool's edit from it."""

    def __init__(self, path: Path, joined: JoinedText) -> None:
        self._suffix = path.suffix
        self._joined = joined
        self._lines = joined.text.split("\n")

    @property
    def why_not(self) -> str:
        """Why the text does not work: Python does not load it or no program reads it as JSON, both sides gave one
        parent a part of one name, or both added at one place lines that are no whole parts; empty when it works."""
        try:
            names = list(self._names())
        except (SyntaxError, ValueError) as unreadable:
            return f"joined, it could not be read: {unreadable}"
        twice = self._named_by_both(names)
        if twice:
            return f"both added {twice}"
        if not all(self._whole_parts(added) for added in self._joined.added_twice):
            return "both added lines at one place"
        return ""

    def _named_by_both(self, names: list[_Named]) -> str:
        """The name one parent has from the tool and from the file, in lines only each of them has; empty for none."""
        tools = {(each.parent, each.name) for each in names if each.line in self._joined.tools_lines}
        return next((each.name for each in names if each.line in self._joined.files_lines and (each.parent, each.name) in tools), "")

    ## the parts a text is made of, by its format

    def _names(self) -> Iterator[_Named]:
        if self._suffix in _PYTHON:
            with warnings.catch_warnings(action="ignore"):
                # Compiled, not only parsed: a parse takes two parameters of one name, which no module loads with.
                compile(self._joined.text, "joined", "exec", dont_inherit=True)
                yield from _declared_in(ast.parse(self._joined.text))
        elif self._suffix in _MARKDOWN:
            yield from self._headings_and_members()
        elif self._suffix in _BRACES:
            yield from self._declared_with_braces()
        elif self._suffix in _JSON:
            json.loads(self._joined.text)

    def _declared_with_braces(self) -> Iterator[_Named]:
        """What each line declares, held by the last line above it that is indented less and declares something."""
        above: list[tuple[int, int]] = []
        for line, text in enumerate(self._lines, start=1):
            declared = _BRACE_DECLARED.match(text)
            name = (declared[1] or declared[2]) if declared is not None else ""
            if not name or name in _NO_METHOD:
                continue
            while above and above[-1][0] >= _indent(text):
                above.pop()
            yield _Named(line, name, above[-1][1] if above else 0)
            above.append((_indent(text), line))

    def _headings_and_members(self) -> Iterator[_Named]:
        above: list[tuple[int, int]] = []
        for line, depth, text in self._markdown_outline():
            while above and depth and above[-1][0] >= depth:
                above.pop()
            yield _Named(line, text, above[-1][1] if above else 0)
            if depth:
                above.append((depth, line))

    def _markdown_outline(self) -> Iterator[tuple[int, int, str]]:
        """Each heading's line, depth and name, and each card member's with depth 0, outside blocks of code."""
        is_code = False
        for line, text in enumerate(self._lines, start=1):
            if _FENCE.match(text):
                is_code = not is_code
            elif not is_code and (heading := _HEADING.match(text)):
                yield line, len(heading[1]), _AFTER_NAME.sub("", _BEFORE_NAME.sub("", heading[2])).strip()
            elif not is_code and (member := _CARD_MEMBER.match(text)):
                yield line, 0, member[1]

    ## two additions at one place

    def _whole_parts(self, added: AddedTwice) -> bool:
        """Whether each side added whole parts of one depth, such as stories of one epic or operations of one class, so
        both stay one after the other; never for a format whose parts are not told here."""
        sides = [[text for text in self._lines[start - 1:end - 1] if text.strip()] for start, end in ((added.starts, added.tools_start), (added.tools_start, added.ends))]
        if not all(sides):
            return False
        if self._suffix in _MARKDOWN:
            depths = [[len(heading[1]) if heading is not None else 0 for heading in map(_HEADING.match, side)] for side in sides]
            first = depths[0][0]
            return first > 0 and all(side[0] == first and all(not depth or depth >= first for depth in side) for side in depths)
        if self._suffix in _PYTHON:
            first = _indent(sides[0][0])
            # A side's first line declares something, and each line no deeper than it declares the next or closes its parameters.
            return all(_indent(side[0]) == first and not side[0].strip().startswith(")") and all(_indent(text) > first or (_indent(text) == first and _DECLARED.match(text.strip())) for text in side) for side in sides)
        return False


def _indent(text: str) -> int:
    return len(text) - len(text.lstrip())


def _declared_in(holder: ast.AST) -> Iterator[_Named]:
    """Each class and operation declared in holder, and each ``with`` block named by its words, as a story test's
    scenario is, with those in each of them."""
    for part in getattr(holder, "body", ()):
        if isinstance(part, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if not any(ast.unparse(decorator).rpartition(".")[2] in _MANY for decorator in part.decorator_list):
                yield _Named(part.lineno, part.name, holder)
            if isinstance(part, ast.ClassDef):
                yield from _declared_in(part)
        elif isinstance(part, ast.With):
            for item in part.items:
                if isinstance(item.context_expr, ast.Call) and item.context_expr.args:
                    yield _Named(part.lineno, ast.unparse(item.context_expr), holder)
            yield from _declared_in(part)
