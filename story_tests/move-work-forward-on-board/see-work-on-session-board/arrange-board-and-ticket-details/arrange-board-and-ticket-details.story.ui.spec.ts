/**
 * Arrange Board And Ticket Details at the browser tier: the scenarios whose behaviour lives only in the board app.
 *
 * Scenarios: story_tests/move-work-forward-on-session-board/see-work-on-session-board/arrange-board-and-ticket-details/arrange_board_and_ticket_details_story.test.md. The Python tiers replay the rest from arrange-board-and-ticket-details.story.shared.py.
 *
 * Each scenario runs against the board app built and served on the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts) with its real cdd server, as the board app's own Playwright specs do.
 * A Given seeds the fixture project's `.sessions/`, where the board reads it; a When does what the person does on the
 * page; a Then reads what the person sees.
 */

import { existsSync } from 'node:fs'
import { join } from 'node:path'

import { card, catchFilesAppLinks, DISCOVERY_FIDELITIES, expect, fixtureRoot, openBoard, openCard, openCardOf, openFilesOf, openReportOf, resetSessions, seedActive, test } from '../../../../space/kanban/app/tests/story-ui'
import type { Page } from '../../../../space/kanban/app/tests/story-ui'

const PAGE_HEIGHT = 900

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
// The active ticket's story map help, from its tile in the details, as its ? opens it.
const openHelpOf = (page: Page) => page.locator('.details-body [data-tile="stories-story-map"]').getByRole('button', { name: /^Help for/ }).click()

test.beforeEach(() => resetSessions(fixtureRoot))
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Arrange Board And Details', () => {
  test.describe('Give the board more height', () => {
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

  test.describe('Keep both regions open', () => {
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

  test.describe('Open with the board over the whole page', () => {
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

  test.describe('Expand one region and show both again', () => {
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

test.describe('Display Ticket Details', () => {
  test.describe('Show the active ticket with no card pressed', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
    })

    test('Then the details show Checkout flow', async ({ page }) => {
      await expect(page.locator('.details-title h2')).toHaveText('Checkout flow')
    })
  })

  test.describe('Show main when no other ticket is opened', () => {
    test.beforeEach(async ({ page }) => {
      seedActive('')
      await openBoard(page)
    })

    test('Then the details show main', async ({ page }) => {
      await expect(page.locator('.details-title h2')).toHaveText('main')
    })
  })

  test.describe('Say another session must be activated to act on a locked ticket', () => {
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

test.describe('Expand Ticket From Empty Area', () => {
  test.describe("Expand one ticket's card at a time", () => {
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

  test.describe('Open a card on the fidelity of a pressed segment', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await card(page, 'billing-report').getByRole('button', { name: /practices-stories-stories-story-map/ }).first().click()
    })

    test("Then billing-report's card is expanded with the story_map tile's action bar open", async ({ page }) => {
      await expect(openCard(page, 'billing-report').locator('[data-tile="stories-story-map"] .expansion')).toBeVisible()
    })
  })

  // Scenarios: arrange_board_and_ticket_details_story.test.md, story Expand Ticket From Empty Area; one test per scenario.
  test('Expand a card from an empty area', async ({ page }) => {
    await openBoard(page)
    await expect(openCard(page, 'checkout-flow')).toHaveCount(0)
    await card(page, 'checkout-flow').getByRole('button', { name: 'Show Checkout flow' }).click({ position: { x: 4, y: 4 } })
    await expect(openCard(page, 'checkout-flow').locator('[data-tile]')).toHaveCount(DISCOVERY_FIDELITIES.length)
    await expect(page.locator('.details-title h2')).toHaveText('Checkout flow')
  })

  // The card's own controls each do their work without opening the card. The scenario names the stories tile; a
  // collapsed card holds no tiles, and its segments open the card on purpose (Open a card on the fidelity of a pressed
  // segment), so this presses the card's folder control, which opens the Files app on the card's fidelities.
  test("Leave a card's controls to do their own work", async ({ page }) => {
    const links = await catchFilesAppLinks(page)
    await openBoard(page)
    await openFilesOf(page, 'checkout-flow')
    await expect.poll(async () => (await links()).length).toBe(1)
    await expect(openCard(page, 'checkout-flow')).toHaveCount(0)
  })
})

test.describe('Set Stage WIP Limit', () => {
  test.describe('Change nothing for a limit that is not a whole number', () => {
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

test.describe('Arrange Side Panel', () => {
  test.describe("Set a panel's width", () => {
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

  test.describe('Expand one panel at a time', () => {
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

  test.describe('Close a side panel', () => {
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

  test.describe("Keep the columns' width when a panel opens", () => {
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
