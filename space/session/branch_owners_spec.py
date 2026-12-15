"""Which work session each branch belongs to, from the open and closed sessions' names and what their records name."""

import logging
from pathlib import Path

from expects import be_none, equal, expect, have_len
from mamba import before, context, description, it

from space.session.branch_owners import BranchOwners, SessionClaims, WithheldBranches


def owners(open_names, open_claims=None, closed_names=(), closed_claims=None, unreadable=(), closed_unreadable=(), withheld=None) -> BranchOwners:
    """Owners of the open and closed sessions named, those in unreadable and closed_unreadable read from no record."""
    open_sessions = SessionClaims([*open_names, *unreadable], open_claims or {}, unreadable={Path(".sessions") / name: f"{name}/session.json is half written" for name in unreadable})
    closed_sessions = SessionClaims([*closed_names, *closed_unreadable], closed_claims or {}, unreadable={Path(".sessions/_complete") / name: f"_complete/{name}/session.json is half written" for name in closed_unreadable})
    return BranchOwners(open_sessions, closed_sessions, withheld or WithheldBranches())


class LoggedWarnings(logging.Handler):
    """The warnings the owners log while the block runs, one line each."""

    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(record.getMessage())

    def __enter__(self) -> "LoggedWarnings":
        logging.getLogger("space.session.branch_owners").addHandler(self)
        return self

    def __exit__(self, *failure) -> None:
        logging.getLogger("space.session.branch_owners").removeHandler(self)


with description("the owners of a repository's branches") as self:
    with before.each:
        self.owners = owners(["alpha", "alpha-2", "cef4bc", "gamma"], {"claude/gamma-work": ["gamma"], "claude/shared-work": ["alpha", "gamma"]})

    with it("should give a branch to the session whose record names it"):
        expect(self.owners.owner_of("claude/gamma-work")).to(equal("gamma"))

    with it("should give no session a branch two records name"):
        expect(self.owners.owner_of("claude/shared-work")).to(be_none)

    with it("should give a branch to the session named as it"):
        expect(self.owners.owner_of("alpha")).to(equal("alpha"))

    with it("should give the desktop app's branch to the session whose name it starts with most fully"):
        expect(self.owners.owner_of("claude/alpha-2-cef4bc")).to(equal("alpha-2"))

    with it("should give no session a branch only a word of whose suffix is its name"):
        expect(self.owners.owner_of("claude/delta-cef4bc")).to(be_none)

    with it("should give no session a branch that starts with no session's name"):
        expect(self.owners.owner_of("claude/alphabet-cef4bc")).to(be_none)

    with context("beside closed sessions"):
        with before.each:
            self.owners = owners(["alpha"], {"claude/open-work": ["alpha"]}, ["gamma", "delta"], {"claude/open-work": ["gamma"], "alpha": ["gamma"], "claude/old-work": ["delta"]})

        with it("should give a branch an open and a closed record name to the open session"):
            expect(self.owners.owner_of("claude/open-work")).to(equal("alpha"))

        with it("should give the branch named as an open session to it, though a closed record names it"):
            expect(self.owners.owner_of("alpha")).to(equal("alpha"))

        with it("should give a branch only a closed record names to the closed session"):
            expect(self.owners.owner_of("claude/old-work")).to(equal("delta"))

        with it("should give the desktop app's branch of a closed session to it"):
            expect(self.owners.owner_of("claude/gamma-cef4bc")).to(equal("gamma"))

        with it("should give a branch holding an open name and a longer closed name to the open session"):
            expect(owners(["checkout"], closed_names=["checkout-flow"]).owner_of("claude/checkout-flow-cef4bc")).to(equal("checkout"))

    with context("while one session's record cannot be read"):
        with before.each:
            self.owners = owners(["alpha", "gamma"], unreadable=["alpha-2"])

        with it("should still give a branch to the session named as it"):
            expect(self.owners.owner_of("alpha")).to(equal("alpha"))

        with it("should give no session a branch that holds the unreadable session's name"):
            expect(self.owners.owner_of("claude/alpha-2-cef4bc")).to(be_none)

        with it("should still give a branch that holds another name to that session"):
            expect(self.owners.owner_of("claude/alpha-cef4bc")).to(equal("alpha"))

        with it("should give a branch holding a longer readable name than the unreadable one to that session"):
            broken = owners(["ui-board"], unreadable=["ui"])
            expect(broken.owner_of("claude/ui-board-cef4bc")).to(equal("ui-board"))

        with it("should give a branch to an open session whose closed namesake cannot be read"):
            expect(owners(["alpha-2"], closed_unreadable=["alpha-2"]).owner_of("claude/alpha-2-cef4bc")).to(equal("alpha-2"))

        with it("should give a branch holding an open name to that session beside a longer closed name nobody can read"):
            expect(owners(["checkout"], closed_unreadable=["checkout-flow"]).owner_of("claude/checkout-flow-cef4bc")).to(equal("checkout"))

    with context("logging the branches it gives no session"):
        with it("should log a branch again once it was given to a session and then withheld again"):
            withheld = WithheldBranches()
            with LoggedWarnings() as logged:
                owners([], unreadable=["ui"], withheld=withheld).owner_of("claude/ui-board-cef4bc")
                owners(["ui-board"], unreadable=["ui"], withheld=withheld).owner_of("claude/ui-board-cef4bc")
                owners([], unreadable=["ui"], withheld=withheld).owner_of("claude/ui-board-cef4bc")
            expect(logged.lines).to(have_len(2))

        with it("should log no clash of two closed records over the branch named as an open session"):
            with LoggedWarnings() as logged:
                owners(["alpha"], closed_names=["gamma", "delta"], closed_claims={"alpha": ["gamma", "delta"]})
            expect(logged.lines).to(have_len(0))
