"""EditHeld. Whether a file's text holds what an edit changed in it, whoever wrote it there: the one check a file that
waits for an edit is held to, by graph.discard with a format and by the try of a file changed outside the session (card
7f62f1f11f3e, GitHub #275)."""

from __future__ import annotations

import re
from collections import Counter

from harness.graph.edit_in_log import plain_text

_WORD = re.compile(r"\w+")
# The body a code adapter writes for an operation nobody has written yet, which a person replaces with the real one.
_STUB_BODY = re.compile(r"^(raise NotImplementedError(\(.*\))?|pass|\.\.\.|throw new Error\(.*not implemented.*\);?)$", re.IGNORECASE)


class EditHeld:
    """What one edit changed in one file, from before to after (None where the file is not there), held against a text
    somebody else may have written: the words of every line the edit put in, but a stub body, and not every line it took
    out back again. Words, not whole lines, since a person who writes the edit's lines by hand writes them their own way,
    such as two imports on one line or a body in place of the stub; and a line taken out may be written again elsewhere,
    such as a `return` another method ends with, so only all of them back undoes the edit."""

    def __init__(self, before: str | None, after: str | None) -> None:
        self._after_is_there = after is not None
        was, then = self._lines_of(before), self._lines_of(after)
        self._put_in = [line for line in (then - was) if not _STUB_BODY.match(line)]
        self._taken_out = {line: then[line] for line in (was - then)}

    def is_in(self, now: str | None) -> bool:
        """Whether now, a file's text, None for a file that is not there, holds the edit."""
        if now is None or not self._after_is_there:
            return now is None and not self._after_is_there
        lines = self._lines_of(now)
        words = {word for line in lines for word in _WORD.findall(line)}
        return all(set(_WORD.findall(line)) <= words for line in self._put_in) and not (self._taken_out and all(lines[line] > left for line, left in self._taken_out.items()))

    def _lines_of(self, text: str | None) -> Counter[str]:
        """How many times text has each line that is not blank, its ends trimmed."""
        return Counter(line for line in map(str.strip, plain_text(text or "").split("\n")) if line)
