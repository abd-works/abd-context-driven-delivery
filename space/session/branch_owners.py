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
    by that branch, the worktree folder each record names, by the session, the folder of each session whose record
    nobody can read, with what failed, and the file of each session's record, by the session."""

    def __init__(self, names: Iterable[str], claims: dict[str, list[str]], worktrees: dict[str, str] | None = None, unreadable: dict[Path, str] | None = None, records: dict[str, Path] | None = None) -> None:
        self.names = set(names)
        self.records = dict(records or {})
        self._claims = {branch: list(sessions) for branch, sessions in claims.items()}
        self._worktrees = dict(worktrees or {})
        self.unreadable = dict(unreadable or {})
        # The names of the sessions whose records were read.
        self.readable = self.names - {folder.name for folder in self.unreadable}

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

    def given(self, branch: str) -> None:
        """Let go of branch, now given to a session, so it is logged again if it is withheld again, for any cause."""
        if not any(logged[0] == branch for logged in self._logged):
            return
        with self._lock:
            self._logged = {logged for logged in self._logged if logged[0] != branch}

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
    word of the suffix holds none of it. A branch two records of one kind name is the one of them it is named for, or
    holds the name of most fully, so that ticket keeps it and opening the other records its own; else it has no owner,
    as has a branch that holds two names of one kind alike. A session whose record nobody can read may own a branch its name is the fullest name of, so a
    branch holding that name at least as fully as any name read has no owner either; a closed one only while the branch
    holds no open session's name, since an open one comes first. Each branch withheld is logged in withheld, once
    again each time it is given to a session and withheld again."""

    def __init__(self, open_sessions: SessionClaims, closed_sessions: SessionClaims, withheld: WithheldBranches) -> None:
        self._open = open_sessions
        self._closed = closed_sessions
        self._withheld = withheld
        self._withheld.standing(self._causes())
        for branch, sessions in self.clashes().items():
            self._withheld.withheld(branch, _clash_cause(sessions), "No session is given branch %s, which the records of %s each name as their own.", branch, ", ".join(sessions))

    def owner_of(self, branch: str) -> str | None:
        """The name of the session branch belongs to; none when it belongs to none, or cannot be told."""
        owner = self._owner_of(branch)
        if owner is not None:
            self._withheld.given(branch)
        return owner

    def _owner_of(self, branch: str) -> str | None:
        for sessions in (self._open, self._closed):
            claimed = sessions.claiming(branch)
            if claimed:
                return claimed[0] if len(claimed) == 1 else self._clash_winner(branch, claimed)
            if branch in sessions.names:
                return branch
        return self._held_most_fully(branch)

    def _clash_winner(self, branch: str, claimed: list[str]) -> str | None:
        """The one of the sessions in claimed, whose records all name branch, that branch is named for, or holds the name
        of most fully; none when it is none of them."""
        named = branch if branch in self._open.names or branch in self._closed.names else self._fullest_holder(branch)[0]
        return named if named in claimed else None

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
                records = " or ".join(f'set "branch" in {sessions.records.get(other, other)} to "{other}"' for other in claimed)
                return f"the records of {', '.join(claimed)} each name {branch} as their own; {records}"
            if claimed:
                record = sessions.records.get(claimed[0], claimed[0])
                return f'{branch} is {claimed[0]}\'s, whose record names it; set "branch" in {record} to "{claimed[0]}", or record another branch for {name}'
            if branch in sessions.names:
                return f"{branch} is the branch of {branch}, named as it"
        if owner is not None:
            return f"{branch} is {owner}'s, whose name it holds most fully"
        return f"whose {branch} is cannot be told"

    def clashes(self) -> dict[str, list[str]]:
        """Each branch two records of one kind name as their own and so left with no owner, with the sessions whose
        records name it; closed records never clash over a branch an open record names, or that is named as an open
        session, since an open one comes first."""
        clashes = {branch: sessions for branch, sessions in self._open.clashes().items() if self._clash_winner(branch, sessions) is None}
        for branch, sessions in self._closed.clashes().items():
            if not self._open.claiming(branch) and branch not in self._open.names and self._clash_winner(branch, sessions) is None:
                clashes[branch] = sessions
        return clashes

    def _held_most_fully(self, branch: str) -> str | None:
        """The open session whose name branch starts with most fully after its last ``/``, else the closed one; none
        when it starts with none, with two of the same length, or with the name of a session nobody can read as fully
        as with any name read; a closed one of those only while it starts with no open name read."""
        owner, unreadable = self._fullest_holder(branch)
        if unreadable is not None:
            failure = {**self._closed.unreadable, **self._open.unreadable}[unreadable]
            self._withheld.withheld(branch, _unreadable_cause(unreadable), "No session is given branch %s, since the record of %s cannot be read: %s", branch, unreadable, failure)
        return owner

    def _fullest_holder(self, branch: str) -> tuple[str | None, Path | None]:
        """The session whose name branch holds most fully, as _held_most_fully finds it, and the folder of the session
        whose record nobody can read that withholds it, if one does."""
        held = self._held_names(branch)
        fullest = max((len(name) for name in held["open"] + held["closed"]), default=0)
        suspects = [*held["open unreadable"], *([] if held["open"] else held["closed unreadable"])]
        unreadable = [folder for folder in suspects if len(folder.name) >= fullest]
        if unreadable:
            return None, unreadable[0]
        names = held["open"] or held["closed"]
        if not names:
            return None, None
        longest = max(len(name) for name in names)
        named = [name for name in names if len(name) == longest]
        return (named[0] if len(named) == 1 else None), None

    def _held_names(self, branch: str) -> dict[str, list]:
        """The names of the open and the closed sessions whose records were read, and the folders of the open and the
        closed sessions whose records nobody can read, that the part after branch's last ``/`` starts with."""
        part = branch.rsplit("/", 1)[-1]
        held: dict[str, list] = {kind: [name for name in names if _starts_with_name(part, name)] for kind, names in (("open", self._open.readable), ("closed", self._closed.readable))}
        for kind, sessions in (("open unreadable", self._open), ("closed unreadable", self._closed)):
            held[kind] = [folder for folder in sessions.unreadable if _starts_with_name(part, folder.name)]
        return held

    def _causes(self) -> set[str]:
        unreadable = [*self._open.unreadable, *self._closed.unreadable]
        return {_clash_cause(sessions) for sessions in self.clashes().values()} | {_unreadable_cause(folder) for folder in unreadable}


def _clash_cause(sessions: list[str]) -> str:
    return "clash of " + ", ".join(sessions)


def _unreadable_cause(folder: Path) -> str:
    return f"unreadable {folder}"


def _starts_with_name(part: str, name: str) -> bool:
    """Whether part is name, or name followed by a suffix the desktop app adds."""
    return part == name or (part.startswith(name) and part[len(name)] in _SUFFIX_SEPARATORS)
