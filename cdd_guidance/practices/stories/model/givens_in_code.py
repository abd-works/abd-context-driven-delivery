"""GivensInCode. The givens of one Background in a story test, in any language: one said anew, put in or taken out, with
the code people wrote for every other given, and for every scenario beside them, kept."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import TYPE_CHECKING, List, NamedTuple, Optional, Sequence, Tuple

from cdd_guidance.practices.stories.model.story_calls import StoryCall, story_calls
from cdd_guidance.practices.stories.model.story_test_left import StoryTestLeft

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_writing import StoryWriting

# A given a story test writes as a comment, as Python story tests wrote those of a scenario's own background.
GIVEN_COMMENT = re.compile(r"^(?P<lead>\s*(?:#|//)\s*background-step:\s*(?P<verb>Given|And|But)\s*\|\s*)(?P<text>.*)$")
_THEN_SYNCH = "then call graph.synch"


class SaidGiven(NamedTuple):
    """One given of a Background as the scenarios file said it before an edit: its words, the given of its own it is or is
    chained onto, counted from 1, and its place in that one's chain, 0 for the given itself."""

    words: str
    place: Tuple[int, int] = (0, 0)


@dataclass(frozen=True)
class GivenInCode:
    """One given as the story test writes it: the text it stands on, its verb, what it says, none when it names its words
    or writes them in pieces, and where its words stand."""

    start: int
    end: int
    verb: str
    said: Optional[str]
    words: Optional[Tuple[int, int]]
    is_comment: bool = False

    @classmethod
    def of_call(cls, call: StoryCall) -> "GivenInCode":
        return cls(call.start, call.end, call.verb, call.said, call.words)


class Edits:
    """*Edits* are the changes one edit makes of a text: each a stretch of it and what is written there instead."""

    def __init__(self, text: str) -> None:
        self._text = text
        self._made: List[Tuple[int, int, str]] = []

    def write(self, start: int, end: int, written: str) -> None:
        self._made.append((start, end, written))

    def take_out(self, start: int, end: int) -> None:
        """Take out the stretch from start to end, with any stretch taken out already that it shares text with: the line
        that closes a given and opens the one chained onto it, as in ``}).and("the till is open", () => {``, is a line
        of both."""
        shared = [made for made in self._made if not made[2] and made[0] < end and start < made[1]]
        self._made = [made for made in self._made if made not in shared]
        self.write(min([start, *(first for first, _, _ in shared)]), max([end, *(last for _, last, _ in shared)]), "")

    @property
    def text(self) -> str:
        """The text as the edits leave it."""
        text = self._text
        for start, end, written in sorted(self._made, reverse=True):
            text = text[:start] + written + text[end:]
        return text

    def covers(self, at: int) -> bool:
        """Whether an edit made takes what stands at at out."""
        return any(start <= at < end for start, end, _ in self._made)

    @property
    def given_up(self) -> List[str]:
        """Each line an edit takes out or writes anew, as it was: the only ones the text may lose."""
        starts = [found.start() for found in re.finditer(r"^", self._text, re.MULTILINE)]
        ends = [*(start - 1 for start in starts[1:]), len(self._text)]
        return [self._text[start:end] for start, end in zip(starts, ends) if any(self._changes(start, end, *made) for made in self._made)]

    def _changes(self, start: int, end: int, first: int, last: int, written: str) -> bool:
        """Whether the edit of first to last changes the line from start to end: takes some of it out, or writes in it."""
        if first < last:
            return first <= end and start < last and bool(self._text[max(start, first):min(end, last)].strip())
        return start < first <= end and not written.startswith("\n")


class GivensInCode:
    """*GivensInCode* are the givens of one Background in text, a story's or a scenario's block of a story test, those
    its scenarios write left out. A given is found by the words the scenarios file said it with, its place deciding only
    between two that say the same; one that is not there leaves the text as it was and is told (*StoryTestLeft*)."""

    def __init__(self, text: str, givens: List[GivenInCode], inner: Tuple[int, str], writing: "StoryWriting") -> None:
        self._text = text
        self._givens = givens
        # Where the first given goes when the Background writes none, and how far in.
        self._inner = inner
        self._writing = writing

    def said(self, given: SaidGiven, text: str) -> Edits:
        """text written as the words of given; nothing when the story test already says it."""
        edits = Edits(self._text)
        if not self._alike(given.words) and self._alike(text):
            return edits
        found = self._found(given, f"write '{text}' there")
        start, end = found.words
        edits.write(start, end, text if found.is_comment else self._writing.quoted(text))
        return edits

    def put(self, written: Sequence[str], onto: Optional[SaidGiven]) -> Edits:
        """The last given of written, the lines a Background of one given, or of one and a line chained onto it, is
        written as, put in after the others; chained onto onto, after that one's chain, when it is given."""
        edits = Edits(self._text)
        new = "\n".join(written)
        added = _givens_of(new, self._writing)
        is_chained = onto is not None
        if not self._givens:
            if is_chained:
                raise self._missing(onto, "write it there with the line chained onto it")
            at, indent = self._inner
            own = "\n".join(_outdented(_lines_of(new, added[-1], self._writing), indent))
            edits.write(at, at, f"{own}\n" if at == self._line_start(at) else f"\n{own}")
            return edits
        chain = self._chain_of(self._found(onto, "write the line chained onto it there")) if is_chained else self._chains[-1]
        outdent, indent = _indent_at(new, added[0].start), _indent_at(self._text, chain[0].start)
        lines = [f"{indent}{line[len(outdent):]}" if line.strip() else line for line in _lines_of(new, added[-1], self._writing)]
        end = chain[-1].end
        if is_chained and not chain[-1].is_comment and self._text[end:end + 1] == ";":
            edits.write(end, end + 1, "")
        at = self._line_end(self._statement_end(chain[-1]))
        at = self._statement_end(chain[-1]) if self._text[self._statement_end(chain[-1]):at].strip() else at
        edits.write(at, at, "\n" + "\n".join(lines))
        return edits

    def taken(self, given: SaidGiven, chained: Sequence[str]) -> Edits:
        """given taken out with what is chained onto it, chained as the scenarios file said it; refused when
        the story test chains a line onto it that the scenarios file never said."""
        found = self._found(given, "take it out there")
        edits = Edits(self._text)
        if found.verb != "given":
            self._chained_taken(found, edits)
            return edits
        chain = self._chain_of(found)
        known = [_plain(words) for words in chained]
        for each in chain[1:]:
            if each.said is None or _plain(each.said) not in known:
                raise self._told(each, f"is chained onto '{given.words}', which was taken out, and the scenarios file never said it: take both out there, or keep them")
        edits.write(*self._stretch(chain[0].start, self._statement_end(chain[-1])), "")
        return edits

    def holds_none_of(self, words: Sequence[str]) -> bool:
        """Whether each given written is one of words, two alike counted as two, so one beside them was taken out
        already."""
        return all(given.said is not None for given in self._givens) and not Counter(_plain(given.said) for given in self._givens) - Counter(_plain(each) for each in words)

    def unknown(self, words: Sequence[str]) -> Optional[StoryTestLeft]:
        """What tells the first given written that none of words says; none when each is one of them."""
        known = [_plain(each) for each in words]
        strange = next((given for given in self._givens if given.said is None or _plain(given.said) not in known), None)
        return None if strange is None else self._told(strange, "is a given of the Background taken out that the scenarios file never said: take the Background out there yourself, or keep it")

    def shared_with(self, words: Sequence[str]) -> int:
        """How many of words its givens say."""
        return sum(1 for each in words if self._alike(each))

    def _alike(self, words: str) -> List[GivenInCode]:
        return [given for given in self._givens if given.said is not None and _plain(given.said) == _plain(words)]

    def _found(self, given: SaidGiven, asked: str) -> GivenInCode:
        alike = self._alike(given.words)
        if not alike:
            raise self._missing(given, asked)
        return min(alike, key=lambda each: self._far(each, given.place))

    def _far(self, given: GivenInCode, place: Tuple[int, int]) -> Tuple[int, int]:
        top, chain = next((top, chain) for top, chain in enumerate(self._chains, start=1) if given in chain)
        return abs(top - place[0]), abs(chain.index(given) - place[1])

    def _missing(self, given: SaidGiven, asked: str) -> StoryTestLeft:
        """What tells that no given says given's words: the line of the one in its place when that one names its words or
        writes them in pieces, where they can be written by hand."""
        top, chained = given.place
        chain = self._chains[top - 1] if 0 < top <= len(self._chains) else []
        there = chain[chained] if chained < len(chain) else None
        if there is not None and there.said is None:
            return self._told(there, f"names the words of the given or writes them in pieces, where the scenarios file said '{given.words}': {asked} in one piece")
        return StoryTestLeft(f"its Background writes no given that says '{given.words}': {asked}, {_THEN_SYNCH}")

    def _told(self, given: GivenInCode, reason: str) -> StoryTestLeft:
        line = self._text.count("\n", 0, given.start)
        return StoryTestLeft(f"{reason}, {_THEN_SYNCH}", line + 1, self._text.split("\n")[line].strip())

    @property
    def _chains(self) -> List[List[GivenInCode]]:
        """Each given of its own with those chained onto it."""
        chains: List[List[GivenInCode]] = []
        for given in self._givens:
            if given.verb == "given" or not chains:
                chains.append([given])
            else:
                chains[-1].append(given)
        return chains

    def _chain_of(self, given: GivenInCode) -> List[GivenInCode]:
        return next(chain for chain in self._chains if given in chain)

    def _chained_taken(self, given: GivenInCode, edits: Edits) -> None:
        """A line chained onto a given taken out. In a brace language the call before it is left closing the statement as
        the call taken out closed it, and what a person wrote between them stays."""
        before = self._chain_of(given)
        before = before[before.index(given) - 1]
        after = self._text[given.end:given.end + 1]
        if given.is_comment or not self._text[given.start] == ".":
            edits.write(*self._stretch(given.start, given.end), "")
        elif after == ";" and self._text[self._line_start(given.start):given.start].strip() == "":
            edits.write(before.end, before.end, ";")
            edits.write(*self._stretch(given.start, self._statement_end(given)), "")
        elif after in (";", ".") or self._text[self._line_start(given.start):given.start].strip():
            edits.write(given.start, given.end, "")
        else:
            edits.write(*self._stretch(given.start, self._statement_end(given)), "")

    def _statement_end(self, given: GivenInCode) -> int:
        """Where the statement given ends closes, its semicolon and a comment after it on the line among it."""
        rest = self._text[given.end:self._line_end(given.end)]
        closed = re.match(r"\s*;?(?:\s*(?://.*|/\*.*\*/\s*))?$", rest) or re.match(r"\s*;", rest)
        return given.end + (len(closed.group().rstrip()) if closed is not None else 0)

    def _stretch(self, start: int, end: int) -> Tuple[int, int]:
        """start to end, as whole lines when nothing else stands on them."""
        first, last = self._line_start(start), self._line_end(end)
        if self._text[first:start].strip() or self._text[end:last].strip():
            return start, end
        return first, min(last + 1, len(self._text))

    def _line_start(self, at: int) -> int:
        return self._text.rfind("\n", 0, at) + 1

    def _line_end(self, at: int) -> int:
        end = self._text.find("\n", at)
        return end if end >= 0 else len(self._text)


def comment_givens(text: str, start: int) -> List[GivenInCode]:
    """The givens the comment lines of text say from the line that begins at start on."""
    found = []
    while start <= len(text):
        end = text.find("\n", start)
        end = end if end >= 0 else len(text)
        said = GIVEN_COMMENT.match(text[start:end])
        if said is None:
            break
        found.append(GivenInCode(start, end, said.group("verb").lower(), said.group("text").strip(), (start + said.start("text"), end), True))
        start = end + 1
    return found


def _givens_of(written: str, writing: "StoryWriting") -> List[GivenInCode]:
    """The givens of written, a Background as its writing writes it alone, with no indentation."""
    said = comment_givens(written, written.find("\n") + 1)
    return said or [GivenInCode.of_call(call) for call in story_calls(written, writing.language.line_comment == "#")[0].inside if call.is_given]


def _lines_of(written: str, given: GivenInCode, writing: "StoryWriting") -> List[str]:
    """The whole lines written writes given on, what closes its statement among them."""
    start = written.rfind("\n", 0, given.start) + 1
    end = written.find("\n", given.end)
    return written[start:end if end >= 0 else len(written)].split("\n")


def _outdented(lines: List[str], indent: str = "") -> List[str]:
    """lines with the indent of the first taken off each and indent put in its place."""
    off = len(lines[0]) - len(lines[0].lstrip())
    return [f"{indent}{line[off:]}" if line.strip() else line for line in lines]


def _indent_at(text: str, at: int) -> str:
    line = text[text.rfind("\n", 0, at) + 1:].split("\n", 1)[0]
    return line[: len(line) - len(line.lstrip())]


def _plain(words: str) -> str:
    """words as one file says them and another may mark them, their spaces as one."""
    return re.sub(r"\s+", " ", re.sub(r"\+\+|\*\*|`", "", words)).strip()
