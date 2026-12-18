/**
 * Start Backlog Item at the browser tier: the scenarios, and the Thens of the Python tiers' scenarios, that only the
 * board app's page shows.
 *
 * Scenarios: story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/manage-backlog/open_ticket_sessions_story.test.md. The Python tiers replay the rest from open-ticket-sessions.story.shared.py.
 *
 * Each scenario runs against the board app built and served on the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts) with its real cdd server. A Given seeds the fixture project's
 * `.sessions/` or its git checkout; a chat is `FakeChat`, which checks in through the board's server as the cdd-board
 * mod does. A dialog that would commit, push, or merge is read and then cancelled, because the fixture's checkout is
 * shared by every later spec.
 */

import { mkdirSync, rmSync } from 'node:fs'
import { join } from 'node:path'

import { backlogCards, catchClaudeLinks, expect, fixtureRoot, openBoard, resetSessions, test, toast, type ClaudeLinks, writeInto } from '../../../../../../space/kanban/app/tests/story-ui'

test.beforeEach(() => resetSessions(fixtureRoot))
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Start Backlog Item', () => {
  test.describe('Start a backlog item in a chosen folder', () => {
    let links: ClaudeLinks

    test.beforeEach(async ({ page }) => {
      links = catchClaudeLinks()
      writeInto(join(fixtureRoot, '.sessions', '_backlog', 'gift-cards.md'), '# Gift cards\n\nSell gift cards.\n')
      for (const folder of ['src/billing', 'src/visits']) mkdirSync(join(fixtureRoot, folder), { recursive: true })
      await openBoard(page)
      await backlogCards(page).filter({ hasText: 'Gift cards' }).getByRole('button', { name: 'Show Gift cards' }).click({ position: { x: 4, y: 4 } })
      await page.locator('.details-bar').getByRole('button', { name: 'Start', exact: true }).click()
      const dialog = page.getByRole('dialog')
      await dialog.getByRole('listitem').filter({ hasText: 'src/' }).click()
      await dialog.getByRole('listitem').filter({ hasText: 'visits/' }).click()
      await dialog.getByRole('button', { name: 'Use src/visits' }).click()
      // Starting opens a worktree in the background; the next scenario's reset must not start while it still runs.
      await expect(toast(page, 'Confirm the folder and send in the Claude app to start the chat of gift-cards')).toBeVisible({ timeout: 15_000 })
    })

    test.afterEach(() => rmSync(join(fixtureRoot, 'src'), { recursive: true, force: true }))

    test("Then the dialog stays open on gift-cards so its areas can be set", async ({ page }) => {
      await expect(page.getByRole('dialog').getByRole('heading', { name: 'Areas of Gift cards' })).toBeVisible({ timeout: 8_000 })
    })

    test('And a toast says Gift cards started in Discovery', async ({ page }) => {
      await expect(toast(page, 'Gift cards started in Discovery')).toBeVisible({ timeout: 8_000 })
    })

    test("And a new chat opens on gift-cards' own worktree", async () => {
      expect(links.opened.map(link => new URL(link).searchParams.get('folder'))).toEqual([expect.stringContaining('gift-cards')])
    })
  })
})
