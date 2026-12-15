"""What an edit of a domain block must leave of a code file a person wrote: a file its language still reads, with every
word of theirs but those the edit takes out (cards 73f62b9364a9 and 593fe059c14b)."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable

from cdd_guidance.practices.clean_engineering.model.typescript.typescript_imports import code_of
from cdd_guidance.practices.source_code import split_top_level

_WORD = re.compile(r"[\w$]+")
# The words a language writes round a member and its constructor, which go and come with them.
_OF_THE_LANGUAGE = frozenset("self this pass def constructor __init__ None void private protected public readonly return raise throw new Error NotImplementedError".split())
# What may stand before the name on the line that declares or sets a member.
_BEFORE_A_NAME = r"^\s*(?:(?:public|protected|private|readonly|declare|self\s*\.|this\s*\.)\s*)*"
_COMMENT = re.compile(r"\s*(?:#|//|/\*|\*|@)")
_PAIRS = {")": "(", "]": "[", "}": "{"}


class CodeNotKept(ValueError):
    """An edit would leave a code file its language cannot read, or take out something a person wrote there that it does
    not change. Nothing is written; the refusal names the file and what it is."""


class CodeKept:
    """*CodeKept* is the code file at file, by its path from the project, as lines, before an edit writes it."""

    def __init__(self, file: str, lines: list[str]) -> None:
        self._file = file
        self._lines = [line.rstrip("\r\n") for line in lines]

    def check(self, after: list[str], taken: Iterable[str] | None = None) -> None:
        """Refuse an edit that leaves the file as after (*CodeNotKept*): when the language read it before and does not
        now, or when a word is gone that is none of taken, the names the edit takes out and the types it changes, and
        stands on no line that only declares or sets one of them. With taken none, as where a whole class is taken out
        or moved, words are not looked at."""
        written = [line.rstrip("\r\n") for line in after]
        why = self._unread(written)
        if why and not self._unread(self._lines):
            raise CodeNotKept(f"this edit is refused: it would leave {self._file} so that its language cannot read it ({why}), so nothing is written; make the change there by hand, then make this edit again")
        gone = self._gone(written, set(taken)) if taken is not None else []
        if gone:
            raise CodeNotKept(f"this edit is refused: it would take {', '.join(f'`{each}`' for each in gone)} out of {self._file}, which it is not to change, so nothing is written; make the change there by hand, then make this edit again")

    def _unread(self, lines: list[str]) -> str:
        """Why the language cannot read lines; empty when it can. A script's is read by its brackets alone."""
        if self._file.endswith(".py"):
            try:
                compile("\n".join(lines) + "\n", self._file, "exec", dont_inherit=True)
            except (SyntaxError, ValueError) as error:
                return str(error)
            return ""
        open_now: list[str] = []
        for mark in re.findall(r"[()\[\]{}]", code_of(lines)):
            if mark not in _PAIRS:
                open_now.append(mark)
            elif not open_now or open_now.pop() != _PAIRS[mark]:
                return f"a `{mark}` closes nothing"
        return f"a `{open_now[-1]}` is never closed" if open_now else ""

    def _gone(self, after: list[str], taken: set[str]) -> list[str]:
        """Each word the edit takes out that it is not to, in the order the file wrote them."""
        fewer = Counter(_words(self._lines)) - Counter(_words(after))
        unasked = [each for each in fewer if each not in taken and each not in _OF_THE_LANGUAGE]
        if not unasked:
            return []
        fewer -= Counter(_words(self._declaring(taken)))
        return [each for each in unasked if fewer[each] > 0]

    def _declaring(self, taken: set[str]) -> list[str]:
        """Each line that declares or sets one of taken and nothing beside it, with the comments and marks over it, and
        the marks a parameter of that name wears on its line, such as `@valid()`."""
        names = "|".join(re.escape(each) for each in sorted(taken, key=len, reverse=True))
        if not names:
            return []
        declares = re.compile(rf"{_BEFORE_A_NAME}(?:{names})\s*[?!]?\s*(?:[:=,;]|$)")
        marked = re.compile(rf"(?:@[\w$.]+(?:\([^()]*\))?\s*)+(?=(?:{names})(?![\w$]))")
        found = [each.group() for line in self._lines if not declares.match(line) for each in marked.finditer(line)]
        for at, line in enumerate(self._lines):
            if not declares.match(line) or len(split_top_level(re.sub(r"\s*(?:#|//).*", "", line).strip().rstrip(",;"))) > 1:
                continue
            found.append(line)
            above = at - 1
            while above >= 0 and _COMMENT.match(self._lines[above]):
                found.append(self._lines[above])
                above -= 1
        return found


def _words(lines: Iterable[str]) -> list[str]:
    return [word for line in lines for word in _WORD.findall(line)]
