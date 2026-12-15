"""ParameterList. The parameters a member's code writes between its brackets, written again with some of them declared
otherwise, added or taken off, and everything else between the brackets as it was: the comments, the marks Python puts
between parameters (`/`, `*`), and the text of each parameter nothing new is said of (card 92a30153e17a)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import NamedTuple, Optional

from cdd_guidance.practices.source_code import ScriptProse

Span = tuple[int, int]

_PYTHON = re.compile(r"""(?s)(?P<comment>\#[^\n]*)|\"{3}(?:\\.|[^\\])*?\"{3}|'{3}(?:\\.|[^\\])*?'{3}|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'""")
# What stands for each character of a quoted text in the code alone: part of a word, so no mark of the language.
_QUOTED = "_"


class CodeText:
    """Lines of code with their code told from their words: text as it is written, code the same text with each comment
    blanked and each quoted text filled in, a script's regular expressions among them, every place kept, and where each
    comment is."""

    def __init__(self, text: str, is_python: bool = False) -> None:
        self.text = text
        prose = [("comment" if found["comment"] else "string", *found.span()) for found in _PYTHON.finditer(text)] if is_python else [each[:3] for each in ScriptProse(text).spans]
        self.comments: list[Span] = [(start, end) for kind, start, end in prose if kind == "comment"]
        code, at = [], 0
        for kind, start, end in prose:
            code += [text[at:start], re.sub(r"[^\n]", " " if kind == "comment" else _QUOTED, text[start:end])]
            at = end
        self.code = "".join([*code, text[at:]])

    def comments_in(self, span: Span) -> list[str]:
        return [self.text[start:end] for start, end in self.comments if span[0] <= start and end <= span[1]]

    def line_at(self, place: int) -> int:
        """The line of the text place is on, counted from 0."""
        return self.text.count("\n", 0, place)

    def comment_lost(self, span: Span, written: str) -> Optional[Span]:
        """The first comment in span that written, the text that takes its place, no more holds; none when it holds
        each."""
        return next(((start, end) for start, end in self.comments if span[0] <= start and end <= span[1] and self.text[start:end] not in written), None)


@dataclass(frozen=True)
class HeldParameter:
    """One parameter as the code writes it, by its places in the text: the whole of it, the name a declaration calls it
    by, with its stars or its dots, where that name is, its type after the name and its default after both; or a mark of
    Python's, `/` or `*`, which is its name and no more. name_at is none for one that gives no one name, such as
    `{ price, at }: Sale`."""

    name: str
    span: Span
    name_at: Optional[Span] = None
    type_at: Optional[Span] = None
    default_at: Optional[Span] = None
    is_optional: bool = False


class Written(NamedTuple):
    """One parameter to write: its text, and the one held that it takes the place of; none for one added."""

    text: str
    held: Optional[HeldParameter] = None


class ParameterList:
    """*ParameterList* is the text of code between the brackets at opened and closed, and the parameters held there, in
    their order."""

    def __init__(self, code: CodeText, opened: int, closed: int, held: list[HeldParameter]) -> None:
        self._code = code
        self._start, self._end = opened + 1, closed
        self._held = held

    def rewritten(self, parameters: list[Written], indent: str, unit: str, before_comment: str) -> str:
        """The text between the brackets with parameters as its own, in their order: each in its place where they are
        those held, else written anew with the comments about them, each on a line of its own, indent and unit before
        it, where they were on lines or a comment ends its line. before_comment goes between a comma and a comment."""
        if [each.held for each in parameters] == list(self._held):
            return self._in_place(parameters)
        if not self._is_on_lines(parameters):
            return ", ".join(" ".join([*self._above(each.held), each.text, *self._after(each.held)]) for each in parameters)
        lines = []
        for at, each in enumerate(parameters, 1):
            # A script allows no comma after the parameter that takes the rest of them.
            comma = "" if at == len(parameters) and each.text.startswith("...") else ","
            after = "".join(f"{before_comment}{comment}" for comment in self._after(each.held))
            lines += [*(f"{indent}{unit}{comment}" for comment in self._above(each.held)), f"{indent}{unit}{each.text}{comma}{after}"]
        lines += [f"{indent}{unit}{comment}" for comment in self._last_comments]
        return "\n" + "\n".join(lines) + f"\n{indent}" if lines else ""

    def _in_place(self, parameters: list[Written]) -> str:
        text, end = self._code.text, self._end
        written = []
        for each in reversed(parameters):
            written[:0] = [each.text, text[each.held.span[1]:end]]
            end = each.held.span[0]
        return text[self._start:end] + "".join(written)

    def _is_on_lines(self, parameters: list[Written]) -> bool:
        """Whether a line of the code ends between the parameters held, or a comment kept ends its line."""
        comments = [comment for each in parameters for comment in (*self._above(each.held), *self._after(each.held))]
        starts = [each.span[0] for each in self._held]
        ends = [each.span[1] for each in self._held]
        gaps = [self._code.code[start:end] for start, end in zip([self._start, *ends], [*starts, self._end])]
        return any("\n" in gap for gap in gaps) or any(not comment.startswith("/*") for comment in [*comments, *self._last_comments])

    ## the comments about each parameter

    def _above(self, held: Optional[HeldParameter]) -> list[str]:
        return [self._code.text[slice(*comment)] for comment in self._comments if held is not None and self._comments[comment] == (held, "above")]

    def _after(self, held: Optional[HeldParameter]) -> list[str]:
        return [self._code.text[slice(*comment)] for comment in self._comments if held is not None and self._comments[comment] == (held, "after")]

    @property
    def _last_comments(self) -> list[str]:
        return [self._code.text[slice(*comment)] for comment, about in self._comments.items() if about[0] is None]

    @property
    def _comments(self) -> dict[Span, tuple[Optional[HeldParameter], str]]:
        """Each comment between the brackets and outside every parameter, with the parameter it is about and where it
        stands to it: after the one before it on its line, unless a comma parts them and another follows on that line,
        else above the one that follows; with none for one under the last of them."""
        about = {}
        for comment in self._code.comments:
            if not self._start <= comment[0] < self._end or any(each.span[0] <= comment[0] < each.span[1] for each in self._held):
                continue
            before = next((each for each in reversed(self._held) if each.span[1] <= comment[0]), None)
            following = next((each for each in self._held if each.span[0] >= comment[1]), None)
            is_beside = before is not None and "\n" not in self._code.text[before.span[1]:comment[0]]
            is_next = following is not None and "," in self._code.code[before.span[1] if before else self._start:comment[0]] and "\n" not in self._code.text[comment[1]:following.span[0]]
            about[comment] = (before, "after") if is_beside and not is_next else (following, "above")
        return about
