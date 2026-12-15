"""CommentBackground. A Background a story test says in comments, as Python story tests wrote a scenario's own before the
givens of one ran: ``# background: background``, then ``# background-step: Given | a Clerk`` for each given."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Tuple

from cdd_guidance.practices.stories.model.givens_in_code import GivenInCode, comment_givens
from cdd_guidance.practices.stories.model.story_test_blocks import inside_long_texts

_SAID = re.compile(r"^\s*(?:#|//)\s*background:\s*(?P<name>.*?)\s*$")


@dataclass
class CommentBackground:
    """*CommentBackground* is read as a call's background is: where it stands, its name and its givens."""

    start: int
    end: int
    scope: str
    givens: List[GivenInCode]
    is_comment: bool = True

    @property
    def inner(self) -> Tuple[int, int]:
        return self.end, self.end

    @classmethod
    def said_in(cls, text: str, comment_mark: str) -> List["CommentBackground"]:
        """Each one the comments of text say, a story test or a block of one whose comments open with comment_mark."""
        lines, found, at = text.split("\n"), [], 0
        for line, is_text in zip(lines, inside_long_texts(lines, comment_mark)):
            named = None if is_text else _SAID.match(line)
            after = at + len(line) + 1
            if named is not None:
                givens = comment_givens(text, after)
                found.append(cls(at, givens[-1].end if givens else at + len(line), named.group("name"), givens))
            at = after
        return found
