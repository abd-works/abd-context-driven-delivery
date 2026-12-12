"""Which work session each branch belongs to, from the open and closed sessions' names and what their records name."""

from expects import be_none, equal, expect
from mamba import before, context, description, it

from space.session.branch_owners import BranchOwners, SessionClaims, WithheldBranches


def owners(open_names, open_claims=None, closed_names=(), closed_claims=None, unreadable=None) -> BranchOwners:
    return BranchOwners(SessionClaims(open_names, open_claims or {}), SessionClaims(closed_names, closed_claims or {}), unreadable or {}, WithheldBranches())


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
            self.owners = owners(["alpha", "alpha-2", "gamma"], unreadable={"alpha-2": "alpha-2/session.json: half written"})

        with it("should still give a branch to the session named as it"):
            expect(self.owners.owner_of("alpha")).to(equal("alpha"))

        with it("should give no session a branch that holds the unreadable session's name"):
            expect(self.owners.owner_of("claude/alpha-2-cef4bc")).to(be_none)

        with it("should still give a branch that holds another name to that session"):
            expect(self.owners.owner_of("claude/alpha-cef4bc")).to(equal("alpha"))

        with it("should give a branch holding a longer readable name than the unreadable one to that session"):
            broken = owners(["ui", "ui-board"], unreadable={"ui": "ui/session.json: half written"})
            expect(broken.owner_of("claude/ui-board-cef4bc")).to(equal("ui-board"))
