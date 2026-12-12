"""Which work session each branch belongs to, from the sessions' names and what their records name."""

from expects import be_none, equal, expect
from mamba import before, context, description, it

from space.session.branch_owners import BranchOwners


with description("the owners of a repository's branches") as self:
    with before.each:
        self.owners = BranchOwners(["alpha", "alpha-2", "cef4bc", "gamma"], {"claude/gamma-work": ["gamma"], "claude/shared-work": ["alpha", "gamma"]}, [])

    with it("should give a branch to the session whose record names it"):
        expect(self.owners.owner_of("claude/gamma-work")).to(equal("gamma"))

    with it("should give no session a branch two records name"):
        expect(self.owners.owner_of("claude/shared-work")).to(be_none)

    with it("should name the sessions whose records name one branch"):
        expect(self.owners.clashes()).to(equal({"claude/shared-work": ["alpha", "gamma"]}))

    with it("should give a branch to the session named as it"):
        expect(self.owners.owner_of("alpha")).to(equal("alpha"))

    with it("should give the desktop app's branch to the session whose name it starts with most fully"):
        expect(self.owners.owner_of("claude/alpha-2-cef4bc")).to(equal("alpha-2"))

    with it("should give no session a branch only a word of whose suffix is its name"):
        expect(self.owners.owner_of("claude/delta-cef4bc")).to(be_none)

    with it("should give no session a branch that starts with no session's name"):
        expect(self.owners.owner_of("claude/alphabet-cef4bc")).to(be_none)

    with context("while one session's record cannot be read"):
        with before.each:
            self.owners = BranchOwners(["alpha", "gamma"], {}, ["gamma"])

        with it("should still give a branch to the session named as it"):
            expect(self.owners.owner_of("alpha")).to(equal("alpha"))

        with it("should give no session a branch that only holds a name"):
            expect(self.owners.owner_of("claude/alpha-cef4bc")).to(be_none)
