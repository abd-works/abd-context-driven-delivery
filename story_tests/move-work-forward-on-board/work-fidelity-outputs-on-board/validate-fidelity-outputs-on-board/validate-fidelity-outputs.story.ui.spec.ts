/**
 * Validate Fidelity Outputs at the browser tier: the scenarios that only the board app's page shows.
 *
 * Scenarios: story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/validate-fidelity-outputs-on-board/validate_fidelity_outputs_on_board_story.test.md. The Python tiers replay
 * the rest from validate-fidelity-outputs.story.shared.py.
 *
 * Each scenario runs against the board app built and served on the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts) with its real cdd server. A Given seeds the fixture project's
 * `.sessions/`, where Validate saves its reports and writes its validate lines; a chat is `FakeChat`, which checks in
 * through the board's server as the cdd-board mod does.
 */

import { card, connectChat, expect, fixtureRoot, openBoard, openBoardWithChat, receivedBy, resetSessions, seedActive, test, waitForChat } from '../../../../space/kanban/app/tests/story-ui'
import type { Locator, Page } from '../../../../space/kanban/app/tests/story-ui'

test.beforeEach(() => resetSessions(fixtureRoot))
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Display Violations Band', () => {
  test.describe("Show the active ticket's violations in a band", () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
    })

    test("Then a band across the page top names checkout-flow's violations", async ({ page }) => {
      await expect(page.getByRole('status', { name: "Active ticket's violations" })).toHaveText('checkout-flow · Discovery · violations: stories-story-map')
    })
  })

  test.describe('Show no band when the active ticket is clean', () => {
    test.beforeEach(async ({ page }) => {
      seedActive('billing-report')
      await openBoard(page)
    })

    test('Then no violations band shows', async ({ page }) => {
      await expect(page.locator('.header-active')).toHaveText('Billing report')
      await expect(page.getByRole('status', { name: "Active ticket's violations" })).toHaveCount(0)
    })
  })
})

test.describe('Validate Fidelity', () => {
  async function openBillingStoryMap(page: Page): Promise<Locator> {
    await card(page, 'billing-report').getByRole('button', { name: 'Show Billing report' }).click({ position: { x: 4, y: 4 } })
    await page.locator('.details-body [data-tile="stories-story-map"] .tile-name').click()
    const bar = page.locator('.details-body [data-tile="stories-story-map"] .expansion')
    await expect(bar).toBeVisible()
    return bar
  }

  test.describe('Send the fidelity to validate', () => {
    const chat = connectChat('validate-chat', 'Validate chat')

    // Opening a ticket shows its own chat at the top, and none while it has none, so the chat is picked with
    // billing-report open, which makes it billing-report's chat.
    test.beforeEach(async ({ page }) => {
      seedActive('billing-report')
      await openBoard(page)
      const bar = await openBillingStoryMap(page)
      await waitForChat(page, chat)
      await bar.getByRole('button', { name: 'validate', exact: true }).click()
    })

    // The command names the ticket's session.json.
    test('Then the chat receives the command /actions-validate stories-story-map', async () => {
      await expect.poll(() => receivedBy(chat)).toContain('/actions-validate stories-story-map session=.sessions/billing-report/session.json')
    })
  })

  test.describe('Keep Validate off with nothing to check', () => {
    const chat = connectChat('validate-chat', 'Validate chat')

    test.beforeEach(async ({ page }) => {
      await openBoardWithChat(page, chat)
    })

    test('Then validate is off', async ({ page }) => {
      await expect((await openBillingStoryMap(page)).getByRole('button', { name: 'validate', exact: true })).toBeDisabled()
    })
  })
})
