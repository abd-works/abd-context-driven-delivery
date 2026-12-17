"""EditHeld. Whether a file's text holds what an edit changed in it, whoever wrote it there: the one check a file that
waits for an edit is held to, by graph.discard with a format and by the try of a file changed outside the session (card
7f62f1f11f3e, GitHub #275), held tight since a wrong "held" ends a wait without anybody being told (card 48021480a0cb)."""

from __future__ import annotations

import difflib
import re
from collections import Counter

from harness.graph.edit_in_log import plain_text

_WORD = re.compile(r"\w+")
# A line's words and its signs, each sign one token, so spacing is the hand's own but x = 1 never holds x = -1.
_TOKEN = re.compile(r"\w+|[^\w\s]")
# A word or words marked in markdown, `code`, *a term* or **an actor**: the marks are how the scenarios file shows them,
# which a step written by hand may leave out, so they are no part of what a line says. A mark stands beside no letter
# outside it, so a*b*c is a product, not b marked.
_MARKED = re.compile(r"(?<!\w)(\*\*|\*|`)(?=\S)(.+?)(?<=\S)\1(?!\w)")
# A string in code, where a story test writes its steps' words, and so the one place of a code line that carries marks.
_QUOTED = re.compile(r"\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'")
# A comment that ends a line of code after what it says, # in Python or // in TypeScript and JavaScript, a space before it.
_TRAILING_COMMENT = re.compile(r"\s(#|//).*$")
# The files whose lines are markdown, marks and all; every other file the graph writes is code.
_MARKDOWN = (".md", ".markdown")
# The start of a line that is a comment in the languages CDD writes: Python, TypeScript and JavaScript, SQL, HTML, and the
# lines inside a block comment.
_COMMENT = re.compile(r"^(#|//|--|<!--|/\*|\*(\s|/|$))")
# The body a code adapter writes for an operation nobody has written yet, which a person replaces with the real one.
_STUB_BODY = re.compile(r"^(raise NotImplementedError(\(.*\))?|pass|\.\.\.|throw new Error\(.*not implemented.*\);?)$", re.IGNORECASE)


class EditHeld:
    """What one edit changed in one file, from before to after (None where the file is not there), held against a
    text somebody else may have written, in file, whose name says whether its lines are markdown or code. The text
    holds the edit when it has every line the edit put in, but a stub body, as many times as the edit left it, and
    none of the lines it took out, but a stub body, more times than the edit left them, since a stub is in many
    places and comes and goes with other work; and, for every change, the lines the edit kept beside it, but stubs,
    which place the change in the file: a hand edit that changed those lines conflicts with the edit, and is told as
    a conflict, whatever words it reuses. A line with words is held by a line of the text with all its words and
    signs in that order and no others, spacing aside, since a person writing the edit's lines by hand writes them
    their own way, such as a comment after a signature in code, a body in place of the stub, or a step without the
    markdown marks of its words (`code`, *a term*, **an actor**), which file names whether it is markdown or code:
    in code only a string's words carry marks, so a*b*c and f(*args) keep their stars, and a comment ending a line
    is not what the line says, so foo() # x = 1 never holds x = 1, nor return x + 1 hold return x. A line that is a
    comment holds only a comment, so a line left commented out keeps the file waiting; a line with no words, such as
    a lone brace, is held only whole. An edit that only moved lines, or only put in or took out blank lines, is held
    when the text has the lines around each change in the edit's new order. An edit that put in nothing but a stub,
    or changed nothing, has nothing to prove, so it is never taken as held."""

    def __init__(self, before: str | None, after: str | None, file: str) -> None:
        self._after_is_there = after is not None
        self._said = _said_in_markdown if file.lower().endswith(_MARKDOWN) else _said_in_code
        was_lines, then_lines = self._lines_in_order(before), self._lines_in_order(after)
        was, self._then = Counter(was_lines), Counter(then_lines)
        self._put_in = [line for line in (self._then - was) if not _STUB_BODY.match(line)]
        self._taken_out = [line for line in (was - self._then) if not _STUB_BODY.match(line)]
        self._kept_beside = self._kept_beside_changes(was_lines, then_lines)
        self._in_new_order = self._around_changes(was_lines, then_lines) or self._around_changes(self._lines_in_order(before, blank=True), self._lines_in_order(after, blank=True))

    def is_in(self, now: str | None) -> bool:
        """Whether now, a file's text, None for a file that is not there, holds the edit."""
        if now is None or not self._after_is_there:
            return now is None and not self._after_is_there
        lines = self._lines_in_order(now)
        if not self._put_in and not self._taken_out:
            return bool(self._in_new_order) and all(self._in_order(run, lines) for run in self._in_new_order)
        held = Counter(lines)
        proved = [*self._put_in, *self._kept_beside]
        return all(self._times_held(line, lines) >= self._then[line] for line in proved) and all(held[line] <= self._then[line] for line in self._taken_out)

    def _times_held(self, line: str, lines: list[str]) -> int:
        """How many of lines hold line (*_holds*)."""
        return sum(1 for each in lines if self._holds(each, line))

    def _in_order(self, run: list[str], lines: list[str]) -> bool:
        """Whether lines hold each line of run, one after another in run's order."""
        rest = iter(lines)
        return all(any(self._holds(each, line) for each in rest) for line in run)

    def _around_changes(self, was: list[str], then: list[str]) -> list[list[str]]:
        """For each run of lines the edit changed, the lines it left there with the one it kept just before and just
        after, blank lines and stubs aside, in the edit's new order."""
        runs: list[list[str]] = []
        for kind, _, _, start, end in difflib.SequenceMatcher(None, was, then, autojunk=False).get_opcodes():
            if kind != "equal":
                run = [line for line in then[max(start - 1, 0):end + 1] if line and not _STUB_BODY.match(line)]
                if run:
                    runs.append(run)
        return runs

    def _kept_beside_changes(self, was: list[str], then: list[str]) -> list[str]:
        """The lines the edit kept just before and just after each run of lines it changed, but stubs, which place the
        change in the file."""
        beside: list[str] = []
        for kind, _, _, start, end in difflib.SequenceMatcher(None, was, then, autojunk=False).get_opcodes():
            if kind != "equal":
                beside.extend(then[index] for index in (start - 1, end) if 0 <= index < len(then) and not _STUB_BODY.match(then[index]))
        return list(dict.fromkeys(beside))

    def _lines_in_order(self, text: str | None, blank: bool = False) -> list[str]:
        """Each line of text, its ends trimmed, in order; blank ones only when blank is asked for."""
        return [line for line in map(str.strip, plain_text(text or "").split("\n")) if line or blank]

    def _holds(self, line: str, edited: str) -> bool:
        """Whether line, of a text somebody wrote, holds edited, a line of the edit: whole for one with no words, else by
        all its words and signs in order, spacing and a trailing comment of the hand's own aside, and a comment only by
        a comment."""
        if not _WORD.search(edited):
            return line == edited
        if _COMMENT.match(line) and not _COMMENT.match(edited):
            return False
        return self._said(line) == self._said(edited)


def _said_in_markdown(line: str) -> list[str]:
    """The words and signs of a markdown line, its marks aside."""
    return _TOKEN.findall(_MARKED.sub(r"\2", line))


def _said_in_code(line: str) -> list[str]:
    """The words and signs of a code line: a comment that ends it aside, and marks only inside its strings, where a story
    test writes its steps' words."""
    if not _COMMENT.match(line):
        comment = _TRAILING_COMMENT.search(_QUOTED.sub(lambda quoted: "_" * len(quoted.group()), line))
        line = line[:comment.start()] if comment else line
    return _TOKEN.findall(_QUOTED.sub(lambda quoted: _MARKED.sub(r"\2", quoted.group()), line))
