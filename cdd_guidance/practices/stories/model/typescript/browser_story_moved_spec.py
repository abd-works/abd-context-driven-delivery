"""A story moved before a story of another sub-epic, where a browser story test (``*.story.ui.spec.ts``) in its old
sub-epic's folder writes its block beside the other stories of that sub-epic. The browser story test's block is read at
the path its folder gives it, the story's old path, so the move looked for blocks to take out at the story's new path
alone, found none there, wrote nothing, and was then refused as left as it was: "typescript could not write change
1853 (move_before on .../activate-ticket) to ...activate-and-move-ticket-sessions.story.ui.spec.ts: ... still holds
Activate Ticket as it was before change 1853, and nothing there was written" (issue raised from session graph-fixes,
2026-12-17)."""

from unittest.mock import patch

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import Shop
from cdd_guidance.practices.stories.model.opened_story_map import OpenedStoryMap
from cdd_guidance.practices.stories.model.story_test_left import StoryTestLeft
from space.session.spec_support.spec_folders import SPEC_FOLDERS

MAP = ".context/story-map.md"
OLD_FOLDER = "story_tests/steer-tickets/activate-and-move"
NEW_FOLDER = "story_tests/steer-tickets/open-tickets"
BROWSER = f"{OLD_FOLDER}/activate-and-move.story.ui.spec.ts"
MOVED = "steer-tickets/activate-and-move/activate-ticket"
BEFORE = "steer-tickets/open-tickets/open-ticket"
MOVE_TICKET = """test.describe('Move Ticket', () => {
  test('Move a ticket into the Backlog', async ({ page }) => {
    await step(page, 'When the Person drags the ticket to the Backlog', async () => {
      await page.goto('/');
    });
  });
});
"""
ACTIVATE_TICKET = """test.describe('Activate Ticket', () => {
  test('Open a ticket in its own worktree', async ({ page }) => {
    await step(page, 'When the Person activates the ticket', async () => {
      await page.getByRole('button', { name: 'Activate' }).click();
    });
  });
});
"""
HEADER = "import { expect, test } from '@playwright/test';\nimport { step } from '../../../test-utils/story-test/step-capture';\n\n"
FILES = {
    MAP: (
        "# Story Map\n\n# (E) Steer Tickets\n## (E) Activate And Move\n### (S) Person --> Move Ticket\n### (S) Person --> Activate Ticket\n"
        "## (E) Open Tickets\n### (S) Person --> Open Ticket\n"
    ),
    f"{OLD_FOLDER}/move-ticket/move_ticket_story.test.md": (
        "# Story: Move Ticket\n\n#### Scenario: Move a ticket into the Backlog\n\n*When* the **Person** drags the ticket to the Backlog\n"
    ),
    f"{OLD_FOLDER}/activate-ticket/activate_ticket_story.test.md": (
        "# Story: Activate Ticket\n\n#### Scenario: Open a ticket in its own worktree\n\n*When* the **Person** activates the ticket\n"
    ),
    f"{NEW_FOLDER}/open-ticket/open_ticket_story.test.md": (
        "# Story: Open Ticket\n\n#### Scenario: Open a ticket\n\n*When* the **Person** opens the ticket\n"
    ),
    BROWSER: f"{HEADER}{MOVE_TICKET}\n{ACTIVATE_TICKET}",
}
TYPESCRIPT_CHOSEN = (("acceptance_tests", "typescript"),)

OWN = f"{NEW_FOLDER}/activate-ticket/activate-ticket.story.ui.spec.ts"
MOVED_SCENARIO = "steer-tickets/open-tickets/activate-ticket/open-a-ticket-in-its-own-worktree"


def shop_read() -> Shop:
    """The shop with TypeScript chosen, every story test of its sub-epics read, as a chat that shows them has."""
    shop = Shop(FILES, chosen=TYPESCRIPT_CHOSEN)
    shop.call("story-map.show", file=MAP)
    shop.graph.reads.open_files([shop.root / file for file in FILES])
    return shop


def moved(shop: Shop) -> None:
    shop.batch(("story.move_before", MOVED, {"other": {"file": MAP, "read_path": BEFORE}}))


def left_unwritten(*_) -> list:
    raise StoryTestLeft("left by a server that could not part a browser story test yet")


with description("a story moved to another sub-epic, its block in its old sub-epic's browser story test") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("moved from a chat"):
        with before.all:
            self.shop = shop_read()
            moved(self.shop)

        with it("should leave only the other story's block in the browser story test it shared"):
            expect(self.shop.text(BROWSER)).to(equal(f"{HEADER}{MOVE_TICKET}"))

        with it("should write its block in a browser story test of its own, in its new folder"):
            expect(self.shop.text(OWN)).to(contain(ACTIVATE_TICKET))

        with it("should have the graph hold its scenario in its own browser story test"):
            stories = self.shop.graph.practices.named("stories").reading.in_graph
            held = [node.places["typescript"].file for node in stories.nodes_at_path(MOVED_SCENARIO) if "typescript" in node.places]
            expect(held).to(equal([OWN]))

        with it("should fail in TypeScript for nothing"):
            expect(self.shop.graph.changes.failure_of("typescript")).to(equal(""))

    # Change 1853 of session graph-fixes: the move waited in TypeScript, and the browser story test, read again, gave its
    # describe the story's old path, so the synch replays the move with the story's scenarios held there.
    with context("whose move waited in TypeScript, the browser story test read again, then synched"):
        with before.all:
            self.shop = shop_read()
            with patch.object(OpenedStoryMap, "_story_parted_on_screen", left_unwritten):
                moved(self.shop)
            self.waited = self.shop.graph.changes.failure_of("typescript")
            self.shop.graph.reads.refresh([str(self.shop.root / BROWSER)], checks=False)
            self.shop.answer("graph.synch")

        with it("should have waited in TypeScript before the synch"):
            expect(self.waited).to(contain("left by a server"))

        with it("should leave only the other story's block in the browser story test it shared"):
            expect(self.shop.text(BROWSER)).to(equal(f"{HEADER}{MOVE_TICKET}"))

        with it("should write its block in a browser story test of its own, in its new folder"):
            expect(self.shop.text(OWN)).to(contain(ACTIVATE_TICKET))

        with it("should have the graph hold its scenario in its own browser story test"):
            stories = self.shop.graph.practices.named("stories").reading.in_graph
            held = [node.places["typescript"].file for node in stories.nodes_at_path(MOVED_SCENARIO) if "typescript" in node.places]
            expect(held).to(equal([OWN]))

        with it("should fail in TypeScript for nothing"):
            expect(self.shop.graph.changes.failure_of("typescript")).to(equal(""))
