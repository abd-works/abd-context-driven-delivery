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
    for opened in _opened_calls(body, callee):
        closed = BracketStructure(body).closing_bracket(opened, "(", ")")
        if closed is not None:
            calls.append(tuple(split_top_level(body[opened + 1 : closed])))
    return tuple(calls)


def _opened_calls(body: str, callee: str) -> tuple[int, ...]:
    """Where each call of callee body makes opens its arguments: for a callee that is a name, from the calls of every
    name the body makes, found once for each body; a repository's operations call some eight thousand names, and making a
    pattern for each took most of a second of the first refresh after a start on this repository (card 2f5349326f11)."""
    if _NAME.fullmatch(callee):
        return _KEPT_CALL_SITES(body).get(callee, ())
    return tuple(found.end() - 1 for found in re.finditer(rf"(?<![\w$]){re.escape(callee)}\s*\(", body))


def _call_sites(body: str) -> dict[str, tuple[int, ...]]:
    """Each name body calls, with where each of its calls opens its arguments, in order."""
    sites: dict[str, list[int]] = {}
    for found in _NAMED_CALL.finditer(body):
        sites.setdefault(found.group(1), []).append(found.end() - 1)
    return {name: tuple(opened) for name, opened in sites.items()}


# A name, as a callee is written when it is one, and a call of any name, which a call of one name is found among.
_NAME = re.compile(r"[\w$]+")
_NAMED_CALL = re.compile(r"(?<![\w$])([\w$]+)\s*\(")
# The calls of every name each body makes, kept by the body's text.
_KEPT_CALL_SITES: KeptReads[dict[str, tuple[int, ...]]] = KeptReads(_call_sites)


# The calls of each callee each body makes, kept by the body's text and the callee: a refresh compares the calls of every
# body of the practice again (#187).
_KEPT_CALLS: KeptReads[tuple[tuple[str, ...], ...]] = KeptReads(_calls_in)
