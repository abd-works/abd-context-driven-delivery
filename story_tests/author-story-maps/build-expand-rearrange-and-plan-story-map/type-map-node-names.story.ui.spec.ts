/**
 * Renaming the Story UI's stories, epics and sub-epics by typing at the browser tier: each key a person types into a
 * name goes in after the one before it, wherever the cursor is, and the name saves into the story map file of the
 * throwaway fixture project (space/kanban/app/test-utils/fixture-repo.ts) through the board's server and the real cdd
 * server. Nothing here intercepts a request.
 *
 * Story: Add, Remove And Rename Map Nodes (.context/story-map.md).
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'

import { expect, fixtureRoot, resetSessions, seedActive, step, test, writeInto } from '../../../space/kanban/app/tests/story-ui'
import type { Locator, Page } from '../../../space/kanban/app/tests/story-ui'

const MAP_FILE = '.context/story-map.md'
// The longest the page may take to open: the first show reads the whole working copy into the session's graph.
const OPENED_MILLISECONDS = 60_000
// The longest a rename may take to reach the file.
const SAVED_MILLISECONDS = 10_000
const SCENARIO_MILLISECONDS = 180_000
// A person's typing speed, so the page draws between keys as it does for a person.
const KEY_DELAY_MILLISECONDS = 60

// Seed: the bookshop story map, one epic of two sub-epics.
const STORY_MAP = `# (E) Shop For Books

## (E) Browse Catalogue

### (S) Shopper --> Search Books

### (S) Shopper --> View Book

## (E) Keep Wishlist

### (S) Shopper --> Add Book To Wishlist

### (S) Shopper --> Share Wishlist
`

const fileText = () => readFileSync(join(fixtureRoot, MAP_FILE), 'utf-8')
const storyName = (page: Page, name: string) => page.locator('.story-name-input', { hasText: new RegExp(`^${name}$`) })
async function laneName(page: Page, selector: string, name: string): Promise<Locator> {
  const values = await page.locator(`${selector} .node-label`).evaluateAll(found => found.map(each => (each as HTMLTextAreaElement).value))
  expect(values).toContain(name)
  return page.locator(`${selector} .node-label`).nth(values.indexOf(name))
}

// Double-click the name to edit it, put the cursor at its end, and type the words one key at a time, then Enter. The
// name lets the pointer through to its card or lane until the double-click focuses it, so the whole card stays a drag
// source: the double-click lands where a person's does, on the name as the page draws it, whatever takes the pointer.
async function typeAtEnd(page: Page, field: Locator, words: string): Promise<void> {
  await field.dblclick({ force: true })
  await page.keyboard.press('End')
  await page.keyboard.type(words, { delay: KEY_DELAY_MILLISECONDS })
  await page.keyboard.press('Enter')
}

test.use({ viewport: { width: 2400, height: 900 } })

test.beforeEach(() => {
  resetSessions(fixtureRoot)
  writeInto(join(fixtureRoot, MAP_FILE), STORY_MAP)
  seedActive('checkout-flow')
})
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Add, Remove And Rename Map Nodes, by typing', () => {
  test.setTimeout(SCENARIO_MILLISECONDS)

  test.beforeEach(async ({ page }) => {
    await page.goto(`/story-map?project=${encodeURIComponent(fixtureRoot)}&file=${encodeURIComponent(MAP_FILE)}`)
    await expect(storyName(page, 'Share Wishlist')).toBeVisible({ timeout: OPENED_MILLISECONDS })
  })

  test('Type more words at the end of a story name', async ({ page }) => {
    await step(page, 'When the Story Designer types Today at the end of the story Search Books', () => typeAtEnd(page, storyName(page, 'Search Books'), ' Today'))
    await step(page, 'Then the story card reads Search Books Today', () => expect(storyName(page, 'Search Books Today')).toBeVisible())
    await step(page, 'And the story map file names the story Search Books Today', () => expect.poll(fileText, { timeout: SAVED_MILLISECONDS }).toContain('### (S) Shopper --> Search Books Today'))
  })

  test('Type more words at the end of an epic name', async ({ page }) => {
    await step(page, 'When the Story Designer types Online at the end of the epic Shop For Books', async () => typeAtEnd(page, await laneName(page, '.epic-lane', 'Shop For Books'), ' Online'))
    await step(page, 'Then the epic reads Shop For Books Online', async () => expect(await laneName(page, '.epic-lane', 'Shop For Books Online')).toBeVisible())
    await step(page, 'And the story map file names the epic Shop For Books Online', () => expect.poll(fileText, { timeout: SAVED_MILLISECONDS }).toMatch(/^# \(E\) Shop For Books Online/m))
  })

  test('Type more words at the end of a sub-epic name', async ({ page }) => {
    await step(page, 'When the Story Designer types Online at the end of the sub-epic Browse Catalogue', async () => typeAtEnd(page, await laneName(page, '.sub-epic-lane', 'Browse Catalogue'), ' Online'))
    await step(page, 'Then the sub-epic reads Browse Catalogue Online', async () => expect(await laneName(page, '.sub-epic-lane', 'Browse Catalogue Online')).toBeVisible())
    await step(page, 'And the story map file names the sub-epic Browse Catalogue Online', () => expect.poll(fileText, { timeout: SAVED_MILLISECONDS }).toMatch(/^## \(E\) Browse Catalogue Online/m))
  })
})
