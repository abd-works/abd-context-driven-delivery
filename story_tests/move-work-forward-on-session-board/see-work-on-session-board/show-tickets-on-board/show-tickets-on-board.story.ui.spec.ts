/**
 * Show Tickets On Board at the browser tier: the scenarios whose behaviour lives only in the board app.
 *
 * Scenarios: story_tests/move-work-forward-on-session-board/see-work-on-session-board/show-tickets-on-board/show_tickets_on_board_story.test.md. The Python tiers replay the rest from show-tickets-on-board.story.shared.py.
 *
 * Each scenario runs against the board app built and served on the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts) with its real cdd server, as the board app's own Playwright specs do.
 * A Given seeds the fixture project's `.sessions/`, where the board reads it; a When does what the person does on the
 * page; a Then reads what the person sees.
 */

import { basename, join } from 'node:path'

import { ACCENT, BOARD_POST_HEADERS, card, DISCOVERY_FIDELITIES, expect, fixtureRoot, generatedLine, openBoard, openReportOf, resetSessions, test, toast, validatedLine, writeInto, writeSession } from '../../../../space/kanban/app/tests/story-ui'
import type { Page } from '../../../../space/kanban/app/tests/story-ui'

const ACTIVE_BORDER = '3px'

test.beforeEach(() => resetSessions(fixtureRoot))
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Open Board', () => {
  test.describe('Open the board on a project', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
    })

    // The header names the project by its folder's name, wherever the fixture project is kept (BOARD_FIXTURE_ROOT).
    test(`Then the header reads ${basename(fixtureRoot)} · 10 tickets · active: Checkout flow`, async ({ page }) => {
      await expect(page.locator('.header-meta')).toHaveText(`${basename(fixtureRoot)} · 10 tickets · active: Checkout flow`)
    })

    test('And the session board reads the board again every two seconds', async ({ page }) => {
      writeSession(fixtureRoot, { name: 'pet-visits', title: 'Pet visits' })
      await expect(card(page, 'pet-visits')).toBeVisible({ timeout: 4_000 })
    })
  })
})

test.describe('Display Board', () => {
  test.describe("Show the other tickets when one ticket's session file does not read", () => {
    const notice = (page: Page) => page.getByRole('alert', { name: 'Session files not read' })

    test.beforeEach(async ({ page }) => {
      writeInto(join(fixtureRoot, '.sessions', 'broken', 'session.json'), '{broken')
      await openBoard(page)
    })

    test('Then billing-report shows on the board', async ({ page }) => {
      await expect(notice(page)).toBeVisible()
      await expect(card(page, 'billing-report').first()).toBeVisible()
    })

    test('And no column shows broken', async ({ page }) => {
      await expect(notice(page)).toBeVisible()
      await expect(card(page, 'broken')).toHaveCount(0)
    })

    test('And the board names .sessions/broken/session.json as a file it could not read, with what is wrong in it', async ({ page }) => {
      await expect(notice(page)).toContainText(/\.sessions\/broken\/session\.json was not read.*is not a readable JSON object \(Expecting property name enclosed in double quotes: line 1 column 2 \(char 1\)\)/)
    })

    test('But no band says the cdd server is not answering', async ({ page }) => {
      await expect(notice(page)).toBeVisible()
      await expect(page.locator('.band-failure').filter({ hasText: 'not answering' })).toHaveCount(0)
    })
  })

  test.describe('Announce a ticket that moved', () => {
    test.beforeEach(async ({ page, request }) => {
      await openBoard(page)
      await expect(card(page, 'move-me')).toBeVisible()
      await request.post('/api/ticket/move-me/move-next', { headers: BOARD_POST_HEADERS })
    })

    test('Then a toast says Move me moved to Discovery · Done', async ({ page }) => {
      await expect(toast(page, 'Move me moved to Discovery · Done')).toBeVisible({ timeout: 8_000 })
    })
  })

  test.describe('Announce a fidelity done', () => {
    test.beforeEach(async ({ page, request }) => {
      writeSession(fixtureRoot, { name: 'billing-report', title: 'Billing report', log: [generatedLine('stories', 'story_map')] })
      await openBoard(page)
      await expect(card(page, 'billing-report')).toBeVisible()
      // A clean validate written to the log, then a cdd tool call, which the board reads the board again after.
      writeSession(fixtureRoot, { name: 'billing-report', title: 'Billing report', log: [generatedLine('stories', 'story_map'), validatedLine('Stories', 'story_map')] })
      await request.post('/api/fidelity-progress/billing-report/stories-story-map/report', { headers: BOARD_POST_HEADERS, data: {} })
    })

    test('Then a toast says stories-story-map done on billing-report', async ({ page }) => {
      await expect(toast(page, 'stories-story-map done on billing-report')).toBeVisible({ timeout: 8_000 })
    })
  })
})

test.describe('Display Ticket Card', () => {
  test.describe("Draw the card's title, age, and fidelity segments", () => {
    test.beforeEach(async ({ page }) => {
      // checkout-flow was last worked on at 2026-11-01T10:00:00Z, the fixture's stamp; the page is opened 13 hours later.
      await page.clock.setFixedTime(new Date('2026-11-01T23:00:00Z'))
      await openBoard(page)
    })

    test('Then the card reads Checkout flow and 13 hours ago', async ({ page }) => {
      await expect(card(page, 'checkout-flow').locator('.ticket-title-line .ticket-title').first()).toHaveText('Checkout flow')
      await expect(card(page, 'checkout-flow').locator('.ticket-meta').first()).toHaveText('13 hours ago')
    })

    test('And it shows one segment for each enabled Discovery fidelity, the story_map segment in the violations colour and the rest dim', async ({ page }) => {
      const segments = card(page, 'checkout-flow').locator('.segments').first().locator('.segment')
      await expect(segments).toHaveCount(DISCOVERY_FIDELITIES.length)
      const opacities = await segments.evaluateAll(shown => shown.map(segment => Number(getComputedStyle(segment).opacity)))
      expect([opacities[0]! > opacities[1]!, opacities.slice(1).every(opacity => opacity === opacities[1])]).toEqual([true, true])
    })

    test('And a violations link on the card opens the report', async ({ page }) => {
      await openReportOf(page, 'checkout-flow')
      await expect(page.locator('[data-panel="report"]')).toBeVisible()
    })
  })

  test.describe('Outline the active ticket', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
    })

    test('Then the checkout-flow card has a thick orange outline', async ({ page }) => {
      await expect(card(page, 'checkout-flow')).toHaveCSS('border-top-width', ACTIVE_BORDER)
      await expect(card(page, 'checkout-flow')).toHaveCSS('border-top-color', ACCENT)
    })
  })
})
