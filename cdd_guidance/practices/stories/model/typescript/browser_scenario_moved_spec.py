"""A scenario moved under a story of another sub-epic, where a browser story test (``*.story.ui.spec.ts``) in its old
sub-epic's folder writes it in its story's describe. The move was refused, "stands in a story test of its sub-epic that
names its story, and ... moved to a story of another sub-epic whose story tests hold no shared story file to take it,
so it stays there: move it by hand", and every later TypeScript change waited behind it (changes 3135 and 3136 of
session graph-fixes, 2026-12-17, card 6e08a171cf29)."""

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures import browser_tickets as tickets
from space.session.spec_support.spec_folders import SPEC_FOLDERS

with description("a scenario moved to a story of another sub-epic, its test in its old sub-epic's browser story test") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("whose new story has no browser story test"):
        with before.all:
            self.shop = tickets.shop_read()
            self.answered = tickets.scenario_moved_to_open_ticket(self.shop)

        with it("should leave the other scenarios of its old story in the browser story test it was in"):
            expect(self.shop.text(tickets.BROWSER)).to(equal(f"{tickets.HEADER}{tickets.MOVE_TICKET}\ntest.describe('Activate Ticket', () => {{\n{tickets.KEEP_OPEN}}});\n"))

        with it("should write its test in a describe of its new story, in a browser story test of that story's own folder"):
            expect(self.shop.text(tickets.OWN)).to(contain(f"test.describe('Open Ticket', () => {{\n{tickets.OPEN_IN_WORKTREE}}});\n"))

        with it("should copy the imports of the browser story test it came from, each relative one led from the new folder"):
            expect(self.shop.text(tickets.OWN)).to(contain(tickets.HEADER_MOVED))

        with it("should have the graph hold the scenario under its new story in that browser story test"):
            expect(tickets.typescript_places(self.shop, tickets.MOVED_THERE)).to(equal([tickets.OWN]))

        with it("should fail in TypeScript for nothing"):
            expect(self.shop.graph.changes.failure_of("typescript")).to(equal(""))

    with context("whose new story has a browser story test of its own"):
        with before.all:
            self.shop = tickets.shop_read(tickets.WITH_OWN)
            tickets.scenario_moved_to_open_ticket(self.shop)

        with it("should put its test after the last test of its new story's describe"):
            expect(self.shop.text(tickets.OWN)).to(equal(f"{tickets.HEADER_MOVED}test.describe('Open Ticket', () => {{\n{tickets.OPEN_A_TICKET}\n{tickets.OPEN_IN_WORKTREE}}});\n"))

        with it("should leave the other scenarios of its old story in the browser story test it was in"):
            expect(self.shop.text(tickets.BROWSER)).not_to(contain("Open a ticket in its own worktree"))

        with it("should have the graph hold the scenario under its new story in that browser story test"):
            expect(tickets.typescript_places(self.shop, tickets.MOVED_THERE)).to(equal([tickets.OWN]))

        with it("should fail in TypeScript for nothing"):
            expect(self.shop.graph.changes.failure_of("typescript")).to(equal(""))
