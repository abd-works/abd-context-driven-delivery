"""BranchOwners - which work session, open or closed, each branch of the repository belongs to."""

from __future__ import annotations

import logging
import threading
from collections.abc import Iterable
from pathlib import Path

logger = logging.getLogger(__name__)

# The separators the Claude desktop app writes between a ticket's name and the suffix it adds, as in
# claude/checkout-flow-cef4bc.
_SUFFIX_SEPARATORS = "-_"


class SessionClaims:
    """The sessions of one kind, open or closed: their names, the sessions whose records name each branch as their own,
    by that branch, and the worktree folder each record names, by the session."""

    def __init__(self, names: Iterable[str], claims: dict[str, list[str]], worktrees: dict[str, str] | None = None) -> None:
        self.names = set(names)
        self._claims = {branch: list(sessions) for branch, sessions in claims.items()}
        self._worktrees = dict(worktrees or {})

    def claiming_worktree(self, folder: Path) -> list[str]:
        """The sessions whose records name the worktree at folder, resolved, as their own."""
        return [name for name, recorded in self._worktrees.items() if Path(recorded).resolve() == folder]

    def claiming(self, branch: str) -> list[str]:
        """The sessions whose records name branch as their own."""
        return list(self._claims.get(branch, []))

    def clashes(self) -> dict[str, list[str]]:
        """Each branch more than one of these sessions' records name, with those sessions."""
        return {branch: list(sessions) for branch, sessions in self._claims.items() if len(sessions) > 1}


class WithheldBranches:
    """*WithheldBranches* are the branches given to no session, each with its cause, such as two records naming it or a
    record nobody can read, and the one log of them: each branch is logged once for each cause while that cause stands,
    and again only once the cause has gone and come back, since the board asks whose each branch is every few seconds
    and a warning each time would bury every other line of the server's log. Kept by the sessions' listing for as long
    as the process runs; the board's threads share it."""

    def __init__(self) -> None:
        # Each branch logged, with the cause it was logged for.
        self._logged: set[tuple[str, str]] = set()
        self._lock = threading.Lock()

    def standing(self, causes: set[str]) -> None:
        """Let go of each branch logged for a cause no longer among causes, so it is logged again if the cause comes
        back."""
        with self._lock:
            self._logged = {logged for logged in self._logged if logged[1] in causes}

    def withheld(self, branch: str, cause: str, message: str, *values: object) -> None:
        """Log that branch is given to no session for cause, unless it was logged for that cause while it stood."""
        with self._lock:
            if (branch, cause) in self._logged:
                return
            self._logged.add((branch, cause))
        logger.warning(message, *values)


class BranchOwners:
    """*BranchOwners* says which work session a branch belongs to, open or closed. An open session comes before a closed
    one at every step, since its work is going on: the open session whose record names the branch, else the one named
    as it, else the closed session whose record names it, else the closed one named as it, else the open session whose
    name the part after the branch's last ``/`` starts with most fully, else the closed one, as the Claude desktop app
    names a branch claude/<name>-<suffix>, so claude/alpha-2-cef4bc is alpha-2's beside alpha, and a ticket called by a
    word of the suffix holds none of it. A branch two records of one kind name, or that holds two names of one kind
    alike, has no owner. A session whose record nobody can read may own a branch its name is the fullest name of, so a
    branch holding that name at least as fully as any other has no owner either. Each branch withheld is logged in
    withheld."""

    def __init__(self, open_sessions: SessionClaims, closed_sessions: SessionClaims, unreadable: dict[str, str], withheld: WithheldBranches) -> None:
        self._open = open_sessions
        self._closed = closed_sessions
        # What could not be read of each session whose record nobody can read, by the session's name.
        self._unreadable = dict(unreadable)
        self._withheld = withheld
        self._withheld.standing(self._causes())
        for branch, sessions in self.clashes().items():
            self._withheld.withheld(branch, _clash_cause(sessions), "No session is given branch %s, which the records of %s each name as their own.", branch, ", ".join(sessions))

    def owner_of(self, branch: str) -> str | None:
        """The name of the session branch belongs to; none when it belongs to none, or cannot be told."""
        for sessions in (self._open, self._closed):
            claimed = sessions.claiming(branch)
            if claimed:
                return claimed[0] if len(claimed) == 1 else None
            if branch in sessions.names:
                return branch
        return self._held_most_fully(branch)

    def owner_of_worktree(self, folder: Path) -> str | None:
        """The one open session whose record names the worktree at folder as its own; none when no open record or two
        name it. A worktree on no branch, as git leaves one while a rebase runs, is found by its folder."""
        claimed = self._open.claiming_worktree(Path(folder).resolve())
        return claimed[0] if len(claimed) == 1 else None

    def is_unowned(self, branch: str) -> bool:
        """Whether branch belongs to no session and could belong to none: no record names it, no session is named as
        it, and it holds no session's name, readable or not."""
        held = self._held_names(branch)
        return not any(sessions.claiming(branch) or branch in sessions.names for sessions in (self._open, self._closed)) and not any(held.values())

    def why_not(self, branch: str, name: str) -> str:
        """Why branch is not the session called name's; empty when it is."""
        owner = self.owner_of(branch)
        if owner == name:
            return ""
        for sessions in (self._open, self._closed):
            claimed = sessions.claiming(branch)
            if len(claimed) > 1:
                return f"the records of {', '.join(claimed)} each name {branch} as their own"
            if claimed:
                return f"{branch} is {claimed[0]}'s, whose record names it"
            if branch in sessions.names:
                return f"{branch} is the branch of {branch}, named as it"
        if owner is not None:
            return f"{branch} is {owner}'s, whose name it holds most fully"
        return f"whose {branch} is cannot be told"

    def clashes(self) -> dict[str, list[str]]:
        """Each branch two records of one kind name as their own, with the sessions whose records name it; a closed
        record never clashes with an open one, which comes first."""
        clashes = self._open.clashes()
        for branch, sessions in self._closed.clashes().items():
            if not self._open.claiming(branch):
                clashes[branch] = sessions
        return clashes

    def _held_most_fully(self, branch: str) -> str | None:
        """The open session whose name branch starts with most fully after its last ``/``, else the closed one; none
        when it starts with none, with two of the same length, or with the name of a session nobody can read as fully
        as with any other."""
        held = self._held_names(branch)
        fullest = max((len(name) for name in held["open"] + held["closed"]), default=0)
        unreadable = [name for name in held["unreadable"] if len(name) >= fullest]
        if unreadable:
            self._withheld.withheld(branch, _unreadable_cause(unreadable[0]), "No session is given branch %s, since the record of %s cannot be read: %s", branch, unreadable[0], self._unreadable[unreadable[0]])
            return None
        names = held["open"] or held["closed"]
        if not names:
            return None
        longest = max(len(name) for name in names)
        named = [name for name in names if len(name) == longest]
        return named[0] if len(named) == 1 else None

    def _held_names(self, branch: str) -> dict[str, list[str]]:
        """The names of the open, the closed and the unreadable sessions that the part after branch's last ``/``
        starts with."""
        part = branch.rsplit("/", 1)[-1]
        kinds = (("open", self._open.names), ("closed", self._closed.names), ("unreadable", self._unreadable))
        return {kind: [name for name in names if _starts_with_name(part, name)] for kind, names in kinds}

    def _causes(self) -> set[str]:
        return {_clash_cause(sessions) for sessions in self.clashes().values()} | {_unreadable_cause(name) for name in self._unreadable}


def _clash_cause(sessions: list[str]) -> str:
    return "clash of " + ", ".join(sessions)


def _unreadable_cause(name: str) -> str:
    return "unreadable " + name


def _starts_with_name(part: str, name: str) -> bool:
    """Whether part is name, or name followed by a suffix the desktop app adds."""
    return part == name or (part.startswith(name) and part[len(name)] in _SUFFIX_SEPARATORS)
