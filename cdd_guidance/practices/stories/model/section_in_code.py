"""SectionInCode. What an edit writes on the lines of a story's or a scenario's block in a story test, in any language,
besides its name and its steps: the comment lines that describe a story, the line that carries the examples its scenarios
share, and a background, every other line as read."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import TYPE_CHECKING, Any, Dict, Iterator, List, Optional, Tuple

from cdd_guidance.practices.stories.model.givens_in_code import Edits, GivenInCode, GivensInCode, SaidGiven, comment_givens
from cdd_guidance.practices.stories.model.story_calls import CodeNotRead, StoryCall, code_alone, every_call, says_no_code, story_calls
from cdd_guidance.practices.stories.model.story_test_blocks import inside_long_texts
from cdd_guidance.practices.stories.model.story_test_left import StoryTestLeft
from cdd_guidance.practices.stories.model.story_writing import FRONT_MATTER_MARK, NOTES_MARK, story_description, story_notes_lines

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_map import Background, Step, Story
    from cdd_guidance.practices.stories.model.story_test_spans import SpanAsRead

# The comment line that names a story, and what it opens with, in any language's comment mark.
_STORY_SAID = re.compile(r"^(?P<lead>\s*(?:#|//|/?\*+)\s*)Story:")
# What each comment line that describes a story opens with after its comment mark.
_DESCRIBED = re.compile(rf"^(?:Actor:|Kind:|{re.escape(FRONT_MATTER_MARK)}(?:\s|$)|{re.escape(NOTES_MARK)}(?:\s|$))")
_SHARED_EXAMPLES = "background-examples:"
# A background a story test writes as comments, as Python story tests wrote a scenario's own before its givens ran.
_BACKGROUND_COMMENT = re.compile(r"^\s*(?:#|//)\s*background:\s*(?P<name>.*?)\s*$")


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
        self._span.given_up = [self._lines[at] for at in said]
        kept = [line for at, line in enumerate(self._lines) if at not in said]
        return [*kept[:named + 1], *story_description(story, lead), *story_notes_lines(story, lead), *kept[named + 1:]]

    def _shared_examples_written(self, rows: Dict[str, Any]) -> List[str]:
        """The line that carries the examples its scenarios share written anew with rows, else put in on a comment line
        of its own just above the line that opens its block, as a story test written from its scenarios file carries
        them."""
        written = f"{_SHARED_EXAMPLES} {json.dumps(rows, ensure_ascii=False)}"
        at = next((at for at in range(self._span.opening) if _SHARED_EXAMPLES in self._lines[at]), None)
        if at is not None:
            self._span.given_up = [self._lines[at]]
            self._lines[at] = f"{self._lines[at].split(_SHARED_EXAMPLES, 1)[0]}{written}"
            return self._lines
        opening = self._lines[self._span.opening]
        indent = opening[: len(opening) - len(opening.lstrip())]
        self._lines.insert(self._span.opening, f"{indent}{self._span.writing.language.line_comment} {written}")
        return self._lines

    def _background_put(self, background: "Background") -> List[str]:
        """background put in first in its block; a block whose Backgrounds already say its givens is left."""
        words = [step.text for step in _every_given(background)]
        if words and all(any(self._givens_of(each).shared_with([said]) for each in self._backgrounds) for said in words):
            return self._lines
        writing = self._span.writing
        inner = self._inner
        written = self._background_written(background)
        at = self._first_inside
        parted = [""] if not self._is_scenario and writing.scenario_gap and at < len(self._lines) and self._lines[at].strip() else []
        return [*self._lines[:at], *(f"{inner}{line}" if line else line for line in written), *parted, *self._lines[at:]]

    def _background_taken(self, name: str, givens: List[SaidGiven]) -> List[str]:
        """The background called name, which said givens, taken out: its givens and what opens and closes it, in each
        block that says some of them, as a story whose ``all`` and ``each`` the scenarios file says as one, the
        scenarios written in it kept one level further out. One that writes a given nobody said, or code that is no
        given, is left and told (*StoryTestLeft*); a block that writes none of it has nothing to take out."""
        words = [given.words for given in givens]
        if not self._backgrounds:
            return self._lines
        going = [each for each in self._backgrounds if self._givens_of(each).shared_with(words)] or [self._background(name, words)]
        strange = next((told for each in going if words and (told := self._givens_of(each).unknown(words)) is not None), None)
        if strange is not None:
            raise strange
        return self._without(going)

    def _without(self, going: List["StoryCall | _CommentBackground"]) -> List[str]:
        """The block without the backgrounds going, the scenarios written in each kept one level further out; left and
        told (*StoryTestLeft*) when one holds code that is no given and no scenario stands in it."""
        edits = Edits(self._text)
        for each in going:
            if each.is_comment:
                edits.write(self._line_start(each.start), self._last_line_of(each), "")
                continue
            left = self._left_inside(each)
            if not left.strip():
                last = self._last_line_of(each)
                while self._text[last:self._line_end(last)].strip() == "" and last < len(self._text):
                    last = min(self._line_end(last) + 1, len(self._text))
                edits.write(self._line_start(each.start), last, "" if self._holds_more_than(going) or each is not going[-1] else self._empty_block)
                continue
            if not any(call.verb == "scenario" for call in each.inside):
                line = next(at for at, line in enumerate(left.split("\n")) if line.strip())
                raise StoryTestLeft("is in the Background taken out and is no given of it: take the Background out there yourself, or keep it, then call graph.synch", line + 1, self._lines[line].strip())
            for given in self._givens_in(each):
                edits.take_out(*self._given_lines(given))
            self._unwrap(each, edits)
        return self._edited(edits)

    def _given_said(self, name: str, given: SaidGiven, text: str, others: List[str]) -> List[str]:
        """text written as the words of given, of the background called name, whose others say others."""
        return self._edited(self._givens_of(self._background_saying([given.words, text], name, others)).said(given, text))

    def _given_put(self, name: str, background: "Background", onto: Optional[SaidGiven], others: List[str]) -> List[str]:
        """The last given of background put in the background called name, whose others say others (*GivensInCode*
        ``put``): in the block that says the one it goes after."""
        found = self._background_saying([onto.words] if onto is not None else others[-1:], name, others)
        written = _said_in_comments(background, self._span.writing.language) if found.is_comment else self._background_written(background)
        return self._edited(self._givens_of(found).put(written, onto))

    def code_taken(self, operation: str, arguments: Dict[str, Any]) -> List[Tuple[int, str]]:
        """Each line operation, which takes a background or a given of one out, would take with it beside its calls and
        the lines that close them: the code a person wrote there, with the number of each, counted from the block's
        first line; none when the block would be left as it is."""
        before = list(self._lines)
        try:
            left = self.made(operation, arguments)
        except StoryTestLeft:
            return []
        stripped = ([line.strip() for line in before], [line.strip() for line in left])
        taken = [at for tag, start, end, _, _ in SequenceMatcher(None, *stripped, autojunk=False).get_opcodes() if tag != "equal" for at in range(start, end)]
        return [(at, before[at]) for at in taken if not says_no_code(before[at])]

    def _given_taken(self, name: str, given: SaidGiven, chained: List[str], kept: List[str]) -> List[str]:
        """given, of the background called name, which still says kept, taken out with chained, what is chained onto it
        (*GivensInCode* ``taken``), its block with it when that says no other; nothing when no block writes any but
        those kept."""
        if not self._backgrounds or all(self._givens_of(each).holds_none_of(kept) for each in self._backgrounds):
            return self._lines
        found = self._background_saying([given.words], name, [*chained, *kept])
        edits = self._givens_of(found).taken(given, chained)
        is_whole = all(edits.covers(each.start) for each in self._givens_in(found))
        return self._without([found]) if is_whole else self._edited(edits)

    def _background_saying(self, words: List[str], name: str, others: List[str]) -> "StoryCall | _CommentBackground":
        """The background whose own givens say the first of words that any says, else the one called name, whose others
        say others (``_background``)."""
        for said in words:
            saying = [each for each in self._backgrounds if self._givens_of(each).shared_with([said])]
            if saying:
                return max(saying, key=lambda each: (self._givens_of(each).shared_with(others), each.scope == name))
        return self._background(name, [*words, *others])

    def _givens_of(self, background: "StoryCall | _CommentBackground") -> GivensInCode:
        line = self._text[self._line_start(background.start):background.start + 1]
        indent = line[: len(line) - len(line.lstrip())] + self._span.writing.language.indent
        return GivensInCode(self._text, self._givens_in(background), (background.inner[0], indent), self._span.writing)

    def _givens_in(self, background: "StoryCall | _CommentBackground") -> List[GivenInCode]:
        """The givens background writes itself, none of a scenario in it."""
        return background.givens if background.is_comment else [GivenInCode.of_call(call) for call in background.inside if call.is_given]

    def _background(self, name: str, words: List[str]) -> "StoryCall | _CommentBackground":
        """The background called name, whose givens say words: of those its block writes itself, the one that says most
        of them, called by its name when two say as many; else the one called so, or the only one when it says nothing
        of its own. None of them is told (*StoryTestLeft*)."""
        ranked = sorted(self._backgrounds, key=lambda each: (self._givens_of(each).shared_with(words), each.scope == name), reverse=True)
        found = ranked[0] if ranked else None
        if found is not None and (self._givens_of(found).shared_with(words) or found.scope == name or (len(ranked) == 1 and self._says_nothing(found))):
            return found
        raise StoryTestLeft(f"it writes no Background that says {' or '.join(repr(each) for each in words[:2]) or name}: write the edit there, then call graph.synch")

    def _says_nothing(self, background: "StoryCall | _CommentBackground") -> bool:
        """Whether background writes no given whose words can be read."""
        return all(given.said is None for given in self._givens_in(background))

    @property
    def _backgrounds(self) -> List["StoryCall | _CommentBackground"]:
        """The backgrounds its block writes itself: in a story's, none a scenario in it starts from; in a scenario's,
        those its comments say too, as Python story tests wrote a scenario's own."""
        calls = self._calls
        opened = next((call for call in every_call(calls) if call.verb == ("scenario" if self._is_scenario else "story")), None)
        found = list(_backgrounds_in(opened)) if opened is not None else []
        return [*found, *(self._said_in_comments if self._is_scenario else [])]

    @property
    def _calls(self) -> List[StoryCall]:
        try:
            return story_calls(self._text, self._span.writing.language.line_comment == "#")
        except CodeNotRead as error:
            raise StoryTestLeft(f"it does not read as code ({error}), so its Background cannot be told from its scenarios: mend it, then call graph.synch") from error

    @property
    def _said_in_comments(self) -> List["_CommentBackground"]:
        found, at = [], 0
        goes_on = inside_long_texts(self._lines, self._span.writing.language.line_comment)
        for line, is_text in zip(self._lines, goes_on):
            named = None if is_text else _BACKGROUND_COMMENT.match(line)
            after = at + len(line) + 1
            if named is not None:
                givens = comment_givens(self._text, after)
                found.append(_CommentBackground(at, givens[-1].end if givens else at + len(line), named.group("name"), givens))
            at = after
        return found

    def _left_inside(self, background: StoryCall) -> str:
        """The block's text with everything but the code written in background beside its givens made a space."""
        language = self._span.writing.language.line_comment
        code = re.sub(r"(?m)^\s*#[^\n]*$", lambda line: " " * len(line.group()), self._text) if language == "#" else code_alone(self._text)
        start, end = background.inner
        kept = [(given.start, given.end) for given in self._givens_in(background)]
        return "".join(each if each == "\n" or (start <= at < end and each != ";" and not any(first <= at < last for first, last in kept)) else " " for at, each in enumerate(code))

    def _given_lines(self, given: GivenInCode) -> Tuple[int, int]:
        """The lines given is written on and the blank lines after them."""
        last = self._line_end(given.end) + 1
        while last < len(self._text) and not self._text[last:self._line_end(last)].strip():
            last = self._line_end(last) + 1
        return self._line_start(given.start), min(last, len(self._text))

    def _unwrap(self, background: StoryCall, edits: Edits) -> None:
        """Have edits take out the lines that open and close background and write what is left in it as far in as
        background was, a line that goes on with a text opened above it left where it stands."""
        edits.write(self._line_start(background.start), background.inner[0] if self._is_line_start(background.inner[0]) else self._line_end(background.inner[0]) + 1, "")
        closing = background.inner[1]
        if closing < background.end:
            edits.write(self._line_start(closing), self._last_line_of(background), "")
        opened = self._text[self._line_start(background.start):].split("\n", 1)[0]
        outer = len(opened) - len(opened.lstrip())
        held = self._text[background.inner[0]:].lstrip("\n").split("\n", 1)[0]
        off = len(held) - len(held.lstrip()) - outer
        at = 0
        for line, goes_on in zip(self._lines, inside_long_texts(self._lines, self._span.writing.language.line_comment)):
            if background.inner[0] <= at < closing and not goes_on and line[:off].isspace() and not edits.covers(at):
                edits.write(at, at + off, "")
            at += len(line) + 1

    def _holds_more_than(self, backgrounds: List[StoryCall]) -> bool:
        """Whether the block backgrounds stand in writes anything else, so it stays code once they are gone."""
        return len(self._span.parts) > len(backgrounds) or not getattr(self._span.writing, "empty_block", None)

    @property
    def _empty_block(self) -> str:
        return "".join(f"{self._inner}{line}\n" for line in self._span.writing.empty_block)

    def _edited(self, edits: Edits) -> List[str]:
        self._span.given_up = edits.given_up
        left = edits.text.split("\n")
        while len(left) > 1 and not left[-1].strip() and self._lines[-1].strip():
            left.pop()
        return left

    def _background_written(self, background: "Background") -> List[str]:
        """background as a block of its kind writes it, with no indent."""
        writing = self._span.writing
        return writing.scenario_background_lines(background, "") if self._is_scenario else _outdented(writing.story_background_lines(background))

    @property
    def _text(self) -> str:
        return "\n".join(self._lines)

    def _last_line_of(self, background: "StoryCall | _CommentBackground") -> int:
        """Just after the last line background is written on."""
        return min(self._line_end(background.end) + 1, len(self._text))

    def _is_line_start(self, at: int) -> bool:
        return at == self._line_start(at)

    def _line_start(self, at: int) -> int:
        return self._text.rfind("\n", 0, at) + 1

    def _line_end(self, at: int) -> int:
        end = self._text.find("\n", at)
        return end if end >= 0 else len(self._text)

    @property
    def _inner(self) -> str:
        opening = self._lines[self._span.opening]
        return opening[: len(opening) - len(opening.lstrip())] + self._span.writing.language.indent

    @property
    def _first_inside(self) -> int:
        parts = self._span.parts
        return parts[0][0] if parts else self._span.opening + 1


@dataclass
class _CommentBackground:
    """A background a story test says in comments, read as a call's is: where it stands, its name and its givens."""

    start: int
    end: int
    scope: str
    givens: List[GivenInCode]
    is_comment: bool = True

    @property
    def inner(self) -> Tuple[int, int]:
        return self.end, self.end


def _backgrounds_in(call: StoryCall) -> Iterator[StoryCall]:
    """The backgrounds call writes itself, none of a scenario in it."""
    for held in call.inside:
        if held.verb == "background":
            yield held
        elif held.verb != "scenario":
            yield from _backgrounds_in(held)


def _every_given(background: "Background") -> Iterator["Step"]:
    for step in background.steps:
        yield step
        yield from step.ands


def _said_in_comments(background: "Background", language: Any) -> List[str]:
    """background as the comment lines of a story test that writes it so say it."""
    return [language.comment(f"background: {background.name}"), *(language.comment(f"background-step: {step.keyword} | {step.text}") for step in _every_given(background))]


def _outdented(lines: List[str]) -> List[str]:
    """lines with the indent of the first taken off each."""
    indent = len(lines[0]) - len(lines[0].lstrip()) if lines else 0
    return [line[indent:] for line in lines]
