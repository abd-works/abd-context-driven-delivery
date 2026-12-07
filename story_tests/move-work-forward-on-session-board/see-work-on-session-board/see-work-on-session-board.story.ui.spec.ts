/**
 * See Work On Session Board at the browser tier: the scenarios whose behaviour lives only in the board app.
 *
 * Scenarios: story_tests/move-work-forward-on-session-board/see-work-on-session-board/show-tickets-on-board/show_tickets_on_board_story.test.md and story_tests/move-work-forward-on-session-board/see-work-on-session-board/arrange-board-and-ticket-details/arrange_board_and_ticket_details_story.test.md; Restrict Actions To Active Session is in story_tests/move-work-forward-on-session-board/steer-ticket-sessions/activate-and-move-ticket-sessions/activate_and_move_ticket_sessions_story.test.md. The Python tiers replay
 * the rest from see-work-on-session-board.story.shared.py.
 *
 * Each scenario runs against the board app built and served on the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts) with its real cdd server, as the board app's own Playwright specs do.
 * A Given seeds the fixture project's `.sessions/`, where the board reads it; a When does what the person does on the
 * page; a Then reads what the person sees.
 *
 * Display Board Server Health's scenarios "Say the cdd server is not connected" and "Show a failing tool in a toast" run
 * here too, though their scenarios are in
 * story_tests/move-work-forward-on-session-board/check-cdd-server-health-on-board/check_cdd_server_health_on_board_story.test.md.
 *
 * Left out here: Update Board And CDD's "Install the board again" and "Say why the board's install failed" (an install really runs npm install
 * and build in the board's folder; board-client.spec drives the page with the install's answer given), "Keep the newer board when an older read answers late" (a browser cannot hold one answer back;
 * board-client.spec drives the page's reads in order), and "Find the board from a chat" and "Name the active ticket on
 * the chat's status line" (the cdd-board mod in harness/chat-ui, not the board app, does them).
 */
import { existsSync } from 'node:fs'
import { join } from 'node:path'

import { catchFilesAppLinks, ACCENT, BOARD_POST_HEADERS, card, dragCard, expect, FakeChat, fixtureRoot, generatedLine, openBoard, openCard, openCardOf, resetSessions, restartEverythingOn, seedActive, startBoard, stopBoardServerOn, test, toast, turnOffActiveSessionOnly, validatedLine, waitForChat, writeInto, writeSession } from '../../../space/kanban/app/tests/story-ui'
import type { Page } from '../../../space/kanban/app/tests/story-ui'

const PAGE_HEIGHT = 900
// billing-report's latest session log line, a day after the fixture's own.
const BROKEN_BOARD_PORT = 8782
// A board an install stops and starts again, and how long that install runs between the two.
const RESTARTED_BOARD_PORT = 8783
const INSTALL_SECONDS = 4
const ACTIVE_BORDER = '3px'
const DISCOVERY_FIDELITIES = ['stories-story-map', 'ddd-bounded-context', 'ux-ia', 'clean-engineering-modules', 'bdd-behavior']

const region = (page: Page, name: 'board' | 'details') => page.locator(`.${name}-region`)
const heightOf = async (page: Page, name: 'board' | 'details') => (await region(page, name).boundingBox())!.height

async function resizeBoardTo(page: Page, wanted: number): Promise<void> {
  const grip = (await page.locator('.grip').boundingBox())!
  const distance = wanted - (await heightOf(page, 'board'))
  await page.mouse.move(grip.x + 200, grip.y + grip.height / 2)
  await page.mouse.down()
  await page.mouse.move(grip.x + 200, grip.y + grip.height / 2 + distance, { steps: 4 })
  await page.mouse.up()
}

async function resizePanelTo(page: Page, kind: string, wanted: number): Promise<void> {
  const panel = (await page.locator(`[data-panel="${kind}"]`).boundingBox())!
  await page.mouse.move(panel.x + 1, 400)
  await page.mouse.down()
  await page.mouse.move(panel.x + 1 - (wanted - panel.width), 400, { steps: 4 })
  await page.mouse.up()
}

const openFilesOf = (page: Page, ticket: string) => card(page, ticket).getByRole('button', { name: 'files', exact: true }).first().click()
const openReportOf = (page: Page, ticket: string) => card(page, ticket).locator('.card-violations').click()
// The active ticket's story map help, from its tile in the details, as its ? opens it.
const openHelpOf = (page: Page) => page.locator('.details-body [data-tile="stories-story-map"]').getByRole('button', { name: /^Help for/ }).click()

test.beforeEach(() => resetSessions(fixtureRoot))
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Open Board', () => {  // id:st-tq270i
  test.describe('Open the board on a project', () => {  // id:sc-a1q97p
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
    })

    test('Then the header reads cdd-board-surface-fixture · 10 tickets · active: Checkout flow', async ({ page }) => {
      await expect(page.locator('.header-meta')).toHaveText('cdd-board-surface-fixture · 10 tickets · active: Checkout flow')
    })

    test('And the session board reads the board again every two seconds', async ({ page }) => {
      writeSession(fixtureRoot, { name: 'pet-visits', title: 'Pet visits' })
      await expect(card(page, 'pet-visits')).toBeVisible({ timeout: 4_000 })
    })
  })
})

test.describe('Display Board Server Health', () => {  // id:st-jsn7md
  test.describe('Say the cdd server is not connected', () => {  // id:sc-037bgz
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

  test.describe('Show a failing tool in a toast', () => {  // id:sc-ua9w1s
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

  test.describe("Start the board's server again after an install stops it", () => {  // id:sc-maeejw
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

test.describe('Display Board', () => {  // id:st-r14sv5
  test.describe("Show the other tickets when one ticket's session file does not read", () => {  // id:sc-yjgi1t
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

  test.describe('Announce a ticket that moved', () => {  // id:sc-xc0qu5
    test.beforeEach(async ({ page, request }) => {
      await openBoard(page)
      await expect(card(page, 'move-me')).toBeVisible()
      await request.post('/api/ticket/move-me/move-next', { headers: BOARD_POST_HEADERS })
    })

    test('Then a toast says Move me moved to Discovery · Done', async ({ page }) => {
      await expect(toast(page, 'Move me moved to Discovery · Done')).toBeVisible({ timeout: 8_000 })
    })
  })

  test.describe('Announce a fidelity done', () => {  // id:sc-ogllbd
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

test.describe('Arrange Board And Details', () => {  // id:st-2st2ef
  test.describe('Give the board more height', () => {  // id:sc-4fpd7p
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await resizeBoardTo(page, 300)
    })

    test('Then the board region is 300 pixels high and the details take the rest', async ({ page }) => {
      const details = (await region(page, 'details').boundingBox())!
      const main = (await page.locator('.board-main').boundingBox())!
      expect([await heightOf(page, 'board'), Math.round(details.y + details.height)]).toEqual([300, Math.round(main.y + main.height)])
    })
  })

  test.describe('Keep both regions open', () => {  // id:sc-70hhme
    // The page is the main region the board and the details share, so the band over it is added to the window.
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      const main = await page.locator('.board-main').evaluate(element => element.clientHeight)
      await page.setViewportSize({ width: 1600, height: PAGE_HEIGHT + (PAGE_HEIGHT - main) })
      await resizeBoardTo(page, 10)
    })

    test('Then the board region stays 160 pixels high', async ({ page }) => {
      expect(await heightOf(page, 'board')).toBe(160)
    })

    test.describe('the Person resizes the board to 5000 pixels', () => {
      test.beforeEach(async ({ page }) => {
        await resizeBoardTo(page, 5000)
      })

      // The largest board leaves the details 160 pixels and the header 90 of the page's main region.
      test('Then the board region stops at 650 pixels, so the details stay open', async ({ page }) => {
        expect(await heightOf(page, 'board')).toBe(650)
      })
    })
  })

  test.describe('Open with the board over the whole page', () => {  // id:sc-33a5u3
    test.beforeEach(async ({ page }) => {
      await page.goto('/')
      await expect(page.locator('.board-column').first()).toBeVisible({ timeout: 20_000 })
    })

    test('Then the board takes the whole page', async ({ page }) => {
      await expect(page.getByRole('button', { name: 'Collapse board' })).toBeVisible()
    })

    test('And the details are collapsed until the Person collapses the board', async ({ page }) => {
      await expect(region(page, 'details')).toHaveCount(0)
    })
  })

  test.describe('Expand one region and show both again', () => {  // id:sc-h00wlj
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await page.getByRole('button', { name: 'Expand board' }).click()
    })

    test('Then the board takes the whole page', async ({ page }) => {
      await expect(region(page, 'details')).toHaveCount(0)
    })

    test.describe('the Person collapses the board', () => {
      test.beforeEach(async ({ page }) => {
        await page.getByRole('button', { name: 'Collapse board' }).click()
      })

      test('Then the board and the details share the page again', async ({ page }) => {
        await expect(region(page, 'board').and(page.locator(':visible'))).toHaveCount(1)
        await expect(region(page, 'details')).toBeVisible()
      })
    })
  })
})

test.describe('Display Ticket Card', () => {  // id:st-is406m
  test.describe("Draw the card's title, age, and fidelity segments", () => {  // id:sc-rt9o4k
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

  test.describe('Outline the active ticket', () => {  // id:sc-jjurc8
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
    })

    test('Then the checkout-flow card has a thick orange outline', async ({ page }) => {
      await expect(card(page, 'checkout-flow')).toHaveCSS('border-top-width', ACTIVE_BORDER)
      await expect(card(page, 'checkout-flow')).toHaveCSS('border-top-color', ACCENT)
    })
  })
})

test.describe('Display Ticket Details', () => {  // id:st-y0wg8c
  test.describe('Show the active ticket with no card pressed', () => {  // id:sc-9563p0
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
    })

    test('Then the details show Checkout flow', async ({ page }) => {
      await expect(page.locator('.details-title h2')).toHaveText('Checkout flow')
    })
  })

  test.describe('Show main when no other ticket is opened', () => {  // id:sc-vnfmbe
    test.beforeEach(async ({ page }) => {
      seedActive('')
      await openBoard(page)
    })

    test('Then the details show main', async ({ page }) => {
      await expect(page.locator('.details-title h2')).toHaveText('main')
    })
  })

  test.describe('Say another session must be activated to act on a locked ticket', () => {  // id:sc-v5wfiu
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await expect(page.getByRole('switch', { name: 'Active session only' })).toBeChecked()
      await card(page, 'billing-report').getByRole('button', { name: 'Show Billing report' }).click({ position: { x: 4, y: 4 } })
    })

    test('Then the details say Activate this session to run actions', async ({ page }) => {
      await expect(page.locator('.details-bar')).toContainText('Activate this session to run actions')
    })
  })
})

test.describe('Expand Ticket From Empty Area', () => {  // id:st-f19mul
  test.describe("Expand one ticket's card at a time", () => {  // id:sc-slsaat
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await openCardOf(page, 'checkout-flow')
      await openCardOf(page, 'billing-report')
    })

    test("Then billing-report's card is expanded with a tile for each enabled Discovery fidelity", async ({ page }) => {
      await expect(openCard(page, 'billing-report').locator('[data-tile]')).toHaveCount(DISCOVERY_FIDELITIES.length)
    })

    test("And checkout-flow's card is closed", async ({ page }) => {
      await expect(openCard(page, 'checkout-flow')).toHaveCount(0)
    })
  })

  test.describe('Open a card on the fidelity of a pressed segment', () => {  // id:sc-jc52kg
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await card(page, 'billing-report').getByRole('button', { name: /practices-stories-stories-story-map/ }).first().click()
    })

    test("Then billing-report's card is expanded with the story_map tile's action bar open", async ({ page }) => {
      await expect(openCard(page, 'billing-report').locator('[data-tile="stories-story-map"] .expansion')).toBeVisible()
    })
  })

  // Scenarios: arrange_board_and_ticket_details_story.test.md, story Expand Ticket From Empty Area; one test per scenario.
  test('Expand a card from an empty area', async ({ page }) => {  // id:sc-9j9br9
    await openBoard(page)
    await expect(openCard(page, 'checkout-flow')).toHaveCount(0)
    await card(page, 'checkout-flow').getByRole('button', { name: 'Show Checkout flow' }).click({ position: { x: 4, y: 4 } })
    await expect(openCard(page, 'checkout-flow').locator('[data-tile]')).toHaveCount(DISCOVERY_FIDELITIES.length)
    await expect(page.locator('.details-title h2')).toHaveText('Checkout flow')
  })

  // The card's own controls each do their work without opening the card. The scenario names the stories tile; a
  // collapsed card holds no tiles, and its segments open the card on purpose (Open a card on the fidelity of a pressed
  // segment), so this presses the card's folder control, which opens the Files app on the card's fidelities.
  test("Leave a card's controls to do their own work", async ({ page }) => {  // id:sc-f7nc43
    const links = await catchFilesAppLinks(page)
    await openBoard(page)
    await openFilesOf(page, 'checkout-flow')
    await expect.poll(async () => (await links()).length).toBe(1)
    await expect(openCard(page, 'checkout-flow')).toHaveCount(0)
  })
})

test.describe('Set Stage WIP Limit', () => {  // id:st-0sbk95
  test.describe('Change nothing for a limit that is not a whole number', () => {  // id:sc-qz1phd
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await page.getByRole('button', { name: 'WIP limit for Discovery is 3. Edit' }).click()
      await page.getByRole('spinbutton', { name: 'WIP limit for Discovery' }).focus()
      await page.keyboard.press('Control+A')
      await page.keyboard.type('many')
      await page.keyboard.press('Enter')
    })

    test('Then Discovery still shows the limit 3', async ({ page }) => {
      await expect(page.getByRole('button', { name: 'WIP limit for Discovery is 3. Edit' })).toBeVisible()
    })

    test('But no limit is saved', () => {
      expect(existsSync(join(fixtureRoot, '.sessions', '_board.json'))).toBe(false)
    })
  })
})

test.describe('Arrange Side Panel', () => {  // id:st-7qq5z5
  test.describe("Set a panel's width", () => {  // id:sc-s1reap
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await openHelpOf(page)
      await expect(page.locator('[data-panel="help"]')).toBeVisible()
      await resizePanelTo(page, 'help', 700)
    })

    test('Then the help panel is 700 pixels wide', async ({ page }) => {
      expect((await page.locator('[data-panel="help"]').boundingBox())!.width).toBe(700)
    })

    test.describe('the Person narrows the help panel to 10 pixels', () => {
      test.beforeEach(async ({ page }) => {
        await resizePanelTo(page, 'help', 10)
      })

      test('Then the help panel stops at 360 pixels', async ({ page }) => {
        expect((await page.locator('[data-panel="help"]').boundingBox())!.width).toBe(360)
      })
    })
  })

  test.describe('Expand one panel at a time', () => {  // id:sc-ps8025
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await openReportOf(page, 'checkout-flow')
      await openHelpOf(page)
      await page.getByRole('button', { name: 'Expand report' }).click()
      await page.getByRole('button', { name: 'Expand help' }).click()
    })

    test("Then the help panel takes the board's width less the other open panels", async ({ page }) => {
      const help = (await page.locator('[data-panel="help"]').boundingBox())!.width
      const report = (await page.locator('[data-panel="report"]').boundingBox())!.width
      expect(Math.round(help + report)).toBe(1600)
    })

    test('And the report panel is no longer expanded', async ({ page }) => {
      await expect(page.getByRole('button', { name: 'Expand report' })).toBeVisible()
    })
  })

  test.describe('Close a side panel', () => {  // id:sc-pbkhpi
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await openReportOf(page, 'checkout-flow')
      await expect(page.locator('[data-panel="report"]')).toBeVisible()
      await page.getByRole('button', { name: 'Close report' }).click()
    })

    test('Then no side panel is open', async ({ page }) => {
      await expect(page.locator('[data-panel]')).toHaveCount(0)
    })
  })

  test.describe("Keep the columns' width when a panel opens", () => {  // id:sc-7ldn9n
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await openReportOf(page, 'checkout-flow')
      await expect(page.locator('[data-panel="report"]')).toBeVisible()
    })

    // The canvas's five columns are 1488 pixels wide together.
    test('Then the columns keep their width and scroll sideways beside the report panel', async ({ page }) => {
      const scrolls = await page.locator('.board-region').evaluate(element => element.scrollWidth > element.clientWidth)
      expect([scrolls, (await page.locator('.column-grid').first().boundingBox())!.width >= 1488]).toEqual([true, true])
    })
  })
})

test.describe('Restrict Actions To Active Session', () => {  // id:st-vgt4y8
  let chat: FakeChat

  test.beforeAll(async ({ playwright, baseURL }) => {
    chat = new FakeChat(await playwright.request.newContext({ baseURL }), 'see-work-chat', 'See work chat')
    await chat.start()
  })

  test.afterAll(() => chat.close())

  test.describe('Lock tickets that are not the active session', () => {  // id:sc-75jon6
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

  test.describe('Keep information and moves open on a locked ticket', () => {  // id:sc-9pq0kq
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

  test.describe('Unlock every ticket', () => {  // id:sc-mxu4lf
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

