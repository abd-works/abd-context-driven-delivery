"""What of a script is no code: its comments, its strings, its regular expressions, the words of its template strings and
those a person reads between the tags of its elements, `<h1>Ledger</h1>`, told apart from left to right, so a quote or a bracket inside one of them is never read as code and the code after it
never as words (card 593fe059c14b)."""

from __future__ import annotations

import re
from functools import cached_property
from typing import Iterator, NamedTuple

_STRING = r""""(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'"""
_NEXT = re.compile(rf"""(?s)(?P<comment>/\*.*?\*/|//[^\n]*)|(?P<string>{_STRING})|(?P<template>`)|(?P<slash>/)""")
# The same in the code a template string holds, whose brackets say where it ends.
_NEXT_HELD = re.compile(rf"{_NEXT.pattern}|(?P<bracket>[{{}}])")
# The same where elements may be written, `<Page>` or `<>`.
_TAG = r"(?P<tag><(?=[A-Za-z_$>]))"
_NEXT_OF_ELEMENTS = re.compile(rf"{_NEXT.pattern}|{_TAG}")
_NEXT_HELD_OF_ELEMENTS = re.compile(rf"{_NEXT_HELD.pattern}|{_TAG}")
_OPENED = re.compile(r"<([\w$.:-]*)(?!\s*,|\s+extends\b)")
# What an opening tag holds, up to its end: a value in quotes, code in brackets, a comment.
_IN_TAG = re.compile(r"""(?s)(?P<string>"[^"]*"|'[^']*')|(?P<comment>/\*.*?\*/|//[^\n]*)|(?P<alone>/>)|(?P<bracket>\{)|(?P<arrow>=>)|(?P<end>>)""")
_BETWEEN_TAGS = re.compile(r"[^<{]*")
_CLOSED = re.compile(r"</\s*([\w$.:-]*)\s*>")
# The scripts whose code may write elements; in the others `<Page>` is a type.
_WITH_ELEMENTS = frozenset({".tsx", ".jsx", ".js", ".mjs", ".cjs"})
_REGEXP = re.compile(r"/(?![*/])(?:\\[^\n]|\[(?:\\[^\n]|[^\]\\\n])*\]|[^/\\\[\n])+/[A-Za-z]*")
_IN_TEMPLATE = re.compile(r"(?s)\\.|`|\$\{")
# The words a regular expression may follow, where a slash after any other word divides.
_BEFORE_REGEXP = re.compile(r"(?<![\w$.])(?:return|typeof|case|in|of|delete|void|throw|new|else|do|instanceof|await|yield)$")
# What stands before a slash that begins a regular expression; a `<` begins the end of a tag, `</p>`, and a `>` one only
# as `=>`.
_MARKS_BEFORE_REGEXP = frozenset("(,=:[!&|?{;+-*%^~")


class Prose(NamedTuple):
    """One span of a script that is no code, from start to end, and the code a template string holds in it, each
    `${...}` between its brackets with the prose found there."""

    kind: str
    start: int
    end: int
    held: tuple[tuple[int, int, tuple["Prose", ...]], ...] = ()


class ScriptProse:
    """*ScriptProse* is what of text, a script or another brace language's code, is no code. suffix, its file's ending,
    says whether it may write elements."""

    def __init__(self, text: str, suffix: str = "") -> None:
        self._text = text
        writes_elements = suffix in _WITH_ELEMENTS
        self._next = _NEXT_OF_ELEMENTS if writes_elements else _NEXT
        self._next_held = _NEXT_HELD_OF_ELEMENTS if writes_elements else _NEXT_HELD

    @cached_property
    def spans(self) -> tuple[Prose, ...]:
        """Each comment, string, regular expression, template string and span of words between two tags, in order, none
        inside another."""
        return self._read(0)[0]

    @cached_property
    def blanked(self) -> str:
        """The text with each character of its prose a space, every line and every name of its code kept in place, the
        code a template string holds among them."""
        return "".join(self._blanked(0, len(self._text), self.spans))

    def without(self, *kinds: str) -> str:
        """The text with each character of its prose of kinds, all of it when none is named, a space, what a template
        string holds with it, every line kept."""
        kept, at = [], 0
        for prose in self.spans:
            if not kinds or prose.kind in kinds:
                kept += [self._text[at:prose.start], _spaces(self._text[prose.start:prose.end])]
                at = prose.end
        return "".join([*kept, self._text[at:]])

    def _blanked(self, start: int, end: int, spans: tuple[Prose, ...]) -> Iterator[str]:
        for prose in spans:
            yield self._text[start:prose.start]
            start = prose.start
            for opened, closed, held in prose.held:
                yield _spaces(self._text[start:opened])
                yield from self._blanked(opened, closed, held)
                start = closed
            yield _spaces(self._text[start:prose.end])
            start = prose.end
        yield self._text[start:end]

    def _read(self, at: int, is_held: bool = False) -> tuple[tuple[Prose, ...], int]:
        """The prose from at on, and where the code it is in ends: at the text's end, or, for code a template string
        holds, at the bracket that closes it."""
        found, text, start, depth, following = [], self._text, at, 0, self._next_held if is_held else self._next
        while (mark := following.search(text, at)) is not None:
            at = mark.end()
            kind = mark.lastgroup
            if kind == "bracket":
                depth += 1 if mark.group() == "{" else -1
                if depth < 0:
                    return tuple(found), mark.start()
            elif kind == "slash":
                expression = _REGEXP.match(text, mark.start()) if self._begins_value(start, mark.start(), found) else None
                if expression is not None:
                    at = expression.end()
                    found.append(Prose("regexp", mark.start(), at))
            elif kind == "tag":
                element = self._element(mark.start()) if self._begins_value(start, mark.start(), found) else None
                if element is not None:
                    held, at = element
                    found += held
            elif kind == "template":
                template = self._template(mark.start())
                if template is not None:
                    at = template.end
                    found.append(template)
            else:
                found.append(Prose(kind, mark.start(), at))
        return tuple(found), len(text)

    def _template(self, start: int) -> Prose | None:
        """The template string that begins at start; none when nothing ends it."""
        held, at = [], start + 1
        while (mark := _IN_TEMPLATE.search(self._text, at)) is not None:
            at = mark.end()
            if mark.group() == "`":
                return Prose("template", start, at, tuple(held))
            if mark.group() == "${":
                inside, closed = self._read(at, True)
                held.append((at, closed, inside))
                at = closed
        return None

    def _element(self, start: int) -> tuple[list[Prose], int] | None:
        """The prose of the element that begins at start, and where the element ends; none when nothing closes it, as a
        type's parameters, `<T>(value: T) => T`, are never closed."""
        opened = _OPENED.match(self._text, start)
        if opened is None:
            return None
        found, at = [], opened.end()
        while (mark := _IN_TAG.search(self._text, at)) is not None:
            at, kind = mark.end(), mark.lastgroup
            if kind == "alone":
                return found, at
            if kind == "end":
                return self._words(opened.group(1), at, found)
            if kind == "bracket":
                inside, closed = self._read(at, True)
                found += inside
                at = closed + 1
            elif kind != "arrow":
                found.append(Prose(str(kind), mark.start(), at))
        return None

    def _words(self, name: str, at: int, found: list[Prose]) -> tuple[list[Prose], int] | None:
        """found, the prose of the tag that opens the element name, with that between it and the tag that closes it, from
        at on, and where the element ends."""
        while at < len(self._text):
            end = _BETWEEN_TAGS.match(self._text, at).end()
            if self._text[at:end].strip():
                found.append(Prose("words", at, end))
            closed = _CLOSED.match(self._text, end)
            if closed is not None:
                return (found, closed.end()) if closed.group(1) == name else None
            if self._text[end:end + 1] == "{":
                inside, ended = self._read(end + 1, True)
                found += inside
                at = ended + 1
                continue
            element = self._element(end)
            if element is None:
                return None
            found += element[0]
            at = element[1]
        return None

    def _begins_value(self, start: int, at: int, found: list[Prose]) -> bool:
        """Whether a value begins at at, a regular expression or an element, rather than the mark there divides or
        compares what stands before it, the code from start on, whose prose so far is found."""
        for prose in reversed(found):
            if prose.kind != "comment" or self._text[prose.end:at].strip():
                break
            at = prose.start
        before = self._text[max(start, at - 40):at].rstrip()
        if not before:
            return not self._text[start:at].strip()
        if before[-1] == ">":
            return before.endswith("=>")
        if before.endswith(("++", "--")):
            return False
        return before[-1] in _MARKS_BEFORE_REGEXP or _BEFORE_REGEXP.search(before) is not None


def _spaces(text: str) -> str:
    return re.sub(r"[^\n]", " ", text)
