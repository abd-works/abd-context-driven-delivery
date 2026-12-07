/**
 * Choose And Hand Off Session at the browser tier: the scenarios whose behaviour lives only in the board app.
 *
 * Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/choose-and-hand-off-session/choose_and_hand_off_session_story.test.md. The Python tiers replay the rest from choose-and-hand-off-session.story.shared.py.
 *
 * Each scenario runs against the board app built and served on the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts) with its real cdd server, as the board app's own Playwright specs do.
 * A Given seeds the fixture project's `.sessions/`, where the board reads it; a When does what the person does on the
 * page; a Then reads what the person sees.
 */

import { card, catchFilesAppLinks, connectChat, dragCard, expect, fixtureRoot, openBoard, openCardOf, openFilesOf, resetSessions, test, turnOffActiveSessionOnly, waitForChat } from '../../../../space/kanban/app/tests/story-ui'

test.beforeEach(() => resetSessions(fixtureRoot))
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Restrict Actions To Active Session', () => {
  const chat = connectChat('see-work-chat', 'See work chat')

  test.describe('Lock tickets that are not the active session', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await waitForChat(page, chat)
      await expect(page.getByRole('switch', { name: 'Active session only' })).toBeChecked()
      await card(page, 'billing-report').getByRole('button', { name: 'Show Billing report' }).click({ position: { x: 4, y: 4 } })
    })

    test("Then billing-report's Run next, Run, practice switches, Split, and Handoff are off", async ({ page }) => {
      const billing = card(page, 'billing-report')
      const opened = await openCardOf(page, 'billing-report')
      await opened.locator('.tile-name').first().click()
      const controls = [billing.getByRole('button', { name: /^Run next/ }).first(), opened.getByRole('button', { name: 'Run', exact: true }).first(), page.getByRole('switch', { name: 'Disable UX for Billing report' }), billing.getByRole('button', { name: 'Split' }).first(), billing.getByRole('button', { name: 'Handoff' }).first()]
      for (const control of controls) await expect(control).toBeDisabled()
    })

    test("And billing-report's Run next says Activate this session to run its next step", async ({ page }) => {
      await expect(card(page, 'billing-report').getByRole('button', { name: /^Run next/ }).first()).toHaveAttribute('title', 'Activate this session to run its next step')
    })

    test("And checkout-flow's actions stay on", async ({ page }) => {
      await expect(card(page, 'checkout-flow').getByRole('button', { name: 'Handoff' }).first()).toBeEnabled()
    })
  })

  test.describe('Keep information and moves open on a locked ticket', () => {
    let links: () => Promise<URL[]>

    test.beforeEach(async ({ page }) => {
      links = await catchFilesAppLinks(page)
      await openBoard(page)
      await openFilesOf(page, 'billing-report')
    })

    test("Then the Files app opens on billing-report's files", async () => {
      await expect.poll(async () => (await links()).map(url => url.searchParams.get('files'))).toEqual(['billing-report'])
    })

    test.describe('the Person moves billing-report to Specification', () => {
      test.beforeEach(async ({ page }) => {
        const specification = page.locator('.board-column[data-column="Specification"] .card-list').first()
        await specification.scrollIntoViewIfNeeded()
        await dragCard(page, card(page, 'billing-report'), specification)
      })

      test('Then billing-report moves to Specification', async ({ page }) => {
        await expect(page.locator('.board-column[data-column="Specification"] [data-ticket="billing-report"]')).toBeVisible({ timeout: 8_000 })
      })

      test('And Activate stays on for billing-report', async ({ page }) => {
        await expect(card(page, 'billing-report').getByRole('button', { name: 'Activate' }).first()).toBeEnabled()
      })
    })
  })

  test.describe('Unlock every ticket', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await waitForChat(page, chat)
      await turnOffActiveSessionOnly(page)
    })

    test("Then billing-report's actions are on like the active ticket's", async ({ page }) => {
      await expect(card(page, 'billing-report').getByRole('button', { name: 'Handoff' }).first()).toBeEnabled()
      await expect(card(page, 'billing-report').getByRole('button', { name: /^Run next/ }).first()).toBeEnabled()
    })
  })
})
