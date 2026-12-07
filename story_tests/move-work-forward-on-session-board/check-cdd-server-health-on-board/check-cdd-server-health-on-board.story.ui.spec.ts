/**
 * Check CDD Server Health On Board at the browser tier: the scenarios whose behaviour lives only in the board app.
 *
 * Scenarios: story_tests/move-work-forward-on-session-board/check-cdd-server-health-on-board/check_cdd_server_health_on_board_story.test.md.
 *
 * Each scenario runs against the board app built and served on the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts) with its real cdd server, as the board app's own Playwright specs do.
 * A Given seeds the fixture project's `.sessions/`, where the board reads it; a When does what the person does on the
 * page; a Then reads what the person sees.
 *
 * Left out here: Update Board And CDD's "Install the board again" and "Say why the board's install failed" (an install really runs npm install
 * and build in the board's folder; board-client.spec drives the page with the install's answer given), "Keep the newer board when an older read answers late" (a browser cannot hold one answer back;
 * board-client.spec drives the page's reads in order), and "Find the board from a chat" and "Name the active ticket on
 * the chat's status line" (the cdd-board mod in harness/chat-ui, not the board app, does them).
 */

import { join } from 'node:path'

import { card, expect, fixtureRoot, openBoard, resetSessions, restartEverythingOn, startBoard, stopBoardServerOn, test, toast } from '../../../space/kanban/app/tests/story-ui'

// billing-report's latest session log line, a day after the fixture's own.
const BROKEN_BOARD_PORT = 8782
// A board an install stops and starts again, and how long that install runs between the two.
const RESTARTED_BOARD_PORT = 8783
const INSTALL_SECONDS = 4

test.beforeEach(() => resetSessions(fixtureRoot))
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Display Board Server Health', () => {
  test.describe('Say the cdd server is not connected', () => {
    // A board of its own whose cdd cannot start, because the program it names does not exist.
    let stop: () => void = () => undefined

    test.beforeEach(async ({ page }) => {
      const board = await startBoard(BROKEN_BOARD_PORT, { CDD_PYTHON: join(fixtureRoot, 'no-such-python.exe') })
      stop = board.stop
      await page.goto(board.url)
    })

    test.afterEach(() => stop())

    // The scenario words it "The cdd server is not connected"; the band says the cdd server is not answering, and how to
    // start it again.
    test('Then a band across the top of the page says The cdd server is not connected', async ({ page }) => {
      await expect(page.locator('.band-failure')).toContainText('The cdd server is not answering', { timeout: 15_000 })
    })

    test('And the header offers Update', async ({ page }) => {
      await expect(page.getByRole('button', { name: 'Update' })).toBeVisible({ timeout: 15_000 })
    })
  })

  test.describe('Show a failing tool in a toast', () => {
    // The Person adds a child titled Billing report to checkout-flow: billing-report is a ticket already.
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await card(page, 'checkout-flow').getByRole('button', { name: 'Add child' }).first().click()
      await page.getByLabel('Child title').fill('Billing report')
      await page.getByLabel('Child title').press('Enter')
    })

    test("Then a toast says cdd ticket.add_child failed: TicketNameTakenError: a ticket named billing-report already exists; give 'Billing report' another title", async ({ page }) => {
      await expect(toast(page, "cdd ticket.add_child failed: TicketNameTakenError: a ticket named billing-report already exists; give 'Billing report' another title").first()).toBeVisible({ timeout: 8_000 })
    })

    test('But no band says the cdd server is lost', async ({ page }) => {
      await expect(toast(page, /ticket\.add_child failed/).first()).toBeVisible({ timeout: 8_000 })
      await expect(page.locator('.band-failure')).toHaveCount(0)
    })
  })

  test.describe("Start the board's server again after an install stops it", () => {
    // A board of its own, so the install's stop reaches neither the run's board nor a person's.
    let board: { url: string; stop: () => void } = { url: '', stop: () => undefined }
    let install: Promise<string> = Promise.resolve('')

    test.beforeEach(async ({ page }) => {
      board = await startBoard(RESTARTED_BOARD_PORT)
      await page.goto(board.url)
      await expect(page.locator('.board-column').first()).toBeVisible({ timeout: 40_000 })
      install = restartEverythingOn(RESTARTED_BOARD_PORT, INSTALL_SECONDS)
    })

    test.afterEach(async () => {
      await install.catch(() => '')
      board.stop()
      await stopBoardServerOn(RESTARTED_BOARD_PORT)
    })

    test('Then a band says the session board server is not answering while the install runs', async ({ page }) => {
      await expect(page.locator('.band-failure')).toContainText('The session board server is not answering', { timeout: 8_000 })
    })

    test('And the board shows its tickets again once the install is done', async ({ page }) => {
      await expect(page.locator('.band-failure')).toContainText('The session board server is not answering', { timeout: 8_000 })
      await install
      await expect(page.locator('.band-failure')).toHaveCount(0, { timeout: 15_000 })
      await expect(card(page, 'checkout-flow').first()).toBeVisible()
    })

    test('And the Person can add a child to a ticket on it again', async ({ page }) => {
      await install
      await expect(page.locator('.band-failure')).toHaveCount(0, { timeout: 15_000 })
      await card(page, 'checkout-flow').getByRole('button', { name: 'Add child' }).first().click()
      await page.getByLabel('Child title').fill('Pet visits')
      await page.getByLabel('Child title').press('Enter')
      await expect(card(page, 'checkout-flow').locator('[data-child="pet-visits"]').first()).toBeVisible({ timeout: 15_000 })
    })
  })
})
