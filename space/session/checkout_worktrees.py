"""CheckoutWorktrees - the linked worktrees and branches of the repository a checkout's sessions work in, listed once and
read again after a moment."""

from __future__ import annotations

import time
from pathlib import Path
from typing import TYPE_CHECKING

from space.session.session_checkout import names_ticket

if TYPE_CHECKING:
    from space.session.sessions import Sessions

# How long one listing of the worktrees, or of the branches, answers before it is read again.
_LISTING_SECONDS = 2.0
# The worktrees before they were listed.
_NOT_LISTED: tuple[float, dict[str, Path], frozenset[Path]] = (0.0, {}, frozenset())


class CheckoutWorktrees:
    """The linked worktrees beside the main clone, each by the branch it has out, and the repository's branch names, as
    git lists them: each listed once and read again after a moment, since every session placed on a board read asks,
    and the one owner of that rule. The branch names are listed only when asked for, since a closed session finds its
    worktree from the worktrees alone. A path in another checkout of the repository is moved into a session's own."""

    def __init__(self, sessions: Sessions) -> None:
        self._sessions = sessions
        # When the worktrees were last listed, each linked worktree by its branch, and their folders resolved once for
        # the listing, since every session placed asks whether its recorded folder is one of them.
        self._listing: tuple[float, dict[str, Path], frozenset[Path]] = _NOT_LISTED
        # When the branches were last listed, and their names.
        self._branch_listing: tuple[float, list[str]] = (0.0, [])

    def of_branch_named(self, name: str) -> Path | None:
        """The linked worktree of the branch called exactly name, as git lists them now; none when no linked worktree
        has it."""
        return self._read()[1].get(name)

    def of_branch(self, name: str) -> Path | None:
        """The linked worktree of the branch called name, else of the one branch whose name holds name as a whole word,
        as git lists them now; none when no linked worktree has either."""
        listed = self._read()[1]
        if name in listed:
            return listed[name]
        matches = [folder for branch, folder in listed.items() if names_ticket(branch, name)]
        return matches[0] if len(matches) == 1 else None

    def has(self, folder: Path) -> bool:
        """Whether folder is a linked worktree of this repository, as git lists them now: a folder a session's record
        names can be another repository's checkout, such as the one a clone's committed session.json names."""
        return Path(folder).resolve() in self._resolved_worktrees()

    def branch_names(self) -> list[str]:
        """Every local branch of the repository, by name."""
        listing = self._branch_listing
        if listing[0] and time.monotonic() - listing[0] < _LISTING_SECONDS:
            return listing[1]
        try:
            branches = [branch.name for branch in self._sessions.repo.main_clone.branches]
        except (RuntimeError, OSError):  # a folder in no repository has no branches
            branches = []
        self._branch_listing = (time.monotonic(), branches)
        return branches

    def forget(self) -> None:
        """List again at the next ask: a worktree or branch was just made or removed here."""
        self._listing = _NOT_LISTED
        self._branch_listing = (0.0, [])

    def in_checkout(self, checkout: Path, path: Path | str) -> Path:
        """path, resolved, moved into checkout when it lies in another checkout of this repository, its main clone or
        another worktree, at the same place from that checkout's top: ``<main>/harness/.context`` becomes
        ``<checkout>/harness/.context``. A path outside every checkout is kept as it is."""
        resolved = Path(path).resolve()
        if resolved.is_relative_to(checkout):
            return resolved
        others = [self._sessions.repo.main_clone.root.resolve(), self._sessions.root.resolve(), *self._read()[1].values()]
        holding = [other for other in others if other != checkout and resolved.is_relative_to(other)]
        if not holding:
            return resolved
        top = max(holding, key=lambda other: len(other.parts))
        return (checkout / resolved.relative_to(top)).resolve()

    def _resolved_worktrees(self) -> frozenset[Path]:
        """The linked worktrees' folders, resolved, as git lists them now."""
        return self._read()[2]

    def _read(self) -> tuple[float, dict[str, Path], frozenset[Path]]:
        """The worktrees as git lists them now: when they were listed, each linked worktree by its branch, and their
        folders resolved. Each ask answers from the one listing it read, since a forget on another thread empties the
        listing kept while an ask is reading it."""
        listing = self._listing
        if listing[0] and time.monotonic() - listing[0] < _LISTING_SECONDS:
            return listing
        try:
            checkouts = self._sessions.repo.main_clone.worktrees.by_branch
        except (RuntimeError, OSError):  # a folder in no repository has no worktrees
            checkouts = {}
        worktrees = {branch.name: checkout.root for branch, checkout in checkouts.items() if not checkout.is_main_clone}
        listing = (time.monotonic(), worktrees, frozenset(folder.resolve() for folder in worktrees.values()))
        self._listing = listing
        return listing
