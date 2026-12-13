"""The linked worktrees of the repository a checkout's sessions work in, as git lists them (CheckoutWorktrees)."""
import shutil
import threading
from pathlib import Path
from unittest.mock import patch

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from space.repo.mock_repo import MockGit
from space.session import checkout_worktrees
from space.session.checkout_worktrees import CheckoutWorktrees
from space.session.sessions import Sessions
from space.session.spec_support.throwaway_project import ExampleHome
from space.session.spec_support.spec_folders import SPEC_FOLDERS


class Clock:
    """The time the listing reads, moved on by hand."""

    def __init__(self) -> None:
        self.now = 1000.0

    def monotonic(self) -> float:
        return self.now


def on_another_thread(work) -> None:
    """Run work on a thread of its own, as another call the server serves at the same time."""
    thread = threading.Thread(target=work)
    thread.start()
    thread.join()


with description("the linked worktrees of a repository") as self:
    with before.each:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made()).resolve()
        self.held = MockGit(self.repo)
        self.held.make_clone()
        self.worktree = Path(SPEC_FOLDERS.made()).resolve() / "alpha"
        self.held.add_worktree("alpha", self.worktree)
        self.sessions = Sessions(self.repo)
        self.worktrees = self.sessions.worktrees

    with after.each:
        self.home.close()
        shutil.rmtree(self.worktree.parent, ignore_errors=True)
        shutil.rmtree(self.repo, ignore_errors=True)

    with it("should name a linked worktree as one of them"):
        expect(self.worktrees.has(self.worktree)).to(equal(True))

    # The board asks every few seconds, and every call, hook event and session write begins an answer, so the
    # worktrees are listed again for a new answer only once a quarter of a second has passed, or once git adds or
    # removes one, which changes its folder of worktrees at once.
    with context("asked for in answers given one after another"):
        with before.each:
            self.clock = Clock()
            self.patched = patch.object(checkout_worktrees, "time", self.clock)
            self.patched.start()
            self.sessions.answers.begin()
            self.worktrees.has(self.worktree)

        with after.each:
            self.patched.stop()

        # A person makes a worktree beside the board, and the board's next answer, a moment later, shows it.
        with context("with a worktree made between two answers given within a moment"):
            with before.each:
                self.second = self.worktree.parent / "gamma"
                self.held.add_worktree("gamma", self.second)
                self.clock.now += 0.1
                self.sessions.answers.begin()

            with it("should name the new worktree in the second answer"):
                expect(self.worktrees.has(self.second)).to(equal(True))

        # The desktop app makes a chat's branch and its worktree, and the chat's first call, a moment later, finds the
        # branch its ticket owns.
        with context("with a branch made between two answers given within a moment"):
            with before.each:
                self.worktrees.branch_names()
                self.held.branches.add("zeta")
                self.clock.now += 0.1
                self.sessions.answers.begin()

            with it("should name the new branch in the second answer"):
                expect(self.worktrees.branch_names()).to(contain("zeta"))

        with context("with a worktree switched to another branch between two answers given within a moment"):
            with before.each:
                self.held.check_out(self.worktree, "gamma")
                self.clock.now += 0.1
                self.sessions.answers.begin()

            with it("should answer from the listing of the answer before"):
                expect(self.worktrees.branch_at(self.worktree)).to(equal("alpha"))

            with context("once a quarter of a second has passed"):
                with before.each:
                    self.clock.now += 0.2
                    self.sessions.answers.begin()

                with it("should name the branch it has out now"):
                    expect(self.worktrees.branch_at(self.worktree)).to(equal("gamma"))

        # A reader that begins no answer of its own, such as a background thread, never keeps one answer's listing
        # for long.
        with context("with a worktree switched while no new answer begins for a while"):
            with before.each:
                self.held.check_out(self.worktree, "gamma")
                self.clock.now += 3

            with it("should name the branch it has out now"):
                expect(self.worktrees.branch_at(self.worktree)).to(equal("gamma"))

        # One answer's cards agree: an answer another call begins meanwhile changes nothing of this call's listing.
        with context("with a worktree made while another call begins an answer partway through this one"):
            with before.each:
                self.second = self.worktree.parent / "gamma"
                self.held.add_worktree("gamma", self.second)
                on_another_thread(self.sessions.answers.begin)

            with it("should still answer from the listing this answer began with"):
                expect(self.worktrees.has(self.second)).to(equal(False))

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
