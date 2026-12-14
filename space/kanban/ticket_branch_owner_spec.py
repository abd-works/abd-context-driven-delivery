"""A ticket's branch and worktree as its card shows them. A ticket whose branch another ticket owns has no worktree and
says why, and opening or closing it is refused before anything changes, so it never commits, pushes, merges or deletes
another ticket's work."""

from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from space.kanban.session_board_examples import SessionSeed
from space.kanban.session_board_tiers import DomainTier
from space.kanban.ticket_checkout import TicketBranchNotOwnedError, TicketWorktreeAstrayError
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_TIER = DomainTier()


def opened(world, ticket: str, branch: str, worktree: Path) -> None:
    """The ticket's record names branch and worktree, as opening it there records them."""

    def recorded(fields) -> None:
        fields.branch = branch
        fields.worktree = str(worktree)

    world.sessions.named(ticket).record.update(recorded, f"branch {branch}, worktree {worktree}")


def recorded_branch(world, ticket: str, branch: str) -> None:
    """The ticket's record names branch, and no worktree."""

    def recorded(fields) -> None:
        fields.branch = branch

    world.sessions.named(ticket).record.update(recorded, f"branch {branch}")


def refusal(close) -> str:
    """What the close refused with; empty when it was not refused."""
    try:
        close()
    except (TicketBranchNotOwnedError, TicketWorktreeAstrayError) as refused:
        return str(refused)
    return ""


with description("a ticket's branch and worktree, as its card shows them") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.world = _TIER.open()
        project = self.world.project
        project.seed_git_checkout()
        project.seed_session(SessionSeed("alpha", "Alpha"))
        project.seed_session(SessionSeed("gamma", "Gamma"))
        self.others = Path(SPEC_FOLDERS.made()).resolve()

    with after.each:
        _TIER.close(self.world)
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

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

        with it("should name in its refusal the record to set right and the branch to set there"):
            record = self.world.project.root / ".sessions" / "gamma" / "session.json"
            expect(refusal(lambda: self.world.Ticket.load("alpha").close(["commit"]))).to(contain(str(record), '"gamma"'))

    # In a clash the ticket the branch is named for wins, so neither is stuck: the other's opening records its own.
    with context("that its record and another ticket's name the same branch and worktree"):
        with before.each:
            self.worktree = self.others / "claude-alpha-cef4bc"
            self.world.project.seed_worktree("claude/alpha-cef4bc", self.worktree)
            opened(self.world, "alpha", "claude/alpha-cef4bc", self.worktree)
            opened(self.world, "gamma", "claude/alpha-cef4bc", self.worktree)

        with it("should show the worktree on the card of the ticket the branch is named for"):
            expect(self.world.Ticket.load("alpha").checkout.worktree).to(equal(str(self.worktree)))

        with it("should say nothing of the branch on that ticket's card"):
            expect(self.world.Ticket.load("alpha").branch_refused).to(equal(""))

        with it("should show no worktree on the other ticket's card"):
            expect(self.world.Ticket.load("gamma").checkout.worktree).to(equal(""))

        with it("should record the other ticket's own branch once it is opened"):
            self.world.Ticket.load("gamma").activate()
            expect(str(self.world.sessions.named("gamma").record.fields.branch)).to(equal("gamma"))

    # A record naming another ticket's branch refuses nothing while the ticket's own branch is its own.
    with context("whose record names another ticket's branch while its own branch is its own"):
        with before.each:
            self.world.project.seed_branch("alpha", checked_out=False)
            self.world.project.seed_branch("gamma", checked_out=False)
            recorded_branch(self.world, "gamma", "gamma")
            recorded_branch(self.world, "alpha", "gamma")

        with it("should say nothing of its branch on its card"):
            expect(self.world.Ticket.load("alpha").branch_refused).to(equal(""))

        with it("should record its own branch once it is opened"):
            self.world.Ticket.load("alpha").activate()
            expect(str(self.world.sessions.named("alpha").record.fields.branch)).to(equal("alpha"))

    with context("whose worktree has a branch nobody owns checked out, with work on it"):
        with before.each:
            self.worktree = self.others / "alpha"
            self.world.project.seed_worktree("alpha", self.worktree)
            opened(self.world, "alpha", "alpha", self.worktree)
            self.world.project.seed_branch_in_worktree(self.worktree, "hotfix-x", "Hot fix for the login")
            self.refused = refusal(lambda: self.world.Ticket.load("alpha").close(["commit", "merge", "delete_branch", "delete_worktree"]))

        with it("should refuse to close, naming the branch the worktree holds and its commits not on main"):
            expect(self.refused).to(contain("hotfix-x", "Hot fix for the login"))

        with it("should leave the ticket open"):
            expect(self.world.Ticket.load("alpha").is_closed).to(equal(False))

        with it("should leave its own branch"):
            expect(self.world.project.has_branch("alpha")).to(equal(True))

    # What closing warns is lost is the person's work, read the same in every repository, whatever its .gitignore: the
    # files CDD writes into a session's folder as it saves, validates and logs an edit are never counted.
    with context("whose worktree holds only what CDD wrote after a save, a validate and a logged edit, in a repository ignoring none of it"):
        with before.each:
            self.worktree = self.others / "alpha"
            self.world.project.seed_worktree("alpha", self.worktree)
            opened(self.world, "alpha", "alpha", self.worktree)
            work = self.worktree / ".sessions" / "alpha"
            for written in ("graph.json", "graph.json.lock", "session.json.lock", "edited-graph.json", "change-log.jsonl", "progress-cache.json", "session.err", "logs/events.log", "chat-injections/injected.md", "validation-reports/stories-story-map-20261101T100000.json", ".context/checked-graphs/stories-story-map-20261101T100000/graph.json", "e2e-test-results/results.json"):
                (work / written).parent.mkdir(parents=True, exist_ok=True)
                (work / written).write_text("{}", encoding="utf-8")

        with it("should name no unsaved work"):
            expect(self.world.Ticket.load("alpha").close_choices().unsaved_work).to(equal([]))

        with it("should warn of nothing lost"):
            expect(self.world.Ticket.load("alpha").close_choices().warning).to(equal(""))

        with context("and a file of the person's work"):
            with before.each:
                (self.worktree / "notes.txt").write_text("my notes", encoding="utf-8")

            with it("should still name that file as unsaved work"):
                expect(self.world.Ticket.load("alpha").close_choices().unsaved_work).to(equal(["notes.txt"]))

    with context("whose worktree is on no branch, as while a rebase runs"):
        with before.each:
            self.worktree = self.others / "alpha"
            self.world.project.seed_worktree("alpha", self.worktree)
            opened(self.world, "alpha", "alpha", self.worktree)
            self.world.project.seed_worktree_on_no_branch(self.worktree)
            self.refused = refusal(lambda: self.world.Ticket.load("alpha").close(["merge", "delete_branch", "delete_worktree"]))

        with it("should refuse to close, saying the worktree is on no branch"):
            expect(self.refused).to(contain("on no branch"))

        with it("should leave its own branch"):
            expect(self.world.project.has_branch("alpha")).to(equal(True))

    with context("whose own branch nobody else names"):
        with before.each:
            self.worktree = self.others / "alpha"
            self.world.project.seed_worktree("alpha", self.worktree)
            opened(self.world, "alpha", "alpha", self.worktree)

        with it("should still show its worktree on its card"):
            expect(self.world.Ticket.load("alpha").checkout.worktree).to(equal(str(self.worktree)))

        with it("should still say nothing of its branch on its card"):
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
