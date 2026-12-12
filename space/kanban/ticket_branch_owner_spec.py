"""A ticket's branch and worktree as its card shows them. A ticket whose branch another ticket owns has no worktree and
says why, and opening or closing it is refused before anything changes, so it never commits, pushes, merges or deletes
another ticket's work."""

import tempfile
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from space.kanban.session_board_examples import SessionSeed
from space.kanban.session_board_tiers import DomainTier
from space.kanban.ticket_checkout import TicketBranchNotOwnedError

_TIER = DomainTier()


def opened(world, ticket: str, branch: str, worktree: Path) -> None:
    """The ticket's record names branch and worktree, as opening it there records them."""

    def recorded(fields) -> None:
        fields.branch = branch
        fields.worktree = str(worktree)

    world.sessions.named(ticket).record.update(recorded, f"branch {branch}, worktree {worktree}")


with description("a ticket's branch and worktree, as its card shows them") as self:
    with before.each:
        self.world = _TIER.open()
        project = self.world.project
        project.seed_git_checkout()
        project.seed_session(SessionSeed("alpha", "Alpha"))
        project.seed_session(SessionSeed("gamma", "Gamma"))
        self.others = Path(tempfile.mkdtemp()).resolve()

    with after.each:
        _TIER.close(self.world)

    with context("that another ticket's record names the branch named as it"):
        with before.each:
            self.worktree = self.others / "alpha"
            self.world.project.seed_worktree("alpha", self.worktree)
            opened(self.world, "gamma", "alpha", self.worktree)

        with it("should show no worktree on its card"):
            expect(self.world.Ticket.load("alpha").checkout.worktree).to(equal(""))

        with it("should show the worktree on the card of the ticket that recorded it"):
            expect(self.world.Ticket.load("gamma").checkout.worktree).to(equal(str(self.worktree)))

        with it("should say on its card that the branch is the other ticket's"):
            expect(self.world.Ticket.load("alpha").branch_refused).to(contain("gamma"))

        with it("should refuse to close, naming the other ticket"):
            expect(lambda: self.world.Ticket.load("alpha").close(["commit", "push", "merge"])).to(raise_error(TicketBranchNotOwnedError, contain("gamma")))

        with it("should refuse to open"):
            expect(lambda: self.world.Ticket.load("alpha").activate()).to(raise_error(TicketBranchNotOwnedError))

    with context("that its record and another ticket's name the same branch and worktree"):
        with before.each:
            self.worktree = self.others / "claude-alpha-cef4bc"
            self.world.project.seed_worktree("claude/alpha-cef4bc", self.worktree)
            opened(self.world, "alpha", "claude/alpha-cef4bc", self.worktree)
            opened(self.world, "gamma", "claude/alpha-cef4bc", self.worktree)

        with it("should show no worktree on its card"):
            expect(self.world.Ticket.load("alpha").checkout.worktree).to(equal(""))

        with it("should say on its card which records name the branch"):
            expect(self.world.Ticket.load("alpha").branch_refused).to(contain("claude/alpha-cef4bc", "alpha, gamma"))

        with it("should refuse to close, naming the clash"):
            expect(lambda: self.world.Ticket.load("alpha").close(["commit", "push"])).to(raise_error(TicketBranchNotOwnedError, contain("claude/alpha-cef4bc")))

        with it("should leave the branch where it was when the close is refused"):
            try:
                self.world.Ticket.load("alpha").close(["delete_branch"])
            except TicketBranchNotOwnedError:
                pass
            expect(self.world.project.checkout.has_branch("claude/alpha-cef4bc")).to(equal(True))

    with context("whose own branch nobody else names"):
        with before.each:
            self.worktree = self.others / "alpha"
            self.world.project.seed_worktree("alpha", self.worktree)
            opened(self.world, "alpha", "alpha", self.worktree)

        with it("should show its worktree on its card"):
            expect(self.world.Ticket.load("alpha").checkout.worktree).to(equal(str(self.worktree)))

        with it("should say nothing of its branch on its card"):
            expect(self.world.Ticket.load("alpha").branch_refused).to(equal(""))

    # The card's worktree is where the ticket's chat works, so a branch checked out in the repository's own folder, as
    # main's is, still shows that folder.
    with context("whose own branch is checked out in the repository's own folder"):
        with before.each:
            self.world.project.seed_branch("alpha", checked_out=True, pushed=False)

        with it("should still show the repository's own folder on its card"):
            expect(self.world.Ticket.load("alpha").checkout.worktree).to(equal(str(self.world.project.root)))

    with context("that is main"):
        with it("should still show the repository's own folder on its card"):
            expect(self.world.Ticket.load("main").checkout.worktree).to(equal(str(self.world.project.root)))
