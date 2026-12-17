"""EditHeld. Whether a file's text holds what an edit changed in it, whoever wrote it there: the one check a file that
waits for an edit is held to, by graph.discard with a format and by the try of a file changed outside the session (card
7f62f1f11f3e, GitHub #275), held tight since a wrong "held" ends a wait without anybody being told (card 48021480a0cb)."""

from __future__ import annotations

import difflib
import re
from collections import Counter

from harness.graph.edit_in_log import plain_text

_WORD = re.compile(r"\w+")
# The body a code adapter writes for an operation nobody has written yet, which a person replaces with the real one.
_STUB_BODY = re.compile(r"^(raise NotImplementedError(\(.*\))?|pass|\.\.\.|throw new Error\(.*not implemented.*\);?)$", re.IGNORECASE)


class EditHeld:
    """What one edit changed in one file, from before to after (None where the file is not there), held against a text
    somebody else may have written. The text holds the edit when it has every line the edit put in, but a stub body,
    as many times as the edit left it, and none of the lines it took out more times than the edit left them; and, for
    every change, the lines the edit kept beside it, but stubs, which place the change in the file: a hand edit that
    changed those lines conflicts with the edit, and is told as a conflict, whatever words it reuses. A line with words is held by
    a line of the text with those words next to each other in that order, since a person writing the edit's lines by
    hand writes them their own way, such as a comment after a signature or a body in place of the stub; a line with no
    words, such as a lone brace, is held only whole. An edit that put in nothing but a stub has nothing to prove, so it
    is never taken as held."""

    def __init__(self, before: str | None, after: str | None) -> None:
        self._after_is_there = after is not None
        was_lines, then_lines = self._lines_in_order(before), self._lines_in_order(after)
        was, self._then = Counter(was_lines), Counter(then_lines)
        self._put_in = [line for line in (self._then - was) if not _STUB_BODY.match(line)]
        self._taken_out = [line for line in (was - self._then)]
        self._kept_beside = self._kept_beside_changes(was_lines, then_lines)

    def is_in(self, now: str | None) -> bool:
        """Whether now, a file's text, None for a file that is not there, holds the edit."""
        if now is None or not self._after_is_there:
            return now is None and not self._after_is_there
        if not self._put_in and not self._taken_out:
            return False
        lines = self._lines_in_order(now)
        held = Counter(lines)
        proved = [*self._put_in, *self._kept_beside]
        return all(self._times_held(line, lines) >= self._then[line] for line in proved) and all(held[line] <= self._then[line] for line in self._taken_out)

    def _times_held(self, line: str, lines: list[str]) -> int:
        """How many of lines hold line: whole for one with no words, else by its words next to each other in order."""
        words = _WORD.findall(line)
        if not words:
            return lines.count(line)
        return sum(1 for each in lines if _holds_run(_WORD.findall(each), words))

    def _kept_beside_changes(self, was: list[str], then: list[str]) -> list[str]:
        """The lines the edit kept just before and just after each run of lines it changed, but stubs, which place the
        change in the file."""
        beside: list[str] = []
        for kind, _, _, start, end in difflib.SequenceMatcher(None, was, then, autojunk=False).get_opcodes():
            if kind != "equal":
                beside.extend(then[index] for index in (start - 1, end) if 0 <= index < len(then) and not _STUB_BODY.match(then[index]))
        return list(dict.fromkeys(beside))

    def _lines_in_order(self, text: str | None) -> list[str]:
        """Each line of text that is not blank, its ends trimmed, in order."""
        return [line for line in map(str.strip, plain_text(text or "").split("\n")) if line]


def _holds_run(words: list[str], run: list[str]) -> bool:
    """Whether words has run, next to each other in order."""
    return any(words[start:start + len(run)] == run for start in range(len(words) - len(run) + 1))
