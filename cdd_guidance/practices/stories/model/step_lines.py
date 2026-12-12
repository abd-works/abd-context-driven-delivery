"""StepLines. Where the code of a step names what it invokes or observes: the line an edge from the step keeps
(``named_on``), so a view opens what the step reaches under the line that names it, not under the step's first line."""

from __future__ import annotations

import re
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Callable

from harness.graph.file_lines import long_path
from harness.graph.edge import NAMED_ON_FACT, EdgeFacts

from cdd_guidance.practices.stories.model.story_tree import EXAMPLE_TYPE

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.story_tree import StoryTree

# Where a comment or a string starts in code: a doc string, a block comment, a line comment, or a quote.
_TRIPLE_QUOTES = ('"""', "'''")
_LINE_COMMENT = "//"
_HASH_COMMENT = "#"
_BLOCK_COMMENT = ("/*", "*/")
_QUOTES = "'\"`"
# The suffixes of the files whose comments start with a hash, and of the markdown files whose text is all words.
_HASH_COMMENTED = frozenset({".py"})
_MARKDOWN = frozenset({".md", ".markdown"})
# An identifier as code writes it.
_CODE_WORD = re.compile(r"[A-Za-z_$][\w$]*")


def is_markdown(file: str) -> bool:
    """Whether file is a markdown file, whose text is all words."""
    return PurePosixPath(file).suffix.lower() in _MARKDOWN


def code_words(code: str, suffix: str) -> frozenset[str]:
    """The identifiers code, written in a file with suffix, reads as code: never a word of a comment or a string."""
    return frozenset(_CODE_WORD.findall(blanked(code, suffix in _HASH_COMMENTED)))


@lru_cache(maxsize=8_192)
def blanked(text: str, hash_comments: bool) -> str:
    """text with each character of its comments and strings made a space (*_Blanked*), worked out once for each text:
    every refresh of the graph links each step again, and blanking each step's body and each step file character by
    character took a second of a one-file refresh of this repository (card 2f5349326f11)."""
    return _Blanked(text, hash_comments).code


class StepLines:
    """The lines each step of the Stories graph names what it reaches on, read once for each file its steps are written
    in: a step's lines run from its own first line to the line before the next step of its file starts."""

    def __init__(self, tree: StoryTree) -> None:
        self._tree = tree
        self._root = Path(tree.stories.in_graph.source_root)
        self._files: dict[str, StepFile] = {}
        # The lines each file's steps start on, by the file, gathered from every step once.
        self._starts: dict[str, list[int]] | None = None

    def named_on(self, step: "Node", reached: "Node") -> EdgeFacts:
        """The fact of the line of step's code that first names reached, what the step invokes or observes; for an
        example a scenarios file links, the line that links its path; the step's own first line when none does."""
        written = self._file(step)
        if written.is_markdown and reached.type == EXAMPLE_TYPE:
            line = written.line_linking(step.source.start_line, reached.path)
        else:
            line = written.line_naming(step.source.start_line, reached.name)
        return {NAMED_ON_FACT: [str(line)]}

    def _file(self, step: "Node") -> "StepFile":
        """The file step is written in, from its own root, read once."""
        relative = step.source.file
        if relative not in self._files:
            path = Path(step.source.root or self._root, relative)
            text = long_path(path).read_text(encoding="utf-8") if long_path(path).is_file() else ""
            self._files[relative] = StepFile(text, PurePosixPath(relative).suffix.lower(), self._starts_in(relative))
        return self._files[relative]

    def _starts_in(self, relative: str) -> list[int]:
        """The lines the steps written in the file start on, the steps of every file gathered once rather than for each
        file read (card 2f5349326f11)."""
        if self._starts is None:
            self._starts = {}
            for each in self._tree.every_step():
                if each.source is not None:
                    self._starts.setdefault(each.source.file, []).append(each.source.start_line)
        return self._starts.get(relative, [])


class StepFile:
    """One file the steps are written in, its comments and strings blanked when it is code, and the lines its steps
    start on, so a name only a comment, a doc string or a step's words hold is found in no line of its code."""

    def __init__(self, text: str, suffix: str, step_lines: list[int]) -> None:
        self.is_markdown = suffix in _MARKDOWN
        written = text if self.is_markdown else blanked(text, suffix in _HASH_COMMENTED)
        self._lines = written.split("\n")
        self._step_lines = sorted(step_lines)

    def line_naming(self, step_line: int, name: str) -> int:
        """The first line of the step starting at step_line, before the next step starts, that names name; the step's
        own line when none does."""
        return self._first_line(step_line, re.compile(rf"\b{re.escape(name)}\b").search)

    def line_linking(self, step_line: int, path: str) -> int:
        """The first line of the step starting at step_line that links the example at path
        (``[the atlas](#sell-books/stock-books/stock-book/grand-atlas)``); the step's own line when none does."""
        return self._first_line(step_line, lambda line: f"(#{path})" in line)

    def _first_line(self, step_line: int, holds: Callable[[str], object]) -> int:
        """The first line of the step starting at step_line, before the next step starts, that holds answers for; the
        step's own line when none does."""
        last = min(len(self._lines), self._next_step_after(step_line) - 1)
        return next((line for line in range(step_line, last + 1) if holds(self._lines[line - 1])), step_line)

    def _next_step_after(self, step_line: int) -> int:
        """The line the next step of the file starts on, found by halving the sorted lines: every refresh asks it of each
        step, and looking through every step of the file for each grew with the square of its steps (card 2f5349326f11)."""
        after = bisect_right(self._step_lines, step_line)
        return self._step_lines[after] if after < len(self._step_lines) else len(self._lines) + 1


class _Blanked:
    """Text with each character of its comments and strings made a space, its line breaks kept, so every line of the
    code stays the line it was."""

    def __init__(self, text: str, hash_comments: bool) -> None:
        self._text = text
        self._hash_comments = hash_comments

    @property
    def code(self) -> str:
        kept: list[str] = []
        index = 0
        while index < len(self._text):
            skipped = self._prose_end(index)
            kept.append(re.sub(r"[^\n]", " ", self._text[index:skipped]) if skipped > index else self._text[index])
            index = max(skipped, index + 1)
        return "".join(kept)

    def _prose_end(self, index: int) -> int:
        """Where the comment or string starting at index ends; index itself when none starts there."""
        closing = self._closing_at(index)
        if closing:
            return self._end_of(self._text.find(closing, index + 2), len(closing))
        if self._text.startswith(_LINE_COMMENT, index) or (self._hash_comments and self._text.startswith(_HASH_COMMENT, index)):
            return self._end_of(self._text.find("\n", index), 0)
        if self._text[index] not in _QUOTES:
            return index
        return self._string_end(index)

    def _closing_at(self, index: int) -> str:
        """What closes a doc string or block comment starting at index; none when neither starts there."""
        quotes = next((quotes for quotes in _TRIPLE_QUOTES if self._text.startswith(quotes, index)), "")
        return quotes or (_BLOCK_COMMENT[1] if self._text.startswith(_BLOCK_COMMENT[0], index) else "")

    def _string_end(self, index: int) -> int:
        """Where the string quoted at index ends: a back-quoted string may run over lines, any other ends with its line."""
        quote = self._text[index]
        at = index + 1
        while at < len(self._text) and self._text[at] != quote and (quote == "`" or self._text[at] != "\n"):
            at += 2 if self._text[at] == "\\" else 1
        return min(at + 1, len(self._text))

    def _end_of(self, found: int, length: int) -> int:
        return len(self._text) if found < 0 else found + length
