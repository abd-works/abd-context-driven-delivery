"""SectionInCode. What an edit writes on the lines of a story's or a scenario's block in a story test, in any language,
besides its name and its steps: the comment lines that describe a story, the line that carries the examples its scenarios
share, and a background, every other line as read."""

from __future__ import annotations

import json
import re
from difflib import SequenceMatcher
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from cdd_guidance.practices.stories.model.givens_in_code import GIVEN_COMMENT, GivensInCode
from cdd_guidance.practices.stories.model.story_writing import FRONT_MATTER_MARK, NOTES_MARK, story_description, story_notes_lines

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_map import Background, Story
    from cdd_guidance.practices.stories.model.story_test_spans import SpanAsRead

# The comment line that names a story, and what it opens with, in any language's comment mark.
_STORY_SAID = re.compile(r"^(?P<lead>\s*(?:#|//|/?\*+)\s*)Story:")
# What each comment line that describes a story opens with after its comment mark.
_DESCRIBED = re.compile(rf"^(?:Actor:|Kind:|{re.escape(FRONT_MATTER_MARK)}(?:\s|$)|{re.escape(NOTES_MARK)}(?:\s|$))")
_SHARED_EXAMPLES = "background-examples:"
# The line that opens a background's block, in each language, with the scope it names.
_BACKGROUND_BLOCK = re.compile(r"^\s*(?:with background\.(?P<attribute>\w+)\s*:|background\(\s*(?:['\"](?P<called>\w+)['\"])?)")
# A background a story test writes as comments, as Python writes a scenario's own.
_BACKGROUND_COMMENT = re.compile(r"^\s*(?:#|//)\s*background:\s*(?P<name>.*?)\s*$")

# A line of a given that holds no code of its own: its call or its comment, what closes it, or what keeps it valid code.
_SAYS_NO_CODE = re.compile(r"^\s*(?:(?:with\s+)?(?:given|and_|but_)\(.*|(?:\}?\)?)\.(?:and|but)\(.*|[\]})\s;,:]*|pass|(?:#|//)\s*background-step:.*)$")


class SectionInCode:
    """*SectionInCode* is the block of a story or a scenario in a story test, with the comment lines above it, as the
    format's adapter read it for one edit (*SpanAsRead*); each edit answers the block's lines as it leaves them, or none
    when the block writes nothing the edit changes and has no place for it."""

    # The edits a section takes, by the name a span is told them by.
    EDITS = ("described", "shared_examples_written", "background_put", "background_taken", "given_said", "given_put", "given_taken")

    def __init__(self, span: "SpanAsRead", is_scenario: bool) -> None:
        self._span = span
        self._lines = list(span.lines)
        self._is_scenario = is_scenario

    def made(self, operation: str, arguments: Dict[str, Any]) -> Optional[List[str]]:
        """The lines once operation, one of ``EDITS``, is made with arguments."""
        return getattr(self, f"_{operation}")(**arguments)

    def _described(self, story: "Story") -> Optional[List[str]]:
        """Its actors, its kind, its front matter and its notes written anew under the comment line that names it."""
        named = next((at for at in range(self._span.opening) if _STORY_SAID.match(self._lines[at])), None)
        if named is None:
            return None
        lead = _STORY_SAID.match(self._lines[named]).group("lead")
        mark = lead.strip()
        said = [at for at in range(named + 1, self._span.opening) if self._lines[at].strip().startswith(mark) and _DESCRIBED.match(self._lines[at].strip()[len(mark):].strip())]
        kept = [line for at, line in enumerate(self._lines) if at not in said]
        return [*kept[:named + 1], *story_description(story, lead), *story_notes_lines(story, lead), *kept[named + 1:]]

    def _shared_examples_written(self, rows: Dict[str, Any]) -> List[str]:
        """The line that carries the examples its scenarios share written anew with rows, else put in on a comment line
        of its own just above the line that opens its block, as a story test written from its scenarios file carries
        them."""
        written = f"{_SHARED_EXAMPLES} {json.dumps(rows, ensure_ascii=False)}"
        at = next((at for at in range(self._span.opening) if _SHARED_EXAMPLES in self._lines[at]), None)
        if at is not None:
            self._lines[at] = f"{self._lines[at].split(_SHARED_EXAMPLES, 1)[0]}{written}"
            return self._lines
        opening = self._lines[self._span.opening]
        indent = opening[: len(opening) - len(opening.lstrip())]
        self._lines.insert(self._span.opening, f"{indent}{self._span.writing.language.line_comment} {written}")
        return self._lines

    def _background_put(self, background: "Background") -> List[str]:
        """background put in first in its block."""
        writing = self._span.writing
        inner = self._inner
        written = self._background_written(background)
        at = self._first_inside
        parted = [""] if not self._is_scenario and writing.scenario_gap and at < len(self._lines) and self._lines[at].strip() else []
        return [*self._lines[:at], *(f"{inner}{line}" if line else line for line in written), *parted, *self._lines[at:]]

    def _background_taken(self, name: str) -> List[str]:
        """The background called name taken out with the blank lines after it; a block that writes none is left."""
        found = self._background(name)
        if found is None:
            return self._lines
        first, last = found
        while last + 1 < len(self._lines) and not self._lines[last + 1].strip():
            last += 1
        return [*self._lines[:first], *self._lines[last + 1:]]

    def _given_said(self, name: str, at: int, text: str) -> Optional[List[str]]:
        """The words of the at-th given of the background called name written as text; a block that writes no such given
        is left, and one whose given writes no words of its own refuses them (*GivenWordsNotWritten*)."""
        givens = self._givens(name)
        if givens is not None:
            givens.said(at, text)
        return self._lines

    def _given_put(self, name: str, background: "Background", chained_onto: int) -> Optional[List[str]]:
        """The last given of background put in the background called name (*GivensInCode* ``put``); a block that writes
        no background is left, and one whose background has no given to put it after has no place for it."""
        givens = self._givens(name)
        if givens is None:
            return self._lines
        return self._lines if givens.put(self._background_written(background), chained_onto) else None

    def code_taken(self, name: str, place: Tuple[int, int], kept: List[str]) -> List[Tuple[int, str]]:
        """Each line the given at place takes out with it (``_given_taken``) beside its call and the lines that close
        it: the code a person wrote in it, with the number of each, counted from the block's first line."""
        before = list(self._lines)
        left = self._given_taken(name, place, kept)
        taken = [at for tag, start, end, _, _ in SequenceMatcher(None, before, left, autojunk=False).get_opcodes() if tag != "equal" for at in range(start, end)]
        return [(at, before[at]) for at in taken if not _SAYS_NO_CODE.match(before[at])]

    def _given_taken(self, name: str, place: Tuple[int, int], kept: List[str]) -> List[str]:
        """The given at place of the background called name taken out with what is chained onto it (*GivensInCode*
        ``taken``)."""
        givens = self._givens(name)
        if givens is not None:
            givens.taken(place, kept)
        return self._lines

    def _givens(self, name: str) -> Optional[GivensInCode]:
        found = self._background(name)
        return GivensInCode(self._lines, found, self._span.writing) if found is not None else None

    def _background_written(self, background: "Background") -> List[str]:
        """background as a block of its kind writes it, with no indent."""
        writing = self._span.writing
        return writing.scenario_background_lines(background, "") if self._is_scenario else _outdented(writing.story_background_lines(background))

    def _background(self, name: str) -> Optional[Tuple[int, int]]:
        """The first and last line of the background called name: the one whose block or comment names it, else its only
        one, since a background its scenarios share is written as the scope each language names it by."""
        blocks = [(start, end, _scope_of(self._lines[start])) for start, end in self._span.parts if _BACKGROUND_BLOCK.match(self._lines[start])]
        blocks += [(at, self._comment_end(at), _BACKGROUND_COMMENT.match(line).group("name")) for at, line in enumerate(self._lines) if at > self._span.opening and _BACKGROUND_COMMENT.match(line)]
        called = [each for each in blocks if each[2] == name] or (blocks if len(blocks) == 1 else [])
        return called[0][:2] if called else None

    def _comment_end(self, at: int) -> int:
        while at + 1 < len(self._lines) and GIVEN_COMMENT.match(self._lines[at + 1]):
            at += 1
        return at

    @property
    def _inner(self) -> str:
        opening = self._lines[self._span.opening]
        return opening[: len(opening) - len(opening.lstrip())] + self._span.writing.language.indent

    @property
    def _first_inside(self) -> int:
        parts = self._span.parts
        return parts[0][0] if parts else self._span.opening + 1


def _scope_of(line: str) -> str:
    found = _BACKGROUND_BLOCK.match(line)
    return found.group("attribute") or found.group("called") or ""


def _outdented(lines: List[str]) -> List[str]:
    """lines with the indent of the first taken off each."""
    indent = len(lines[0]) - len(lines[0].lstrip()) if lines else 0
    return [line[indent:] for line in lines]
