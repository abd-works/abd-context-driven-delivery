/**
 * Activate And Move Ticket Sessions at the browser tier: the scenarios, and the Thens of the Python tiers' scenarios, that only the
 * board app's page shows.
 *
 * Scenarios: story_tests/move-work-forward-on-session-board/steer-ticket-sessions/activate-and-move-ticket-sessions/activate_and_move_ticket_sessions_story.test.md. The Python tiers replay the rest from activate-and-move-ticket-sessions.story.shared.py.
 *
 * Each scenario runs against the board app built and served on the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts) with its real cdd server. A Given seeds the fixture project's
 * `.sessions/` or its git checkout; a chat is `FakeChat`, which checks in through the board's server as the cdd-board
 * mod does. A dialog that would commit, push, or merge is read and then cancelled, because the fixture's checkout is
 * shared by every later spec.
 */

import { boardColumn, card, catchClaudeLinks, dragCard, expect, fixtureRoot, openBoard, resetSessions, test, toast, type ClaudeLinks } from '../../../../space/kanban/app/tests/story-ui'

test.beforeEach(() => resetSessions(fixtureRoot))
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Move Ticket', () => {
  test.describe('Move a ticket into the Backlog with its work', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await dragCard(page, card(page, 'back-to-backlog'), boardColumn(page, 'Backlog').locator('.card-list').first())
    })

    test('Then the Backlog shows the backlog item Back to backlog and it is selected', async ({ page }) => {
      await expect(page.locator('.details-title h2')).toHaveText('Back to backlog', { timeout: 8_000 })
    })

    test('And a toast says Back to backlog moved to Backlog', async ({ page }) => {
      await expect(toast(page, 'Back to backlog moved to Backlog')).toBeVisible({ timeout: 8_000 })
    })
  })
})

test.describe('Activate Ticket', () => {
  // Activating opens the ticket in its own worktree in one press: no chat moves between folders, so there is nothing
  // to ask first. With no chat working there yet, it starts one there.
  test.describe('Open a ticket in its own worktree', () => {
    let links: ClaudeLinks

    test.beforeEach(async ({ page }) => {
      links = catchClaudeLinks()
      await openBoard(page)
      await card(page, 'billing-report').getByRole('button', { name: 'Activate' }).first().click()
      // Activating makes a worktree in the background; the next scenario's reset must not start while it still runs.
      await expect(toast(page, 'Confirm the folder and send in the Claude app to start the chat of billing-report')).toBeVisible({ timeout: 15_000 })
    })

    test('Then no dialog opens', async ({ page }) => {
      await expect(page.getByRole('dialog')).toHaveCount(0)
    })

    test("And a new chat opens on Billing report's worktree", async () => {
      expect(links.opened.map(link => new URL(link).searchParams.get('folder'))).toEqual([expect.stringContaining('billing-report')])
    })
  })
})
