"""IdentityComment. The identity a line of code carries for the node it opens, such as a story test's scenario, as a
trailing comment in the language's own comment (``# id:sc-4k2p9x`` in Python, ``// id:sc-4k2p9x`` in TypeScript): the
code counterpart of a markdown line's ``IdentityMark``, so a scenario written in markdown and in code is known as one."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, List

from harness.markdown.identity_mark import IDENTITY_SHAPE

if TYPE_CHECKING:
    from cdd_guidance.practices.source_code.code_body import CodeLanguage

_COMMENTED = re.compile(rf"(?:#|//)\s*id:({IDENTITY_SHAPE})\s*$")


class IdentityComment:
    """The lines a node's opening is written on, with or without the identity comment at the end of one."""

    def __init__(self, lines: List[str]) -> None:
        self._lines = lines

    @property
    def identity(self) -> str:
        """The identity the lines name; empty when none carries one."""
        found = (_COMMENTED.search(line.rstrip()) for line in self._lines)
        return next((match.group(1) for match in found if match), "")

    def on(self, identity: str, language: CodeLanguage) -> List[str]:
        """The lines with identity commented at the end of the first, in language's comment; as they are for none."""
        if not identity or not self._lines:
            return list(self._lines)
        return [f"{self._lines[0]}  {language.comment(f'id:{identity}')}", *self._lines[1:]]
