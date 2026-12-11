"""The arguments an operation's body hands each call it makes by name, read from its text: what two facts across files
compare, the values a class builds another from and the parameters an operation hands on."""

from __future__ import annotations

import re

from cdd_guidance.practices.clean_engineering.reading.kept_reads import KeptReads
from cdd_guidance.practices.source_code import BracketStructure, split_top_level


class CallArguments:
    """<<Value Object>> The body of one operation, read for the calls it makes."""

    def __init__(self, body: str) -> None:
        self._body = body

    def of(self, callee: str) -> list[list[str]]:
        """Each call of callee the body makes, as its arguments in order, each as written: `Map("north", **places)`
        gives ``["\\"north\\"", "**places"]``. A call of a name that only ends in callee, such as `make_map(` for `map`,
        is not one."""
        return [list(arguments) for arguments in _KEPT_CALLS(self._body, callee)]


def _calls_in(body: str, callee: str) -> tuple[tuple[str, ...], ...]:
    """Each call of callee body makes, as its arguments in order, each as written."""
    calls: list[tuple[str, ...]] = []
    for found in re.finditer(rf"(?<![\w$]){re.escape(callee)}\s*\(", body):
        opened = found.end() - 1
        closed = BracketStructure(body).closing_bracket(opened, "(", ")")
        if closed is not None:
            calls.append(tuple(split_top_level(body[opened + 1 : closed])))
    return tuple(calls)


# The calls of each callee each body makes, kept by the body's text and the callee: a refresh compares the calls of every
# body of the practice again (#187).
_KEPT_CALLS: KeptReads[tuple[tuple[str, ...], ...]] = KeptReads(_calls_in)
