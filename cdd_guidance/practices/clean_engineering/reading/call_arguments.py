"""The arguments an operation's body hands each call it makes by name, read from its text: what two facts across files
compare, the values a class builds another from and the parameters an operation hands on."""

from __future__ import annotations

import re
from functools import lru_cache

from cdd_guidance.practices.clean_engineering.reading.near_copies import KEPT_BODIES
from cdd_guidance.practices.source_code import BracketStructure, split_top_level


class CallArguments:
    """<<Value Object>> The body of one operation, read for the calls it makes."""

    def __init__(self, body: str) -> None:
        self._body = body

    def of(self, callee: str) -> list[list[str]]:
        """Each call of callee the body makes, as its arguments in order, each as written: `Map("north", **places)`
        gives ``["\\"north\\"", "**places"]``. A call of a name that only ends in callee, such as `make_map(` for `map`,
        is not one."""
        return [list(arguments) for arguments in _kept_calls(self._body, callee)]


@lru_cache(maxsize=KEPT_BODIES)
def _kept_calls(body: str, callee: str) -> tuple[tuple[str, ...], ...]:
    """The calls of callee body makes, as ``_calls_in`` reads them, kept by the body's text and callee from one check to
    the next: a refresh compares the calls of every body of the practice again, and read each again to do it (#187)."""
    return tuple(tuple(arguments) for arguments in _calls_in(body, callee))


def _calls_in(body: str, callee: str) -> list[list[str]]:
    """Each call of callee body makes, as its arguments in order, each as written."""
    calls: list[list[str]] = []
    for found in re.finditer(rf"(?<![\w$]){re.escape(callee)}\s*\(", body):
        opened = found.end() - 1
        closed = BracketStructure(body).closing_bracket(opened, "(", ")")
        if closed is not None:
            calls.append(split_top_level(body[opened + 1 : closed]))
    return calls
