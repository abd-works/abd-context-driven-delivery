import { execFileSync } from 'node:child_process'
import { readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

import { expect, test, type Page } from '@playwright/test'

import { fixtureRoot, resetSessions, writeSession } from '../test-utils/fixture-repo'

import { ACCENT, card, openBoard, openCard, openCardOf, openTileBarOf } from './support'

// Close on the active ticket's card, with no chat connected, asks in the Close dialog what to do with its work. A drag
// onto Complete asks the same, but at phone width Complete is off the page.
async function openCloseDialog(page: Page): Promise<void> {
  await card(page, 'checkout-flow').getByRole('button', { name: 'Close' }).first().click()
  await expect(page.getByRole('dialog')).toBeVisible({ timeout: 8_000 })
}

// The signatures carried over from kanban_surface_heavy_spec.py: the surface measured where it landed. These press only
// what changes the view, and this file sorts first, before any spec connects a chat.
const SAME_LINE_PIXELS = 20
const PAGE_FOOTER_PIXELS = 160
// The canvas's stage is 24fr of the 124fr across 1846px less its five 10px gaps, and a stage's card is half of what the stage
// leaves inside.
const CANVAS_STAGE_PIXELS = 347
const CANVAS_CARD_PIXELS = 157
const CANVAS_HEADER_PIXELS = 58

test.describe('the session board on the page', () => {
  test.beforeEach(async ({ page }) => {
    await openBoard(page)
  })

  test.describe('with the board drawn', () => {
    test("should fill the pane's height", async ({ page }) => {
      const lowest = await page.locator('.details-region').boundingBox()
      const root = await page.locator('.board-root').boundingBox()
      expect(root!.height).toBe(900)
      expect(lowest!.y + lowest!.height).toBeGreaterThanOrEqual(900 - PAGE_FOOTER_PIXELS)
    })

    test("should keep a card's controls inside the card", async ({ page }) => {
      const overflowing = await page.locator('.ticket-card').evaluateAll(cards =>
        cards.flatMap(shown => {
          const right = shown.getBoundingClientRect().right
          return [...shown.querySelectorAll('button:not(.card-hit)')].filter(control => control.getBoundingClientRect().right > right).map(control => control.getAttribute('aria-label'))
        }),
      )
      expect(overflowing).toEqual([])
    })

    test("should keep a card's move buttons on one line", async ({ page }) => {
      const wrapped = await page.locator('.card-moves').evaluateAll((lines, tolerance) => lines.filter(line => [...line.children].some(move => Math.abs(move.getBoundingClientRect().top - line.children[0]!.getBoundingClientRect().top) > tolerance)).length, SAME_LINE_PIXELS)
      expect(wrapped).toBe(0)
    })

    test('should keep the sideways scrollbar on screen', async ({ page }) => {
      await page.setViewportSize({ width: 1000, height: 800 })
      const region = page.locator('.board-region')
      const box = await region.boundingBox()
      expect(box!.y + box!.height).toBeLessThanOrEqual(800)
      const hasOverflow = await region.evaluate(element => element.scrollWidth > element.clientWidth)
      expect(hasOverflow).toBe(true)
      await region.evaluate(element => element.scrollTo({ left: 300 }))
      expect(await region.evaluate(element => element.scrollLeft)).toBe(300)
    })

    // Found by the e2e judge pass: Checkout flow's title wrapped as 'Checkou' / 't flow'.
    test("should break a card's title only between words", async ({ page }) => {
      const broken = await page.locator('.ticket-title').evaluateAll(titles =>
        titles.flatMap(title => {
          const text = title.firstChild
          if (!text || text.nodeType !== Node.TEXT_NODE) return []
          const words = [...(text.textContent ?? '').matchAll(/\S+/g)]
          return words
            .filter(word => {
              const range = document.createRange()
              range.setStart(text, word.index!)
              range.setEnd(text, word.index! + word[0].length)
              return new Set([...range.getClientRects()].map(line => Math.round(line.top))).size > 1
            })
            .map(word => word[0])
        }),
      )
      expect(broken).toEqual([])
    })

    test('should draw a card at the canvas width', async ({ page }) => {
      const stage = await page.locator('.board-column[data-column="Discovery"]').boundingBox()
      const shown = await card(page, 'checkout-flow').boundingBox()
      expect(stage!.width).toBeGreaterThanOrEqual(CANVAS_STAGE_PIXELS)
      expect(shown!.width).toBeGreaterThanOrEqual(CANVAS_CARD_PIXELS)
    })
  })

  test.describe('with a card opened', () => {
    test.beforeEach(async ({ page }) => {
      await openCardOf(page, 'checkout-flow')
    })

    test('should show its tiles with no action bar until a tile is pressed', async ({ page }) => {
      await expect(page.locator('.card-open .expansion')).toHaveCount(0)
    })

    test.describe('with a tile pressed on it', () => {
      test('should offer the action list and Run in that tile', async ({ page }) => {
        const bar = await openTileBarOf(openCard(page, 'checkout-flow'))
        await expect(bar.getByRole('combobox', { name: 'Action' })).toBeVisible()
      })
    })

    // Found by the e2e judge pass: an opened card ran past its column's right edge.
    test('should keep the opened card inside its column', async ({ page }) => {
      const opened = await page.locator('.card-open').boundingBox()
      const lanes = await page.locator('.board-column[data-column="Discovery"] .card-lists').boundingBox()
      expect(opened!.x).toBeGreaterThanOrEqual(lanes!.x)
      expect(opened!.x + opened!.width).toBeLessThanOrEqual(lanes!.x + lanes!.width)
    })

    test('should show the whole opened card', async ({ page }) => {
      const opened = await page.locator('.card-open').boundingBox()
      const region = await page.locator('.board-region').boundingBox()
      expect(opened!.y).toBeGreaterThanOrEqual(region!.y)
      expect(opened!.y + opened!.height).toBeLessThanOrEqual(region!.y + region!.height)
      await expect(page.locator('.card-open .card-files').getByRole('button', { name: 'Close' })).toBeVisible()
    })
  })

  test.describe('with the bot lanes on and a card opened in the lowest lane', () => {
    test('should show the whole opened card over the lane, inside its column', async ({ page }) => {
      writeSession(fixtureRoot, { name: 'billing-report', title: 'Billing report', tags: ['bot:History'] })
      await page.reload()
      await page.getByRole('switch', { name: 'Bot lanes' }).check()
      const noBot = page.getByRole('region', { name: 'Lane No bot' })
      const heading = noBot.locator('.lane-name')
      const grid = page.locator('.column-grid').first()
      const placeOf = async () => (await heading.boundingBox())!.y - (await grid.boundingBox())!.y
      const before = await placeOf()
      await openCardOf(page, 'pricing-rules')
      const opened = (await openCard(page, 'pricing-rules').boundingBox())!
      const lists = (await noBot.locator('[data-column="Specification"] .card-lists').boundingBox())!
      const drawn = (await grid.boundingBox())!
      expect(opened.x).toBeGreaterThanOrEqual(lists.x)
      expect(opened.x + opened.width).toBeLessThanOrEqual(lists.x + lists.width)
      expect(opened.y + opened.height).toBeLessThanOrEqual(drawn.y + drawn.height)
      expect(await placeOf()).toBeCloseTo(before, 0)
      resetSessions(fixtureRoot)
    })
  })

  test.describe('with the report panel open', () => {
    test('should open the report beside the board', async ({ page }) => {
      await card(page, 'checkout-flow').locator('.card-violations').click()
      const panel = page.locator('[data-panel="report"]')
      await expect(panel).toBeVisible()
      const board = await page.locator('.board-main').boundingBox()
      const beside = await panel.boundingBox()
      expect(beside!.x).toBeGreaterThanOrEqual(board!.x + board!.width - 1)
    })

    test('should keep the header on one line', async ({ page }) => {
      await card(page, 'checkout-flow').locator('.card-violations').click()
      await expect(page.locator('[data-panel="report"]')).toBeVisible()
      const header = await page.locator('.board-header').boundingBox()
      expect(header!.height).toBeLessThanOrEqual(CANVAS_HEADER_PIXELS)
    })
  })

  test.describe('with the Close dialog open', () => {
    // The dialog's own Close session acts on the session, so it is only read here.
    test('should draw the primary action in the accent colour', async ({ page }) => {
      await openCloseDialog(page)
      const confirm = page.getByRole('dialog').getByRole('button', { name: 'Close session' })
      await expect(confirm).toHaveCSS('background-color', ACCENT)
      await page.getByRole('dialog').getByRole('button', { name: 'Cancel' }).click()
      await expect(page.getByRole('dialog')).toHaveCount(0)
    })
  })

  test.describe('with no chat connected', () => {
    test('should say to load the mod and turn off what sends to a chat', async ({ page }) => {
      await expect(page.getByText('No chat connected: load the cdd-board mod in a chat to send commands')).toBeVisible()
      await expect(page.getByRole('button', { name: '+ Ticket' })).toBeDisabled()
      await expect(card(page, 'checkout-flow').getByRole('button', { name: 'Handoff' }).first()).toBeDisabled()
    })

    test('should keep local actions working', async ({ page }) => {
      await card(page, 'checkout-flow').getByRole('button', { name: 'Run next: validate' }).first().click()
      await expect(page.locator('[data-panel="report"]')).toBeVisible()
    })
  })

  test.describe('at phone width', () => {
    test.use({ viewport: { width: 375, height: 812 } })

    test('should scroll the page sideways nowhere but in the board and details scrollers', async ({ page }) => {
      const width = await page.evaluate(() => document.documentElement.scrollWidth)
      expect(width).toBeLessThanOrEqual(375)
      const hasOverflow = await page.locator('.board-region').evaluate(element => element.scrollWidth > element.clientWidth)
      expect(hasOverflow).toBe(true)
    })

    test('should give an open panel the whole page, with no sideways scroll', async ({ page }) => {
      await card(page, 'checkout-flow').getByRole('button', { name: 'Run next: validate' }).first().click()
      const panel = await page.locator('[data-panel="report"]').boundingBox()
      expect(panel!.x).toBe(0)
      expect(panel!.width).toBe(375)
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375)
    })

    test('should keep the dialog inside the page', async ({ page }) => {
      await openCloseDialog(page)
      const dialog = await page.getByRole('dialog').boundingBox()
      expect(dialog!.x).toBeGreaterThanOrEqual(0)
      expect(dialog!.x + dialog!.width).toBeLessThanOrEqual(375)
    })
  })
})

// A ticket whose branch is another ticket's, by that ticket's record, says why on its card, since opening and closing it
// are refused (space/session's BranchOwners): here billing-report's record names the branch named as move-me.
test.describe("a ticket whose branch another ticket's record names", () => {
  test.beforeEach(async ({ page }) => {
    resetSessions(fixtureRoot)
    execFileSync('git', ['branch', 'move-me'], { cwd: fixtureRoot, stdio: 'ignore' })
    const record = join(fixtureRoot, '.sessions', 'billing-report', 'session.json')
    writeFileSync(record, JSON.stringify({ ...JSON.parse(readFileSync(record, 'utf-8')), branch: 'move-me' }), 'utf-8')
    await openBoard(page)
  })

  test.afterEach(() => resetSessions(fixtureRoot))

  test('should say on its card why it has no branch of its own, naming the record to set right', async ({ page }) => {
    await expect(card(page, 'move-me').locator('.card-branch-refused')).toContainText("move-me has no branch of its own: move-me is billing-report's", { timeout: 8_000 })
  })

  // The reason names the record to set right and the value, which a person copies.
  test('should let the reason be selected, so the record and value it names can be copied', async ({ page }) => {
    const reason = card(page, 'move-me').locator('.card-branch-refused')
    await reason.click({ clickCount: 3 })
    expect(await page.evaluate(() => window.getSelection()?.toString() ?? '')).toContain('move-me has no branch of its own')
  })

  test('should say nothing of its branch on the card of the ticket whose record names it', async ({ page }) => {
    await expect(card(page, 'move-me').locator('.card-branch-refused')).toBeVisible({ timeout: 8_000 })
    await expect(card(page, 'billing-report').locator('.card-branch-refused')).toHaveCount(0)
  })
})
