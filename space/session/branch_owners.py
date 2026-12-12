"""BranchOwners - which work session, open or closed, each branch of the repository belongs to."""

from __future__ import annotations

from collections.abc import Iterable

# The separators the Claude desktop app writes between a ticket's name and the suffix it adds, as in
# claude/checkout-flow-cef4bc.
_SUFFIX_SEPARATORS = "-_"


class BranchOwners:
    """*BranchOwners* says which work session a branch belongs to, open or closed: the session whose record names it as
    its own, else the session named as it, else the session whose name it starts with most fully after its last ``/``,
    as the Claude desktop app names a branch claude/<name>-<suffix>, so claude/alpha-2-cef4bc is alpha-2's beside alpha,
    and a ticket called by a word of the suffix holds none of it. A branch two records name, or two names held alike,
    has no owner. A session whose record nobody can read may name any branch as its own, so while one is unreadable a
    branch that only holds a name has no owner: guessing would let one ticket read and write another's work."""

    def __init__(self, names: Iterable[str], claims: dict[str, list[str]], unreadable: Iterable[str]) -> None:
        self._names = set(names)
        # The sessions whose records name each branch as their own, by that branch.
        self._claims = {branch: list(sessions) for branch, sessions in claims.items()}
        self._unreadable = set(unreadable)

    def owner_of(self, branch: str) -> str | None:
        """The name of the session branch belongs to; none when it belongs to none, or cannot be told."""
        claimed = self._claims.get(branch)
        if claimed:
            return claimed[0] if len(claimed) == 1 else None
        if branch in self._names:
            return branch
        if self._unreadable:
            return None
        return self.held_most_fully(branch)

    def clashes(self) -> dict[str, list[str]]:
        """Each branch more than one record names as its own, with the sessions whose records name it."""
        return {branch: list(sessions) for branch, sessions in self._claims.items() if len(sessions) > 1}

    def held_most_fully(self, branch: str) -> str | None:
        """The session whose name branch starts with most fully after its last ``/``: the one longest such name; none
        when it starts with none, or with two of the same length."""
        part = branch.rsplit("/", 1)[-1]
        held = [name for name in self._names if _starts_with_name(part, name)]
        if not held:
            return None
        longest = max(len(name) for name in held)
        named = [name for name in held if len(name) == longest]
        return named[0] if len(named) == 1 else None


def _starts_with_name(part: str, name: str) -> bool:
    """Whether part is name, or name followed by a suffix the desktop app adds."""
    return part == name or (part.startswith(name) and part[len(name)] in _SUFFIX_SEPARATORS)
