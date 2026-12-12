"""The linked worktrees of the repository a checkout's sessions work in, as git lists them (CheckoutWorktrees)."""
import shutil
import tempfile
from pathlib import Path
from unittest.mock import patch

from expects import equal, expect
from mamba import after, before, context, description, it

from space.repo.mock_repo import MockGit
from space.session.checkout_worktrees import CheckoutWorktrees
from space.session.sessions import Sessions
from space.session.spec_support.throwaway_project import ExampleHome


with description("the linked worktrees of a repository") as self:
    with before.each:
        self.home = ExampleHome()
        self.repo = Path(tempfile.mkdtemp()).resolve()
        self.held = MockGit(self.repo)
        self.held.make_clone()
        self.worktree = Path(tempfile.mkdtemp()).resolve() / "alpha"
        self.held.add_worktree("alpha", self.worktree)
        self.sessions = Sessions(self.repo)
        self.worktrees = self.sessions.worktrees

    with after.each:
        self.home.close()
        shutil.rmtree(self.worktree.parent, ignore_errors=True)
        shutil.rmtree(self.repo, ignore_errors=True)

    with it("should name a linked worktree as one of them"):
        expect(self.worktrees.has(self.worktree)).to(equal(True))

    # A person makes a worktree beside the board, and the board's next answer, a moment later, shows it.
    with context("made between two answers given within a moment"):
        with before.each:
            self.sessions.answers.begin()
            self.worktrees.has(self.worktree)
            self.second = self.worktree.parent / "gamma"
            self.held.add_worktree("gamma", self.second)
            self.sessions.answers.begin()

        with it("should name the new worktree in the second answer"):
            expect(self.worktrees.has(self.second)).to(equal(True))

    # A worktree made or removed on one thread forgets the listing while another thread is reading it: the reader
    # answers from the listing it read, never from the one emptied between its read and its answer.
    with context("that another call forgets just after they are listed"):
        with before.each:
            listed = CheckoutWorktrees._read

            def forgotten_once_listed(worktrees):
                answer = listed(worktrees)
                worktrees.forget()
                return answer

            self.patched = patch.object(CheckoutWorktrees, "_read", forgotten_once_listed)
            self.patched.start()

        with after.each:
            self.patched.stop()

        with it("should still name a linked worktree as one of them"):
            expect(self.worktrees.has(self.worktree)).to(equal(True))
