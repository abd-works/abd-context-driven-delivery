"""StoryCalls. The calls a story test writes its stories with, such as ``with given("a Clerk"):`` or
``given("a Clerk", () => {``, each read with what it holds from the structure of the code: Python from its syntax tree,
TypeScript and JavaScript from their brackets, a mark in a comment or a text being none."""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Dict, Iterator, List, Optional, Tuple

_PYTHON_VERBS = {"story": "story", "scenario": "scenario", "given": "given", "when": "when", "then": "then", "and_": "and", "but_": "but"}
# A text in its quotes, written in one piece.
QUOTED = re.compile(r"(?P<quote>['\"`])(?:\\.|(?!(?P=quote)).)*(?P=quote)", re.DOTALL)
_BRACE_CALL = re.compile(r"(?:(?<![\w$.])(?P<verb>story|shareStory|background|scenario|given|when|then|but)(?:\.(?:only|skip))?|\.(?P<chained>and|but))\s*\(", re.IGNORECASE)
# What in a brace language is no code: a comment, a text, or a pattern between slashes where a value may stand.
_NO_CODE = re.compile(
    r"//[^\n]*|/\*.*?\*/|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|(?P<template>`)|(?<=[(,=:\[!&|?{};])(?P<before>\s*)(?P<pattern>/(?![/*])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/)",
    re.DOTALL,
)
_BESIDE_WORDS = re.compile(r"(?:\s|//[^\n]*\n|/\*.*?\*/)*", re.DOTALL)
# A line of a step that holds no code of its own: its call, its function's opening or its comment, what closes it, or what
# keeps it valid code; or a comment a scenario carries its examples on.
_SAYS_NO_CODE = re.compile(r"^\s*(?:(?:with\s+)?(?:await\s+)?(?:given|when|then|and_|but_|background)[(.].*|@\w+\.(?:given|when|then|and_|but_)\(.*|(?:async )?def _\(.*\):|(?:\}?\)?)\.(?:and|but)\(.*|[\]})\s;,:]*|pass|raise NotImplementedError|throw new Error\(.not implemented.\);?|// TODO: implement step|(?:#|//)\s*(?:background(?:-step)?|examples|outline-examples):.*)$")
# What a step's call says on its own line once its words are left out, and in it the code the step runs there: what its
# function answers (``() => world.seed(0)``), the function it names (``, openCart)``) or what follows its colon.
_RUNS_ON_ITS_LINE = re.compile(r"=>\s*(?!\{?\s*\}?[)\];,\s]*(?://.*)?$)\S|,\s*[A-Za-z_$][\w$.]*\s*\)|\):\s*(?!#|pass\b|raise NotImplementedError)\S")
_STEP_CALLED = re.compile(r"^\s*(?:(?:with\s+)?(?:await\s+)?(?:given|when|then|and_|but_)\(|\}?\)?\.(?:and|but)\()")
_TEXTS = re.compile(r"\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`")
# The first line of a story test's call whose words a formatter wrapped onto the next, and what such a line below it
# holds: its words, and what opens its function or closes the call.
_CALL_WRAPPED = re.compile(r"^\s*(?:(?:with\s+)?(?:await\s+)?(?:story|shareStory|scenario|background|given|when|then|and_|but_)|@\w+\.(?:scenario|given|when|then|and_|but_)|\}?\)?\.(?:and|but))\(\s*$")
_CALL_GOES_ON = re.compile(rf"^\s*(?:(?:{_TEXTS.pattern}),?|(?:async\s*)?\([^()]*\)\s*=>\s*\{{|\):?)\s*$")
_CLOSED_BY = {"(": ")", "[": "]", "{": "}"}


class CodeNotRead(ValueError):
    """The text is no code its language reads, such as a block whose brackets do not close."""


@dataclass
class StoryCall:
    """*StoryCall* is one call of a story test: its verb (``given``, ``and`` for one chained onto another), the text
    from start to end it is written on, what it says and where its words stand in their quotes, none for one that names
    its words or writes them in pieces, the scope a background names, where what it holds stands, and the calls in it."""

    verb: str
    start: int
    end: int
    said: Optional[str] = None
    words: Optional[Tuple[int, int]] = None
    scope: str = ""
    inner: Tuple[int, int] = (0, 0)
    inside: List["StoryCall"] = field(default_factory=list)

    # A background said in comments is no call (*SectionInCode*).
    is_comment = False

    @property
    def is_given(self) -> bool:
        return self.verb in ("given", "and", "but")

    def every(self) -> Iterator["StoryCall"]:
        """It and every call in it."""
        yield self
        for call in self.inside:
            yield from call.every()


def every_call(calls: List[StoryCall]) -> Iterator[StoryCall]:
    for call in calls:
        yield from call.every()


def says_no_code(line: str) -> bool:
    """Whether line is only a call of a background or of a step, what closes one, or what a new one holds until a person
    writes its code; a call that runs its code on the same line says some."""
    return _SAYS_NO_CODE.match(line) is not None and not (_STEP_CALLED.match(line) and _RUNS_ON_ITS_LINE.search(_TEXTS.sub('""', line)))


def lines_with_code(lines: List[str]) -> List[int]:
    """Which of lines, counted from the first, say code a person wrote (``says_no_code``): not those a formatter wrapped
    a story test's own call over, such as the words of a step and the line that opens its function."""
    written, wrapped = [], False
    for at, line in enumerate(lines):
        wrapped = _CALL_WRAPPED.match(line) is not None or (wrapped and _CALL_GOES_ON.match(line) is not None)
        if line.strip() and not wrapped and not says_no_code(line):
            written.append(at)
    return written


def story_calls(text: str, is_python: bool) -> List[StoryCall]:
    """The calls text, a story test or a block of one, writes, each with those inside it; refused (*CodeNotRead*) when
    text is no code of its language."""
    return list(_python_calls(text) if is_python else _brace_calls(text))


@lru_cache(maxsize=64)
def _python_calls(text: str) -> Tuple[StoryCall, ...]:
    return tuple(_PythonCalls(text).read())


@lru_cache(maxsize=64)
def _brace_calls(text: str) -> Tuple[StoryCall, ...]:
    return tuple(_BraceCalls(text).read())


class _PythonCalls:
    """The calls of a Python text, read from its syntax tree, a text of indented lines as the block it was cut from."""

    def __init__(self, text: str) -> None:
        self._lines = text.split("\n")
        first = next((line for line in self._lines if line.strip() and not line.lstrip().startswith("#")), "")
        self._above = 1 if first[:1].isspace() else 0
        try:
            self._tree = ast.parse(("if True:\n" if self._above else "") + text.lstrip("﻿"))
        except (SyntaxError, ValueError) as error:
            raise CodeNotRead(str(error)) from error
        self._starts = [0]
        for line in self._lines:
            self._starts.append(self._starts[-1] + len(line) + 1)

    def read(self) -> List[StoryCall]:
        return self._in(self._tree)

    def _in(self, node: ast.AST) -> List[StoryCall]:
        return self._among(list(ast.iter_child_nodes(node)))

    def _among(self, nodes: List[ast.AST]) -> List[StoryCall]:
        found: List[StoryCall] = []
        for node in nodes:
            call = self._call(node)
            found.extend([call] if call is not None else self._in(node))
        return found

    def _call(self, node: ast.AST) -> Optional[StoryCall]:
        if isinstance(node, (ast.With, ast.AsyncWith)):
            opened = node.items[0].context_expr
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.decorator_list:
            opened = node.decorator_list[0]
        else:
            return None
        verb, scope = self._verb_of(opened)
        if not verb:
            return None
        first = min([node.lineno, *(each.lineno for each in getattr(node, "decorator_list", []))]) - 1 - self._above
        last = self._last_line(node)
        call = StoryCall(verb, self._starts[first], self._starts[last + 1] - 1, scope=scope)
        args = opened.args if isinstance(opened, ast.Call) else []
        said = args[-1] if args and first != node.lineno - 1 - self._above else args[0] if args else None
        if isinstance(said, ast.Constant) and isinstance(said.value, str):
            start, end = self._at(said.lineno, said.col_offset), self._at(said.end_lineno, said.end_col_offset)
            written = QUOTED.match("\n".join(self._lines), start)
            if written is not None and written.end() == end:
                call.said, call.words = said.value, (start, end)
        body = node.body[0].lineno - 1 - self._above
        call.inner = (self._starts[body] if body > node.lineno - 1 - self._above else call.end, call.end)
        call.inside = self._among(node.body)
        return call

    def _verb_of(self, opened: ast.AST) -> Tuple[str, str]:
        if isinstance(opened, ast.Attribute) and isinstance(opened.value, ast.Name) and opened.value.id == "background":
            return "background", opened.attr
        called = opened.func if isinstance(opened, ast.Call) else None
        name = called.id if isinstance(called, ast.Name) else called.attr if isinstance(called, ast.Attribute) else ""
        return _PYTHON_VERBS.get(name, ""), ""

    def _last_line(self, node: ast.AST) -> int:
        """The last line of node, the comment lines under it that stand further in than it among them."""
        last, depth = node.end_lineno - 1 - self._above, node.col_offset
        at = last + 1
        while at < len(self._lines) and (not self._lines[at].strip() or (self._lines[at].lstrip().startswith("#") and len(self._lines[at]) - len(self._lines[at].lstrip()) > depth)):
            last = at if self._lines[at].strip() else last
            at += 1
        return last

    def _at(self, line: int, column: int) -> int:
        """Where column, counted in bytes as a syntax tree counts it, of line stands in the text."""
        written = self._lines[line - 1 - self._above]
        return self._starts[line - 1 - self._above] + len(written.encode("utf-8")[:column].decode("utf-8"))


class _BraceCalls:
    """The calls of a TypeScript or JavaScript text, read from its brackets."""

    def __init__(self, text: str) -> None:
        self._text = text
        self._code = code_alone(text)
        self._closes = self._brackets()

    def _brackets(self) -> Dict[int, int]:
        """Where each bracket opened closes; refused when one closes none, another or never."""
        opened, closes = [], {}
        for found in re.finditer(r"[()\[\]{}]", self._code):
            if found.group() in _CLOSED_BY:
                opened.append(found.start())
            elif not opened or _CLOSED_BY[self._code[opened[-1]]] != found.group():
                raise CodeNotRead(f"a {found.group()} on line {self._text.count(chr(10), 0, found.start()) + 1} closes nothing")
            else:
                closes[opened.pop()] = found.start()
        if opened:
            raise CodeNotRead(f"a {self._code[opened[-1]]} on line {self._text.count(chr(10), 0, opened[-1]) + 1} is never closed")
        return closes

    def read(self) -> List[StoryCall]:
        calls: List[StoryCall] = []
        holding: List[StoryCall] = []
        for found in _BRACE_CALL.finditer(self._code):
            call = self._call(found)
            while holding and holding[-1].end <= call.start:
                holding.pop()
            beside = holding[-1].inside if holding else calls
            if found.group("chained") and not (beside and beside[-1].is_given and not self._code[beside[-1].end:call.start].strip()):
                continue
            beside.append(call)
            holding.append(call)
        return calls

    def _call(self, found: "re.Match") -> StoryCall:
        opens = found.end() - 1
        closes = self._closes[opens]
        verb = (found.group("verb") or found.group("chained")).lower()
        call = StoryCall("story" if verb == "sharestory" else verb, found.start(), closes + 1)
        if not found.group("chained"):
            awaited = re.search(r"\bawait\s+$", self._code[: call.start])
            call.start = awaited.start() if awaited is not None else call.start
        at = _BESIDE_WORDS.match(self._text, opens + 1).end()
        written = QUOTED.match(self._text, at)
        if written is not None and self._code[written.end():closes + 1].lstrip()[:1] in (",", ")"):
            call.said, call.words = re.sub(r"\\(.)", r"\1", written.group()[1:-1]), (written.start(), written.end())
            call.scope = call.said if call.verb == "background" else ""
        arrow = self._code.find("=>", opens, closes)
        brace = self._code.find("{", arrow if arrow >= 0 else opens, closes)
        call.inner = (brace + 1, self._closes[brace]) if brace >= 0 else (closes, closes)
        return call


@lru_cache(maxsize=64)
def code_alone(text: str) -> str:
    """text, in a brace language, with each character of its comments, texts and patterns made a space, every line and
    every other character where it was."""
    kept, at = [], 0
    while True:
        found = _NO_CODE.search(text, at)
        if found is None:
            return "".join([*kept, text[at:]])
        start = found.start("pattern") if found.group("pattern") else found.start()
        end = _template_end(text, found.end()) if found.group("template") else found.end()
        kept += [text[at:start], re.sub(r"[^\n]", " ", text[start:end])]
        at = end


def _template_end(text: str, at: int) -> int:
    """Where the text between backticks that at stands in ends, each ``${...}`` in it passed over with the texts it holds."""
    depth = 0
    while at < len(text):
        if text[at] == "\\":
            at += 2
            continue
        if not depth and text[at] == "`":
            return at + 1
        if not depth and text.startswith("${", at):
            depth, at = 1, at + 2
            continue
        if depth:
            held = _NO_CODE.match(text, at)
            if held is not None and not held.group("pattern"):
                at = _template_end(text, held.end()) if held.group("template") else held.end()
                continue
            depth += {"{": 1, "}": -1}.get(text[at], 0)
        at += 1
    return len(text)
