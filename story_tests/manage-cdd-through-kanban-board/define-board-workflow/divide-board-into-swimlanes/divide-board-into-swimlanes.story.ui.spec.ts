/**
 * Divide Board Into Swimlanes at the browser tier: the lanes are drawn and dragged in the board app's page alone.
 *
 * Scenarios: divide_board_into_swimlanes_story.test.md beside this file.
 *
 * Each scenario runs against the board app built and served on the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts) with its real cdd server. A Given tags the fixture project's sessions.
 */

import { boardColumn, card, dragCard, expect, fixtureRoot, holdOver, openWholeBoard, readBoardAgain, resetSessions, step, test, writeInto, writeSession } from '../../../../space/kanban/app/tests/story-ui'
import type { Locator, Page } from '../../../../space/kanban/app/tests/story-ui'

const lanes = (page: Page): Locator => page.locator('.bot-lane')
const lane = (page: Page, name: string): Locator => page.getByRole('region', { name: `Lane ${name}`, exact: true })
const listsIn = (page: Page, name: string, column: string): Locator => lane(page, name).locator(`[data-column="${column}"] .card-list`)
const lanesSwitch = (page: Page): Locator => page.getByRole('switch', { name: 'Bot lanes' })
const headCounts = (page: Page): Promise<string[]> => page.locator('.stage-count, .edge-count').allTextContents()

async function openWithLanes(page: Page): Promise<void> {
  await openWholeBoard(page)
  await lanesSwitch(page).check()
  await expect(lanes(page)).toHaveCount(3)
}

test.beforeEach(() => {
  resetSessions(fixtureRoot)
  writeSession(fixtureRoot, { name: 'checkout-flow', title: 'Checkout flow', tags: ['bot:Patterns'] })
  writeSession(fixtureRoot, { name: 'move-me', title: 'Move me', tags: ['bot:Patterns'] })
  writeSession(fixtureRoot, { name: 'billing-report', title: 'Billing report', tags: ['bot:History'] })
})
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Divide Board Into Swimlanes', () => {
  test('Show a lane for each bot', async ({ page }) => {
    let counts: string[] = []
    await step(page, 'Given checkout-flow and move-me are tagged bot:Patterns, billing-report is tagged bot:History, and pricing-rules has no bot tag', async () => {
      await openWholeBoard(page)
      counts = await headCounts(page)
    })
    await step(page, 'When the Person turns the bot lanes on', async () => {
      await lanesSwitch(page).check()
    })
    await step(page, 'Then the board shows the lanes History, Patterns and No bot, in that order', async () => {
      await expect(page.locator('.lane-name')).toHaveText(['History', 'Patterns', 'No bot'])
    })
    await step(page, 'And checkout-flow and move-me show in the lane Patterns, billing-report in History, and pricing-rules in No bot', async () => {
      await expect(lane(page, 'Patterns').locator('[data-ticket]')).toHaveCount(2)
      await expect(lane(page, 'Patterns').locator('[data-ticket="checkout-flow"], [data-ticket="move-me"]')).toHaveCount(2)
      await expect(lane(page, 'History').locator('[data-ticket="billing-report"]')).toBeVisible()
      await expect(lane(page, 'No bot').locator('[data-ticket="pricing-rules"]')).toBeVisible()
    })
    await step(page, 'And the backlog item Search the catalog shows in the lane No bot', async () => {
      await expect(lane(page, 'No bot').locator('[data-item="Search the catalog"]')).toBeVisible()
    })
    await step(page, 'And each column shows its name, its count and its limit once, for the tickets of every lane together', async () => {
      expect(await headCounts(page)).toEqual(counts)
    })
  })

  test('Move a ticket to another column inside its lane', async ({ page }) => {
    await step(page, 'Given the bot lanes are on, and move-me is In progress in Discovery in the lane Patterns', async () => {
      await openWithLanes(page)
      await expect(listsIn(page, 'Patterns', 'Discovery').first().locator('[data-ticket="move-me"]')).toBeVisible()
    })
    await step(page, "When the Person moves move-me into Specification's In progress in the lane Patterns", async () => {
      const list = listsIn(page, 'Patterns', 'Specification').first()
      await holdOver(page, card(page, 'move-me'), list)
      await expect(list).toHaveClass(/is-drop-zone/)
      await page.mouse.up()
    })
    await step(page, 'Then move-me shows In progress in Specification in the lane Patterns', async () => {
      await readBoardAgain(page)
      await expect(listsIn(page, 'Patterns', 'Specification').first().locator('[data-ticket="move-me"]')).toBeVisible()
    })
  })

  test('Refuse a ticket dragged to another lane', async ({ page }) => {
    const history = lane(page, 'History')
    await step(page, 'Given the bot lanes are on, move-me is in the lane Patterns, and billing-report is in the lane History', async () => {
      await openWithLanes(page)
    })
    await step(page, 'When the Person drags move-me over the lists and the card of the lane History', async () => {
      await holdOver(page, card(page, 'move-me'), card(page, 'billing-report'))
      await expect(lane(page, 'Patterns').locator('.is-drop-zone').first()).toBeVisible()
      await expect(history.locator('.is-drop-before, .is-drop-over, .is-drop-zone')).toHaveCount(0)
      const list = (await listsIn(page, 'History', 'Specification').first().boundingBox())!
      await page.mouse.move(list.x + list.width / 2, list.y + list.height / 2, { steps: 10 })
    })
    await step(page, 'Then no list and no card of the lane History lights up', async () => {
      await expect(history.locator('.is-drop-before, .is-drop-over, .is-drop-zone')).toHaveCount(0)
    })
    await step(page, 'When the Person drops move-me there', async () => {
      await page.mouse.up()
    })
    await step(page, 'Then move-me is still In progress in Discovery in the lane Patterns', async () => {
      await readBoardAgain(page)
      await expect(listsIn(page, 'Patterns', 'Discovery').first().locator('[data-ticket="move-me"]')).toBeVisible()
    })
  })

  test('Keep a child ticket in the lane of its parent', async ({ page }) => {
    await step(page, "Given the bot lanes are on, and gift-cards, a child of checkout-flow with no bot tag, is stacked in checkout-flow's card in the lane Patterns", async () => {
      writeSession(fixtureRoot, { name: 'gift-cards', title: 'Gift cards', parent: 'checkout-flow' })
      await openWithLanes(page)
      await expect(lane(page, 'Patterns').locator('[data-child="gift-cards"]')).toBeVisible()
    })
    await step(page, "When the Person moves gift-cards out into Discovery's Done in the lane Patterns", async () => {
      await dragCard(page, lane(page, 'Patterns').locator('[data-child="gift-cards"]'), listsIn(page, 'Patterns', 'Discovery').nth(1), { grab: { x: 10, y: 8 } })
    })
    await step(page, "Then gift-cards shows as a card of its own in Discovery's Done in the lane Patterns", async () => {
      await expect(listsIn(page, 'Patterns', 'Discovery').nth(1).locator('[data-ticket="gift-cards"]')).toBeVisible()
      await readBoardAgain(page)
      await expect(listsIn(page, 'Patterns', 'Discovery').nth(1).locator('[data-ticket="gift-cards"]')).toBeVisible()
    })
  })

  test('Turn the bot lanes off', async ({ page }) => {
    await step(page, 'Given the bot lanes are on', async () => {
      await openWithLanes(page)
    })
    await step(page, 'When the Person turns the bot lanes off', async () => {
      await lanesSwitch(page).uncheck()
    })
    await step(page, 'Then the board shows no lane, and each stage shows its tickets in one In progress list and one Done list', async () => {
      await expect(lanes(page)).toHaveCount(0)
      await expect(boardColumn(page, 'Discovery').locator('.list-label')).toHaveText(['IN PROGRESS', 'DONE'])
      await expect(boardColumn(page, 'Discovery').locator('[data-ticket="move-me"], [data-ticket="billing-report"]')).toHaveCount(2)
    })
  })

  test('Remember the bot lanes when the board opens again', async ({ page }) => {
    await step(page, 'Given the Person turned the bot lanes on in this browser', async () => {
      await openWithLanes(page)
    })
    await step(page, 'When the Person opens the board again', async () => {
      await readBoardAgain(page)
    })
    await step(page, 'Then the board still shows a lane for each bot', async () => {
      await expect(page.locator('.lane-name')).toHaveText(['History', 'Patterns', 'No bot'])
    })
  })

  test('Keep the name of each lane in sight', async ({ page }) => {
    const region = page.locator('.board-region')
    await step(page, 'Given the bot lanes are on, and the board is wider than the page', async () => {
      await openWithLanes(page)
      await page.setViewportSize({ width: 1000, height: 1200 })
    })
    await step(page, 'When the Person scrolls the board sideways to Complete', async () => {
      await region.evaluate(element => element.scrollTo({ left: element.scrollWidth }))
      expect(await region.evaluate(element => element.scrollLeft)).toBeGreaterThan(300)
    })
    await step(page, 'Then the name of each lane still shows at the left of the board', async () => {
      const left = (await region.boundingBox())!.x
      const places = await page.locator('.lane-name').evaluateAll(names => names.map(name => name.getBoundingClientRect().left))
      expect(places.map(place => Math.abs(place - left) < 20)).toEqual([true, true, true])
    })
  })

  test("Put the lead's lane last", async ({ page }) => {
    await step(page, 'Given move-me is tagged bot:lead, checkout-flow is tagged bot:Patterns, billing-report is tagged bot:History, and pricing-rules has no bot tag', async () => {
      writeSession(fixtureRoot, { name: 'move-me', title: 'Move me', tags: ['bot:lead'] })
      await openWholeBoard(page)
    })
    await step(page, 'When the Person turns the bot lanes on', async () => {
      await lanesSwitch(page).check()
    })
    await step(page, 'Then the board shows the lanes History, Patterns, No bot and lead, in that order', async () => {
      await expect(page.locator('.lane-name')).toHaveText(['History', 'Patterns', 'No bot', 'lead'])
    })
  })

  test('Show a backlog item in the lane of its bot', async ({ page }) => {
    await step(page, 'Given the backlog item Overlay tests has the line Tags: bot:Patterns, and the backlog item Search the catalog has no Tags line', async () => {
      writeInto(`${fixtureRoot}/.sessions/_backlog/overlay-tests.md`, '# Overlay tests\n\nTags: bot:Patterns\n')
      await openWholeBoard(page)
    })
    await step(page, 'When the Person turns the bot lanes on', async () => {
      await lanesSwitch(page).check()
    })
    await step(page, 'Then Overlay tests shows in the lane Patterns, and Search the catalog in the lane No bot', async () => {
      await expect(lane(page, 'Patterns').locator('[data-item="Overlay tests"]')).toBeVisible()
      await expect(lane(page, 'No bot').locator('[data-item="Search the catalog"]')).toBeVisible()
    })
  })
})
