"""SessionCheckout - the one checkout a session works in: its own branch, the worktree that branch is open in, and the
chat a person assigned to it."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from space.repo.repo import Branch, Repo
from harness.process.answer_reads import HeldForAnswer

if TYPE_CHECKING:
    from space.session.session import Session

# The session that works on the whole repository, which has no branch or worktree of its own.
_MAIN = "main"


class SessionCheckout:
    """*SessionCheckout* is where one session works in git, and the one reader and writer of what its session.json
    records about it (``branch``, ``worktree``, ``chat``): its own branch, named as the session, else recorded, else the
    one other branch that belongs to it (*BranchOwners*); the linked worktree that branch is open in; the session's one project,
    which is that worktree when it has one, else the checkout whose sessions hold it; and the chat a person assigned to
    it. Made once with its session. Its own worktree, once found, is kept while its folder is there, its record names
    the same branch and worktree, and no worktree or branch was made or removed here, since every edit names its files
    from it; the rest is asked again each time, since git and the record change."""

    def __init__(self, session: Session) -> None:
        self._session = session
        # Its branch, found once for each answer that asks: every part of one answer works on the same Branch.
        self._branch = HeldForAnswer[Branch]()
        # Its own worktree once found, with what it was found under (*_worktree_found_under*).
        self._worktree_kept: tuple[tuple[int, bool, str, str], Repo] | None = None

    @property
    def _main_clone(self) -> Repo:
        """The repository's main clone, where every branch is read: the board and every session read the same branches,
        whichever checkout loaded them."""
        return self._session.sessions.repo.main_clone

    @property
    def _has_own_branch(self) -> bool:
        return bool(self._session.name) and self._session.name != _MAIN

    @property
    def branch(self) -> Branch:
        """The session's own branch, whether or not the repository has it yet: the recorded branch while the repository
        has it and it belongs to the session, never one another record names too, else the one named as the session
        while it belongs to the session, else the one other branch that belongs to it (*BranchOwners*). With several
        such branches, or none, the one named as the session comes back, which may not be there yet. It is found once
        for each answer that asks."""
        return self._branch.get(self._session.answer, self._found_branch)

    def _found_branch(self) -> Branch:
        repo = self._main_clone
        recorded = self._session.record.fields.branch
        if recorded and repo.branch_named(recorded).exists and self._owns(recorded):
            return repo.branch_named(recorded)
        named = repo.branch_named(self._session.name)
        if not self._has_own_branch or (named.exists and self._owns(named.name)):
            return named
        candidates = self.candidate_branches
        return candidates[0] if len(candidates) == 1 else named

    @property
    def candidate_branches(self) -> list[Branch]:
        """The branches that belong to this session without being named as it, such as the desktop app's
        claude/chat-ui-defects-cef4bc (*BranchOwners*): never one another session, open or closed, records or holds more
        fully, as alpha-2 and claude/alpha-2-cef4bc are alpha-2's, never alpha's."""
        if not self._has_own_branch:
            return []
        owned = [branch for branch in self._session.sessions.worktrees.branch_names() if self._owns(branch)]
        return [self._main_clone.branch_named(branch) for branch in owned]

    @property
    def branch_refused(self) -> str:
        """Why the session may not act on the branch it would work on, such as the branch named as it that another
        session's record names, so its close and its opening are refused rather than committing, pushing, merging or
        deleting another session's work; empty while that branch is its own, or the repository does not have it. A
        record naming another session's branch refuses nothing while the session has a branch of its own, since its
        opening records that branch."""
        if not self._has_own_branch:
            return ""
        name = self._session.name
        branch = self.branch
        reason = self._session.sessions.listing.branch_owners().why_not(branch.name, name) if branch.exists else ""
        return f"{name} has no branch of its own: {reason}" if reason else ""

    @property
    def worktree_astray(self) -> str:
        """What the session's own worktree has out while it is not the session's own branch: another branch, with its
        commits not on the default branch, or none, as while a rebase runs; empty while it has its own branch out, or
        the session has no worktree of its own. A close then would commit, merge or delete beside that work."""
        own = self.own_worktree if self._has_own_branch else None
        if own is None:
            return ""
        held = self._session.sessions.worktrees.branch_at(own.root)
        if held is None or held == self.branch.name:
            return ""
        if not held:
            return f"its worktree {own.root} is on no branch, as while a rebase runs; finish or abort it there, then try again"
        commits = self._main_clone.branch_named(held).commits_not_on_default()
        work = f", with commits not on {self._main_clone.default_branch.name}: {'; '.join(commits)}" if commits else ""
        return f"its worktree {own.root} has {held} checked out, not its own branch {self.branch.name}{work}; check out {self.branch.name} there, then try again"

    def _keeps(self, branch: str) -> bool:
        """Whether the session keeps the worktree it recorded while that worktree has branch out: its own, one nobody
        owns, such as one renamed, or none while its own branch is still there, as a rebase leaves it; a worktree on no
        branch whose branch is gone is only a folder in the way."""
        if not branch:
            recorded = self._session.record.fields.branch
            return self._main_clone.branch_named(recorded).exists if recorded else self.branch.exists
        return self._owns(branch) or self._session.sessions.listing.branch_owners().is_unowned(branch)

    def _owns(self, branch: str) -> bool:
        """Whether branch belongs to this session (*BranchOwners*), so the board and a chat in its worktree agree."""
        return self._session.sessions.listing.branch_owners().owner_of(branch) == self._session.name

    @property
    def own_worktree(self) -> Repo | None:
        """The linked worktree of the session's own, while the branch it has out belongs to the session alone
        (*BranchOwners*), so the board and a chat in the worktree agree whose it is: the one recorded while git lists it
        among this repository's worktrees, else the one its branch is checked out in; none for main, a closed session
        whose close removed its worktree, or a session with no worktree of its own, or whose branch another record names
        too. A recorded folder git does not list is another repository's checkout, such as the one a clone's committed
        session.json names, so the session never reads or writes its work there.

        A closed session keeps the worktree its close left, since deleting it is a step the person may leave unticked,
        and its log and handoffs are there; it finds that worktree from git's listing of worktrees alone, by the folder or
        the branch its record names, and never asks git for its branch: a board read places every session, most of them closed, and
        looking for each closed one's branch, long removed, held its overview for a third of its time (#208).

        Once found it is kept, and found again only after a worktree or branch is made or removed here, its record names
        another branch or worktree, or its folder is gone: every file another call writes begins an answer, and each
        edit of a batch names its files from here, so finding it for each answer read git's files and every session's
        record many times in each edit (card 7f9846c66401). None is never kept, so a worktree the desktop app makes for
        the session a moment before its chat's first call is found by that call."""
        if not self._has_own_branch:
            return None
        found_under = self._worktree_found_under
        kept = self._worktree_kept
        if kept is not None and kept[0] == found_under and kept[1].root.is_dir():
            return kept[1]
        worktree = self._found_worktree()
        self._worktree_kept = (found_under, worktree) if worktree is not None else None
        return worktree

    @property
    def _worktree_found_under(self) -> tuple[int, bool, str, str]:
        """What the session's own worktree is found from, beside git's listing: the times a worktree or branch was made
        or removed here, whether the session is closed, and the worktree and branch its record names."""
        fields = self._session.record.fields
        generation = self._session.sessions.worktrees.generation
        return generation, self._session.is_closed, str(fields.worktree or "").strip(), str(fields.branch or "")

    def _found_worktree(self) -> Repo | None:
        recorded = str(self._session.record.fields.worktree or "").strip()
        sessions = self._session.sessions
        if self._session.is_closed:
            folder = self._kept_worktree(recorded)
        elif recorded and sessions.worktrees.has(Path(recorded)) and self._keeps(sessions.worktrees.branch_at(Path(recorded)) or ""):
            folder = Path(recorded).resolve()
        elif self._owns(self.branch.name):
            folder = sessions.worktrees.of_branch_named(self.branch.name)
        else:
            folder = None
        return sessions.repo.worktrees.repository_at(folder) if folder is not None else None

    def _kept_worktree(self, recorded: str) -> Path | None:
        """The worktree a closed session's close left on disk: the recorded one while git lists it, else the one its
        recorded branch, by that exact name, is open in; none once its folder is gone. A branch that only holds the
        session's name, such as alpha-2 or claude/alpha-cef4bc beside a closed alpha, is another ticket's, open on its
        own worktree, so the closed session never takes it for its own."""
        worktrees = self._session.sessions.worktrees
        branch = str(self._session.record.fields.branch or "")
        if recorded and worktrees.has(Path(recorded)):
            folder = Path(recorded).resolve()
        else:
            folder = worktrees.of_branch_named(branch) if branch else None
        return folder if folder is not None and folder.is_dir() else None

    @property
    def repo(self) -> Repo:
        """The session's one project: its own worktree, else the checkout whose sessions hold it."""
        worktree = self.own_worktree
        return worktree if worktree is not None else self._session.sessions.repo

    @property
    def root(self) -> Path:
        """The top folder of the session's one project."""
        return self.repo.root

    @property
    def assigned_chat(self) -> str:
        """The id of the chat a person assigned to the session; empty while none is."""
        return str(self._session.record.fields.chat or "")

    def assign_chat(self, chat: str) -> None:
        """Make chat, a chat's id, the session's chat from now on; an empty chat gives it back to the chat named after
        it. The record is committed on main and pushed."""
        self._session.record.update(lambda fields: setattr(fields, "chat", chat), f"chat {chat}")

    def record_opened(self) -> None:
        """Record the branch and the worktree the session was opened in, as git has them now."""
        branch = self.branch.name
        worktree = self.own_worktree
        folder = str(worktree.root) if worktree is not None else ""

        def opened(fields) -> None:
            fields.branch = branch
            fields.worktree = folder

        self._session.record.update(opened, f"branch {branch}, worktree {folder}")
