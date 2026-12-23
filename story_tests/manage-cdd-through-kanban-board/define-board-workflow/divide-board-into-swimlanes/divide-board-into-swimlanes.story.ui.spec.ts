/**
 * Divide Board Into Swimlanes at the browser tier: the lanes are drawn and dragged in the board app's page alone.
 *
 * Scenarios: divide_board_into_swimlanes_story.test.md beside this file.
 *
 * Each scenario runs against the board app built and served on the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts) with its real cdd server. A Given tags the fixture project's sessions.
 */

import { readdirSync, readFileSync } from 'node:fs'

import { boardColumn, card, dragCard, expect, fixtureRoot, holdOver, openWholeBoard, readBoardAgain, resetSessions, step, test, writeInto, writeSession } from '../../../../space/kanban/app/tests/story-ui'
import type { Locator, Page } from '../../../../space/kanban/app/tests/story-ui'

const lanes = (page: Page): Locator => page.locator('.bot-lane')
const lane = (page: Page, name: string): Locator => page.getByRole('region', { name: `Lane ${name}`, exact: true })
const listsIn = (page: Page, name: string, column: string): Locator => lane(page, name).locator(`[data-column="${column}"] .card-list`)
const lanesSwitch = (page: Page): Locator => page.getByRole('switch', { name: 'Bot lanes' })
const headCounts = (page: Page): Promise<string[]> => page.locator('.stage-count, .edge-count').allTextContents()

// The tags the ticket's session.json holds in the fixture project.
const savedTags = (ticket: string): string[] => JSON.parse(readFileSync(`${fixtureRoot}/.sessions/${ticket}/session.json`, 'utf-8')).tags ?? []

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
    await step(page, 'Then the board shows the lanes No bot, History and Patterns, in that order, since only No bot has a card in the Backlog', async () => {
      await expect(page.locator('.lane-name')).toHaveText(['No bot', 'History', 'Patterns'])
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
      await expect(page.locator('.lane-name')).toHaveText(['No bot', 'History', 'Patterns'])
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
    await step(page, 'Then the board shows the lanes No bot, History, Patterns and lead, in that order', async () => {
      await expect(page.locator('.lane-name')).toHaveText(['No bot', 'History', 'Patterns', 'lead'])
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

  test('Drag a ticket to another lane and column', async ({ page }) => {
    await step(page, 'Given the bot lanes are on, and move-me, tagged bot:Patterns and urgent, is In progress in Discovery in the lane Patterns', async () => {
      writeSession(fixtureRoot, { name: 'move-me', title: 'Move me', tags: ['bot:Patterns', 'urgent'] })
      await openWithLanes(page)
      await expect(listsIn(page, 'Patterns', 'Discovery').first().locator('[data-ticket="move-me"]')).toBeVisible()
    })
    await step(page, "When the Person drags move-me into Specification's In progress in the lane History", async () => {
      const list = listsIn(page, 'History', 'Specification').first()
      await holdOver(page, card(page, 'move-me'), list)
      await expect(list).toHaveClass(/is-drop-zone/)
      await page.mouse.up()
    })
    await step(page, 'Then move-me shows In progress in Specification in the lane History', async () => {
      await expect(listsIn(page, 'History', 'Specification').first().locator('[data-ticket="move-me"]')).toBeVisible()
      await expect.poll(() => savedTags('move-me')).toEqual(['urgent', 'bot:History'])
      await readBoardAgain(page)
      await expect(listsIn(page, 'History', 'Specification').first().locator('[data-ticket="move-me"]')).toBeVisible()
    })
    await step(page, 'And move-me is tagged urgent and bot:History, and no longer bot:Patterns', async () => {
      expect(savedTags('move-me')).toEqual(['urgent', 'bot:History'])
    })
  })

  test('Drag a ticket to the lane with no bot', async ({ page }) => {
    await step(page, 'Given the bot lanes are on, and move-me is In progress in Discovery in the lane Patterns', async () => {
      await openWithLanes(page)
    })
    await step(page, "When the Person drags move-me into Discovery's In progress in the lane No bot", async () => {
      await dragCard(page, card(page, 'move-me'), listsIn(page, 'No bot', 'Discovery').first().locator('.list-label'))
    })
    await step(page, 'Then move-me shows In progress in Discovery in the lane No bot, with no bot tag', async () => {
      await expect(listsIn(page, 'No bot', 'Discovery').first().locator('[data-ticket="move-me"]')).toBeVisible()
      await expect.poll(() => savedTags('move-me')).toEqual([])
    })
  })

  test('Drag a backlog item to another lane', async ({ page }) => {
    await step(page, 'Given the bot lanes are on, and the backlog item Search the catalog is in the lane No bot', async () => {
      await openWithLanes(page)
      await expect(lane(page, 'No bot').locator('[data-item="Search the catalog"]')).toBeVisible()
    })
    await step(page, 'When the Person drags Search the catalog into the Backlog in the lane History', async () => {
      await dragCard(page, page.locator('[data-item="Search the catalog"]'), listsIn(page, 'History', 'Backlog').first())
    })
    await step(page, 'Then Search the catalog shows in the lane History, and its file has the line Tags: bot:History', async () => {
      await expect(lane(page, 'History').locator('[data-item="Search the catalog"]')).toBeVisible()
      const folder = `${fixtureRoot}/.sessions/_backlog`
      const file = readdirSync(folder).map(name => readFileSync(`${folder}/${name}`, 'utf-8')).find(text => text.startsWith('# Search the catalog'))
      expect(file).toContain('Tags: bot:History')
    })
  })

  test('Reorder backlog items side by side in a lane', async ({ page }) => {
    const items = lane(page, 'Patterns').locator('[data-item]')
    const titles = (): Promise<(string | null)[]> => items.evaluateAll(cards => cards.map(item => item.getAttribute('data-item')))
    await step(page, 'Given the bot lanes are on, and the backlog items Idea one, Idea two and Idea three are in the lane Patterns, in that order', async () => {
      for (const [place, name] of ['one', 'two', 'three'].entries()) writeInto(`${fixtureRoot}/.sessions/_backlog/idea-${place + 1}.md`, `# Idea ${name}\n\nTags: bot:Patterns\n`)
      await openWithLanes(page)
    })
    await step(page, 'Then they stand side by side, first to last from the right', async () => {
      expect(await titles()).toEqual(['Idea one', 'Idea two', 'Idea three'])
      const boxes = await items.evaluateAll(cards => cards.map(item => item.getBoundingClientRect()).map(({ left, top }) => ({ left, top })))
      expect(new Set(boxes.map(box => Math.round(box.top))).size).toBe(1)
      expect(boxes.map(box => box.left)).toEqual([...boxes.map(box => box.left)].sort((one, other) => other - one))
    })
    await step(page, 'When the Person drops Idea three on the right edge of Idea one', async () => {
      const box = (await items.first().boundingBox())!
      await holdOver(page, page.locator('[data-item="Idea three"]'), items.first())
      await page.mouse.move(box.x + box.width - 6, box.y + box.height / 2, { steps: 5 })
      await expect(items.first()).toHaveClass(/is-drop-before/)
      await page.mouse.up()
    })
    await step(page, 'Then the lane shows Idea three, Idea one and Idea two, and keeps that order when the board opens again', async () => {
      await expect.poll(titles).toEqual(['Idea three', 'Idea one', 'Idea two'])
      await readBoardAgain(page)
      expect(await titles()).toEqual(['Idea three', 'Idea one', 'Idea two'])
    })
  })
})
