"""CheckoutWorktrees - the linked worktrees and branches of the repository a checkout's sessions work in, listed once for
each answer, and the branches once a moment."""

from __future__ import annotations

import time
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from space.session.resolved_folders import RESOLVED_FOLDERS

if TYPE_CHECKING:
    from space.session.sessions import Sessions

# How long one listing of the worktrees, or of the branches, answers before it is read again.
_LISTING_SECONDS = 2.0
# How long one listing of the worktrees answers the answers begun after it, while git adds or removes none: every call,
# hook event and session write begins an answer, so listing for each would list on nearly every call.
_NEW_ANSWER_SECONDS = 0.25


class _Listing(NamedTuple):
    """One listing of the worktrees, and what it was listed for: the answer, the time, and when git last added or
    removed a worktree. Kept as one value, so a reader never pairs one listing with another's answer."""

    answer: int | None
    at: float
    changed: int | None
    worktrees: dict[str, Path]
    out: dict[Path, str]


# The worktrees before they were listed.
_NOT_LISTED = _Listing(None, 0.0, None, {}, {})


class CheckoutWorktrees:
    """The linked worktrees beside the main clone, each by the branch it has out, and the repository's branch names, as
    git lists them: each listed once and read again after a moment, since every session placed on a board read asks,
    and the one owner of that rule. The branch names are listed only when asked for, since a closed session finds its
    worktree from the worktrees alone. A path in another checkout of the repository is moved into a session's own."""

    def __init__(self, sessions: Sessions) -> None:
        self._sessions = sessions
        # When the worktrees were last listed, each linked worktree on a branch by that branch, and the branch each linked
        # worktree has out (empty on none) by its folder resolved once for the listing, since every session placed asks
        # whether its recorded folder is one.
        self._listing = _NOT_LISTED
        # The main clone's folder of linked worktrees, .git/worktrees, once the worktrees were listed.
        self._worktrees_folder: Path | None = None
        # When the branches were last listed, the answer they were listed for, and their names.
        self._branch_listing: tuple[float, int | None, list[str]] = (0.0, None, [])
        # How many times a worktree or branch was made or removed here (*forget*), so what was found from an earlier
        # listing, such as a session's own worktree, is found again after one.
        self.generation = 0

    def of_branch_named(self, name: str) -> Path | None:
        """The linked worktree of the branch called exactly name, as git lists them now; none when no linked worktree
        has it."""
        return self._read().worktrees.get(name)

    def has(self, folder: Path) -> bool:
        """Whether folder is a linked worktree of this repository, as git lists them now: a folder a session's record
        names can be another repository's checkout, such as the one a clone's committed session.json names."""
        return RESOLVED_FOLDERS.of(Path(folder)) in self._read().out

    def branch_at(self, folder: Path) -> str | None:
        """The branch the linked worktree at folder has out, as git lists them now; empty while it is on no branch, as
        while a rebase runs, and none when folder is no linked worktree of this repository."""
        return self._read().out.get(RESOLVED_FOLDERS.of(Path(folder)))

    def branch_names(self) -> list[str]:
        """Every local branch of the repository, by name, listed once for each answer: a branch the desktop app made
        for a chat a moment before the chat's first call is there for that call. A reader that begins no answer lists
        them again after two seconds."""
        at, listed_for, branches = self._branch_listing
        answer = self._sessions.answers.begun_here
        if at and time.monotonic() - at < _LISTING_SECONDS and (answer is None or answer == listed_for):
            return branches
        try:
            branches = [branch.name for branch in self._sessions.repo.main_clone.branches]
        except (RuntimeError, OSError):  # a folder in no repository has no branches
            branches = []
        self._branch_listing = (time.monotonic(), answer, branches)
        return branches

    def forget(self) -> None:
        """List again at the next ask: a worktree or branch was just made or removed here."""
        self._listing = _NOT_LISTED
        self._branch_listing = (0.0, None, [])
        self.generation += 1

    def in_checkout(self, checkout: Path, path: Path | str) -> Path:
        """path, resolved, moved into checkout when it lies in another checkout of this repository, its main clone or
        another worktree, at the same place from that checkout's top: ``<main>/harness/.context`` becomes
        ``<checkout>/harness/.context``. A path outside every checkout is kept as it is."""
        resolved = RESOLVED_FOLDERS.of(Path(path))
        if resolved.is_relative_to(checkout):
            return resolved
        others = [RESOLVED_FOLDERS.of(self._sessions.repo.main_clone.root), RESOLVED_FOLDERS.of(self._sessions.root), *self._read().worktrees.values()]
        holding = [other for other in others if other != checkout and resolved.is_relative_to(other)]
        if not holding:
            return resolved
        top = max(holding, key=lambda other: len(other.parts))
        return RESOLVED_FOLDERS.of(checkout / resolved.relative_to(top))

    def _read(self) -> _Listing:
        """The worktrees as git lists them now: each linked worktree on a branch by that branch, and the branch each
        linked worktree has out, empty for one on no branch, by its folder resolved. One answer, the one the asking
        call began, answers from one listing, so its cards agree while other calls begin answers of their own. A new
        answer lists again once a quarter of a second has passed or git has added or removed a worktree, so a worktree a
        person just made shows in the next answer, and one switched or detached a moment later; any listing is read
        again after two seconds, so a reader that begins no answer never keeps one for long. Each ask answers from the
        one listing it read, since a forget on another thread empties the listing kept while an ask is reading it."""
        listing = self._listing
        answer = self._sessions.answers.begun_here
        age = time.monotonic() - listing.at
        if listing.at and age < _LISTING_SECONDS:
            if answer is None or answer == listing.answer:
                return listing
            if age < _NEW_ANSWER_SECONDS and self._worktrees_changed() == listing.changed:
                return listing
        return self._listed(answer)

    def _listed(self, answer: int | None) -> _Listing:
        try:
            clone = self._sessions.repo.main_clone
            self._worktrees_folder = clone.root / ".git" / "worktrees"
            changed = self._worktrees_changed()
            out = {folder: branch for folder, branch in clone.worktrees.branches_out.items() if folder != clone.root}
        except (RuntimeError, OSError):  # a folder in no repository has no worktrees
            changed, out = None, {}
        worktrees = {branch: folder for folder, branch in out.items() if branch}
        listing = _Listing(answer, time.monotonic(), changed, worktrees, out)
        self._listing = listing
        return listing

    def _worktrees_changed(self) -> int | None:
        """When git last added or removed a linked worktree: the time its folder of worktrees, .git/worktrees in the
        main clone, last changed; none while it has none."""
        folder = self._worktrees_folder
        try:
            return folder.stat().st_mtime_ns if folder is not None else None
        except OSError:
            return None
