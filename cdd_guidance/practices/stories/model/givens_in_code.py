"""GivensInCode. The givens of one Background on the lines of a story test, in any language: one said anew, put in or
taken out, with the code people wrote for every other given kept."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, List, Optional, Sequence, Tuple

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_writing import StoryWriting

# A given a story test writes as a comment, as Python writes those of a scenario's own background.
GIVEN_COMMENT = re.compile(r"^(?P<lead>\s*(?:#|//)\s*background-step:\s*(?P<verb>Given|And|But)\s*\|\s*)(?P<text>.*)$")
# A given of a background's block: its call up to its words, which may stand on a line below, and its words in their
# quotes; no words for one that names them, such as ``given(STOCKED, ...)``.
_GIVEN_CALL = re.compile(r"(?P<lead>[^\S\n]*(?:with\s+)?(?:(?P<verb>given|and_|but_)|(?:\}?\)?)(?P<chained>\.)(?:and|but))\(\s*)(?P<words>(?P<quote>['\"`])(?:\\.|(?!(?P=quote)).)*(?P=quote))?")
# How many lines a call takes at most up to the one its words stand on.
_LINES_TO_WORDS = 3


class GivensInCode:
    """*GivensInCode* are the givens written on lines, those of a story's or a scenario's block, on those one Background
    is written on, from the first to the last of written_on. A given is found by its place: the given of its own it is or is chained
    onto, counted from 1, and its place in that one's chain, 0 for the given itself."""

    def __init__(self, lines: List[str], written_on: Tuple[int, int], writing: "StoryWriting") -> None:
        first, last = written_on
        self._lines = lines
        self._writing = writing
        self._first = first
        # The line a brace language closes the background's block on holds no given.
        self._end = last if lines[first].lstrip().startswith("background(") else last + 1

    def said(self, at: int, text: str) -> bool:
        """Write text as the words of the at-th given, counted from 0 as they are written; none when it writes no such
        given. False when that one writes no words but names them."""
        found = self._openings
        if at >= len(found):
            return True
        opening = found[at]
        comment, call = GIVEN_COMMENT.match(self._lines[opening]), self._call_at(opening)
        if comment is not None:
            self._lines[opening] = f"{comment.group('lead')}{text}"
            return True
        if call is None or call.group("words") is None:
            return False
        on = opening + call.group("lead").count("\n")
        before = call.group("lead").rpartition("\n")[2]
        self._lines[on] = f"{before}{self._writing.quoted(text)}{self._lines[on][len(before) + len(call.group('words')):]}"
        return True

    def _call_at(self, at: int) -> "Optional[re.Match]":
        """The call that opens on the line at at, as the lines up to its words write it."""
        return _GIVEN_CALL.match("\n".join(self._lines[at:at + _LINES_TO_WORDS]))

    def put(self, written: Sequence[str], chained_onto: int) -> bool:
        """Put in the last given of written, the lines a background of one given, or of one and a line chained onto it,
        is written as: after the others, or, for a line chained onto a given, after that given's chain, the last one's
        when chained_onto is 0. False when no such given is written."""
        new = GivensInCode(list(written), (0, len(written) - 1), self._writing)
        chains, openings = self._chains, new._openings
        if not chains or chained_onto > len(chains):
            return False
        is_chained = len(openings) > 1
        after = chains[chained_onto - 1] if is_chained else chains[-1]
        at = self._end_after(after[-1])
        outdent, indent = _indent(new._lines[openings[0]]), _indent(self._lines[after[0]])
        lines = [f"{indent}{line[len(outdent):]}" if line.strip() else line for line in new._lines[openings[-1]:new._end]]
        opened = _GIVEN_CALL.match(lines[0])
        if is_chained and opened and opened.group("chained"):
            self._lines[at - 1] = self._lines[at - 1].rstrip().removesuffix(";")
        self._lines[at:at] = lines
        self._end += len(lines)
        return True

    def taken(self, place: Tuple[int, int], kept: Sequence[str]) -> None:
        """Take out the given at place, with what is chained onto it; nothing when none is written there, or what
        is says the words of one of kept, the others the background still has, as when a person took it out already."""
        (given, chained), chains = place, self._chains
        if given > len(chains) or chained >= len(chains[given - 1]):
            return
        at = chains[given - 1][chained]
        if self._words_at(at) in kept:
            return
        if chained:
            self._chained_taken(at)
        else:
            del self._lines[at:self._end_after(chains[given - 1][-1])]

    def _chained_taken(self, at: int) -> None:
        """Take out the line chained onto a given that opens at at. One that opens on the line that closes the one before
        it, ``}).and(``, leaves its own closing line to close that one."""
        end = self._end_after(at)
        if self._lines[at].lstrip().startswith("}"):
            closes = end if end < self._end and self._lines[end].lstrip().startswith("}") else end - 1
            del self._lines[at:closes]
            return
        closing = self._lines[end - 1].rstrip()
        del self._lines[at:end]
        if closing.endswith(";") and closing.lstrip()[:1] in ("}", ")"):
            self._lines[at - 1] = f"{self._lines[at - 1].rstrip()};"

    @property
    def _openings(self) -> List[int]:
        """The line each given opens on, those chained onto another among them."""
        return [at for at in range(self._first, self._end) if self._call_at(at) or GIVEN_COMMENT.match(self._lines[at])]

    @property
    def _chains(self) -> List[List[int]]:
        """The line each given of its own opens on, with those of the lines chained onto it."""
        chains: List[List[int]] = []
        for at in self._openings:
            found = GIVEN_COMMENT.match(self._lines[at]) or self._call_at(at)
            if (found.group("verb") or "").lower() == "given" or not chains:
                chains.append([at])
            else:
                chains[-1].append(at)
        return chains

    def _end_after(self, opening: int) -> int:
        """The line just after the last one of the given that opens at opening, the blank lines after it left out."""
        end = next((at for at in self._openings if at > opening), self._end)
        while end > opening + 1 and not self._lines[end - 1].strip():
            end -= 1
        return end

    def _words_at(self, opening: int) -> str:
        comment: Optional[re.Match] = GIVEN_COMMENT.match(self._lines[opening])
        if comment is not None:
            return comment.group("text").strip()
        words = self._call_at(opening).group("words") or "''"
        return re.sub(r"\\(.)", r"\1", words[1:-1])


def _indent(line: str) -> str:
    return line[: len(line) - len(line.lstrip())]
