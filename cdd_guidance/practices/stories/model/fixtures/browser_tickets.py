"""The ticket map whose stories are tested in the browser: the sub-epic Activate And Move writes Move Ticket and Activate
Ticket in one browser story test (``*.story.ui.spec.ts``) in its folder, as check-cdd-server-health-on-board did, and
the sub-epic Open Tickets holds Open Ticket, so a scenario of Activate Ticket moved under Open Ticket leaves its
sub-epic's browser story test for another's. TypeScript is chosen for the story tests."""

from __future__ import annotations

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import Shop

MAP = ".context/story-map.md"
OLD_FOLDER = "story_tests/steer-tickets/activate-and-move"
NEW_FOLDER = "story_tests/steer-tickets/open-tickets"
BROWSER = f"{OLD_FOLDER}/activate-and-move.story.ui.spec.ts"
ACTIVATE_SCENARIOS = f"{OLD_FOLDER}/activate-ticket/activate_ticket_story.test.md"
OPEN_TICKET = "steer-tickets/open-tickets/open-ticket"
MOVED = "steer-tickets/activate-and-move/activate-ticket/open-a-ticket-in-its-own-worktree"
MOVED_THERE = f"{OPEN_TICKET}/open-a-ticket-in-its-own-worktree"
# Open Ticket's own browser story test, in its own folder, which the move makes when Open Ticket has none.
OWN = f"{NEW_FOLDER}/open-ticket/open-ticket.story.ui.spec.ts"

HEADER = "import { expect, test } from '@playwright/test';\nimport { step } from '../../../test-utils/story-test/step-capture';\n\n"
# The same import from Open Ticket's own folder, a folder deeper.
HEADER_MOVED = "import { expect, test } from '@playwright/test';\nimport { step } from '../../../../test-utils/story-test/step-capture';\n\n"
MOVE_TICKET = """test.describe('Move Ticket', () => {
  test('Move a ticket into the Backlog', async ({ page }) => {
    await step(page, 'When the Person drags the ticket to the Backlog', async () => {
      await page.goto('/');
    });
  });
});
"""
OPEN_IN_WORKTREE = """  test('Open a ticket in its own worktree', async ({ page }) => {
    await step(page, 'When the Person activates the ticket', async () => {
      await page.getByRole('button', { name: 'Activate' }).click();
    });
  });
"""
KEEP_OPEN = """  test('Keep the ticket open', async ({ page }) => {
    await step(page, 'When the Person reloads the board', async () => {
      await page.reload();
    });
  });
"""
OPEN_A_TICKET = """  test('Open a ticket', async ({ page }) => {
    await step(page, 'When the Person opens the ticket', async () => {
      await page.goto('/ticket');
    });
  });
"""
FILES = {
    MAP: (
        "# Story Map\n\n# (E) Steer Tickets\n## (E) Activate And Move\n### (S) Person --> Move Ticket\n### (S) Person --> Activate Ticket\n"
        "## (E) Open Tickets\n### (S) Person --> Open Ticket\n"
    ),
    f"{OLD_FOLDER}/move-ticket/move_ticket_story.test.md": (
        "# Story: Move Ticket\n\n#### Scenario: Move a ticket into the Backlog\n\n*When* the **Person** drags the ticket to the Backlog\n"
    ),
    ACTIVATE_SCENARIOS: (
        "# Story: Activate Ticket\n\n#### Scenario: Open a ticket in its own worktree\n\n*When* the **Person** activates the ticket\n\n"
        "#### Scenario: Keep the ticket open\n\n*When* the **Person** reloads the board\n"
    ),
    f"{NEW_FOLDER}/open-ticket/open_ticket_story.test.md": (
        "# Story: Open Ticket\n\n#### Scenario: Open a ticket\n\n*When* the **Person** opens the ticket\n"
    ),
    BROWSER: f"{HEADER}{MOVE_TICKET}\ntest.describe('Activate Ticket', () => {{\n{OPEN_IN_WORKTREE}\n{KEEP_OPEN}}});\n",
}
# Open Ticket written in a browser story test of its own already.
WITH_OWN = {**FILES, OWN: f"{HEADER_MOVED}test.describe('Open Ticket', () => {{\n{OPEN_A_TICKET}}});\n"}
TYPESCRIPT_CHOSEN = (("acceptance_tests", "typescript"),)


def shop_read(files: dict[str, str] = FILES) -> Shop:
    """The shop with TypeScript chosen, every story test of its sub-epics read, as a chat that shows them has."""
    shop = Shop(files, chosen=TYPESCRIPT_CHOSEN)
    shop.call("story-map.show", file=MAP)
    shop.graph.reads.open_files([shop.root / file for file in files])
    return shop


def scenario_moved_to_open_ticket(shop: Shop) -> dict:
    """Move Open a ticket in its own worktree under Open Ticket, a story of another sub-epic, in one graph.batch, as a
    chat asks for it; what the batch answered."""
    return shop.answer("graph.batch", edits=[{"tool": "scenario.move_under", "arguments": {
        "file": ACTIVATE_SCENARIOS, "read_path": MOVED, "parent": {"file": MAP, "read_path": OPEN_TICKET}}}])


def typescript_places(shop: Shop, path: str) -> list[str]:
    """Each browser story test the knowledge graph holds the node at path in."""
    stories = shop.graph.practices.named("stories").reading.in_graph
    return [node.places["typescript"].file for node in stories.nodes_at_path(path) if "typescript" in node.places]
