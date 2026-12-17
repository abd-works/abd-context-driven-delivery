"""A story moved before a story of another sub-epic, where a browser story test (``*.story.ui.spec.ts``) in its old
sub-epic's folder writes its block beside the other stories of that sub-epic. The browser story test's block is read at
the path its folder gives it, the story's old path, so the move looked for blocks to take out at the story's new path
alone, found none there, wrote nothing, and was then refused as left as it was: "typescript could not write change
1853 (move_before on .../activate-ticket) to ...activate-and-move-ticket-sessions.story.ui.spec.ts: ... still holds
Activate Ticket as it was before change 1853, and nothing there was written" (issue raised from session graph-fixes,
2026-12-17)."""

from expects import contain, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import Shop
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


with description("a story moved to another sub-epic, its block in its old sub-epic's browser story test") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.shop = Shop(FILES, chosen=TYPESCRIPT_CHOSEN)
        # A chat's graph has read every story test of the sub-epics by then, as one that shows them has.
        self.shop.call("story-map.show", file=MAP)
        self.shop.graph.reads.open_files([self.shop.root / file for file in FILES])
        self.shop.batch(("story.move_before", MOVED, {"other": {"file": MAP, "read_path": BEFORE}}))

    with after.all:
        self.made.remove()

    with it("should leave only the other story's block in the browser story test it shared"):
        expect(self.shop.text(BROWSER)).to(equal(f"{HEADER}{MOVE_TICKET}"))

    with it("should write its block in a browser story test of its own, in its new folder"):
        moved = [file for file in self.shop.files if file.startswith(f"{NEW_FOLDER}/activate-ticket/") and file.endswith(".story.ui.spec.ts")]
        expect([self.shop.text(file) for file in moved]).to(contain(contain(ACTIVATE_TICKET)))

    with it("should have the graph hold its scenario in its own browser story test"):
        stories = self.shop.graph.practices.named("stories").reading.in_graph
        held = [node.places["typescript"].file for node in stories.nodes_at_path("steer-tickets/open-tickets/activate-ticket/open-a-ticket-in-its-own-worktree") if "typescript" in node.places]
        expect(held).to(equal([f"{NEW_FOLDER}/activate-ticket/activate-ticket.story.ui.spec.ts"]))

    with it("should fail in TypeScript for nothing"):
        expect(self.shop.graph.changes.failure_of("typescript")).to(equal(""))
