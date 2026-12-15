"""The throwaway projects a spec run has open, of which a block such as a story test's scenario closes those it opened
(card 4eeb9d1d1fcc)."""

import os

from expects import equal, expect
from mamba import after, before, context, description, it

from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject

with description("the throwaway projects a spec run has open"):
    with after.each:
        OPEN_PROJECTS.close_all()

    with context("with one project opened before a block that closes those opened in it"):
        with before.each:
            self.before = ThrowawayProject()
            with OPEN_PROJECTS.closing_those_opened():
                self.inside = ThrowawayProject()
                self.named_inside = os.environ["CDD_PROJECT"]

        with it("names the project opened in the block while the block runs"):
            expect(self.named_inside).to(equal(str(self.inside.root)))

        with it("names the project opened before the block again once the block ends, the one opened in it closed"):
            expect(os.environ["CDD_PROJECT"]).to(equal(str(self.before.root)))
