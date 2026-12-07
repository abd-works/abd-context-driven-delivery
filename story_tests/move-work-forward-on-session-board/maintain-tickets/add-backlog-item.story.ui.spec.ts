/**
 * Add Backlog Item at the browser tier: the scenarios, and the Thens of the Python tiers' scenarios, that only the
 * board app's page shows.
 *
 * Scenarios: story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md. The Python tiers replay the rest from maintain-tickets.story.shared.py.
 *
 * Each scenario runs against the board app built and served on the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts) with its real cdd server. A Given seeds the fixture project's
 * `.sessions/` or its git checkout; a chat is `FakeChat`, which checks in through the board's server as the cdd-board
 * mod does. A dialog that would commit, push, or merge is read and then cancelled, because the fixture's checkout is
 * shared by every later spec.
 */

import { backlogCards, expect, fixtureRoot, openBoard, resetSessions, test, toast } from '../../../space/kanban/app/tests/story-ui'

test.beforeEach(() => resetSessions(fixtureRoot))
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Add Backlog Item', () => {
  test.describe('Add an idea to the Backlog', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await page.getByRole('button', { name: 'New backlog ticket' }).click()
      await page.getByRole('textbox', { name: 'Title' }).fill('Gift cards')
      await page.getByRole('textbox', { name: 'Text' }).fill('Sell gift cards.')
      await page.getByRole('button', { name: 'Add', exact: true }).click()
    })

    test('Then Gift cards is selected and the form is closed', async ({ page }) => {
      await expect(page.locator('.details-title h2')).toHaveText('Gift cards')
      await expect(page.getByRole('textbox', { name: 'Title' })).toHaveCount(0)
    })

    test('And a toast says Gift cards added to Backlog', async ({ page }) => {
      await expect(toast(page, 'Gift cards added to Backlog')).toBeVisible()
    })
  })

  test.describe('Keep Add off with no title', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await page.getByRole('button', { name: 'New backlog ticket' }).click()
      await page.getByRole('textbox', { name: 'Text' }).fill('An idea with no title.')
    })

    test('Then Add stays off', async ({ page }) => {
      await expect(page.getByRole('button', { name: 'Add', exact: true })).toBeDisabled()
    })

    test('And no backlog item is written', async ({ page }) => {
      await expect(backlogCards(page)).toHaveCount(1)
    })
  })
})
