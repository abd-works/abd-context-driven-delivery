"""BranchOwners - which work session, open or closed, each branch of the repository belongs to."""

from __future__ import annotations

import logging
import threading
from collections.abc import Iterable

logger = logging.getLogger(__name__)

# The separators the Claude desktop app writes between a ticket's name and the suffix it adds, as in
# claude/checkout-flow-cef4bc.
_SUFFIX_SEPARATORS = "-_"


class SessionClaims:
    """The sessions of one kind, open or closed: their names, and the sessions whose records name each branch as their
    own, by that branch."""

    def __init__(self, names: Iterable[str], claims: dict[str, list[str]]) -> None:
        self.names = set(names)
        self._claims = {branch: list(sessions) for branch, sessions in claims.items()}

    def claiming(self, branch: str) -> list[str]:
        """The sessions whose records name branch as their own."""
        return list(self._claims.get(branch, []))


class BranchOwners:
    """*BranchOwners* says which work session a branch belongs to, open or closed. An open session comes before a closed
    one, since its work is going on: the open session whose record names the branch, else the one named as it, else
    the closed session whose record names it, else the closed one named as it, else the session whose name the part
    after the branch's last ``/`` starts with most fully, as the Claude desktop app names a branch
    claude/<name>-<suffix>, so claude/alpha-2-cef4bc is alpha-2's beside alpha, and a ticket called by a word of the
    suffix holds none of it. A branch two records of one kind name, or that holds two names alike, has no owner. Whose a
    branch holding the name of a session whose record nobody can read is cannot be told, so it has no owner either.
    Each answer withheld for a clash or an unreadable record is logged once for this reading of the records."""

    def __init__(self, open_sessions: SessionClaims, closed_sessions: SessionClaims, unreadable: dict[str, str]) -> None:
        self._open = open_sessions
        self._closed = closed_sessions
        # What could not be read of each session whose record nobody can read, by the session's name.
        self._unreadable = dict(unreadable)
        # The branches whose withheld answer was logged, and the lock the board's threads log under, so each is logged
        # once.
        self._logged: set[str] = set()
        self._logging = threading.Lock()

    def owner_of(self, branch: str) -> str | None:
        """The name of the session branch belongs to; none when it belongs to none, or cannot be told."""
        for sessions in (self._open, self._closed):
            claimed = sessions.claiming(branch)
            if len(claimed) > 1:
                self._log_once(branch, "No session is given branch %s, which the records of %s each name as their own.", branch, ", ".join(claimed))
                return None
            if claimed:
                return claimed[0]
            if branch in sessions.names:
                return branch
        return self._held_most_fully(branch)

    def _held_most_fully(self, branch: str) -> str | None:
        """The session whose name branch starts with most fully after its last ``/``: the one longest such name; none
        when it starts with none, with two of the same length, or with the name of a session nobody can read."""
        part = branch.rsplit("/", 1)[-1]
        unreadable = [name for name in self._unreadable if _starts_with_name(part, name)]
        if unreadable:
            self._log_once(branch, "No session is given branch %s while %s cannot be read.", branch, "; ".join(self._unreadable[name] for name in unreadable))
            return None
        held = [name for name in self._open.names | self._closed.names if _starts_with_name(part, name)]
        if not held:
            return None
        longest = max(len(name) for name in held)
        named = [name for name in held if len(name) == longest]
        return named[0] if len(named) == 1 else None

    def _log_once(self, branch: str, message: str, *values: object) -> None:
        with self._logging:
            if branch in self._logged:
                return
            self._logged.add(branch)
        logger.warning(message, *values)


def _starts_with_name(part: str, name: str) -> bool:
    """Whether part is name, or name followed by a suffix the desktop app adds."""
    return part == name or (part.startswith(name) and part[len(name)] in _SUFFIX_SEPARATORS)
