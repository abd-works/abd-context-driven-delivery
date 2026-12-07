/**
 * Folding the Story UI's epics and sub-epics at the browser tier: what a person folded and unfolded on a story map is
 * still folded and unfolded after the page is refreshed, kept by the browser for that story map file, served through
 * the board's server and the real cdd server from the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts). Nothing here intercepts a request.
 *
 * Epic: Build, Expand, Rearrange And Plan Story Map (.context/story-map.md).
 */
import { cpSync, readdirSync, rmSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { expect, fixtureRoot, resetSessions, seedActive, step, test, writeInto } from '../../../space/kanban/app/tests/story-ui'
import type { Page } from '../../../space/kanban/app/tests/story-ui'

const MAP_FILE = '.context/story-map.md'
// The longest the page may take to open: the first show reads the whole working copy into the session's graph.
const OPENED_MILLISECONDS = 60_000
const SCENARIO_MILLISECONDS = 180_000

// Seed: the bookshop story map, two epics, the first of two sub-epics.
const STORY_MAP = `# (E) Shop For Books

## (E) Browse Catalogue

### (S) Shopper --> Search Books

### (S) Shopper --> View Book

## (E) Keep Wishlist

### (S) Shopper --> Add Book To Wishlist

### (S) Shopper --> Share Wishlist

# (E) Buy Books

### (S) Shopper --> Add Book To Cart

### (S) Shopper --> Print Receipt
`

const storyCard = (page: Page, name: string) => page.locator('.story-card').filter({ has: page.locator('.story-name-input', { hasText: new RegExp(`^${name}$`) }) })
const foldButton = (page: Page, label: string) => page.getByRole('button', { name: label, exact: true })

async function openStoryUi(page: Page): Promise<void> {
  await page.goto(`/story-map?project=${encodeURIComponent(fixtureRoot)}&file=${encodeURIComponent(MAP_FILE)}`)
  await expect(page.locator('.epic-lane').first()).toBeVisible({ timeout: OPENED_MILLISECONDS })
}

test.use({ viewport: { width: 2400, height: 900 } })

test.beforeEach(() => {
  resetSessions(fixtureRoot)
  writeInto(join(fixtureRoot, MAP_FILE), STORY_MAP)
  seedActive('checkout-flow')
})
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Fold Epics And Sub-Epics', () => {
  test.setTimeout(SCENARIO_MILLISECONDS)

  test('Keep what was folded and unfolded when the page is refreshed', async ({ page }) => {
    await step(page, 'Given the Story UI shows the bookshop story map', async () => {
      await openStoryUi(page)
      await expect(storyCard(page, 'Print Receipt')).toBeVisible()
    })
    await step(page, 'When the person folds the epic Buy Books and the sub-epic Keep Wishlist, folds Browse Catalogue and unfolds it again', async () => {
      await foldButton(page, 'Fold epic Buy Books').click()
      await foldButton(page, 'Fold sub-epic Keep Wishlist').click()
      await foldButton(page, 'Fold sub-epic Browse Catalogue').click()
      await foldButton(page, 'Unfold sub-epic Browse Catalogue').click()
      await expect(storyCard(page, 'Print Receipt')).toHaveCount(0)
    })
    await step(page, 'And refreshes the page', async () => {
      await page.reload()
      await expect(page.locator('.epic-lane').first()).toBeVisible({ timeout: OPENED_MILLISECONDS })
    })
    await step(page, 'Then Buy Books and Keep Wishlist are still folded, their stories hidden', async () => {
      await expect(foldButton(page, 'Unfold epic Buy Books')).toBeVisible()
      await expect(foldButton(page, 'Unfold sub-epic Keep Wishlist')).toBeVisible()
      await expect(storyCard(page, 'Print Receipt')).toHaveCount(0)
      await expect(storyCard(page, 'Share Wishlist')).toHaveCount(0)
    })
    await step(page, 'And Browse Catalogue is still unfolded, its stories shown', async () => {
      await expect(foldButton(page, 'Fold sub-epic Browse Catalogue')).toBeVisible()
      await expect(storyCard(page, 'View Book')).toBeVisible()
    })
  })
})

const REPOSITORY = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..', '..')
const REAL_OPENED_MILLISECONDS = 180_000
const REAL_SCENARIO_MILLISECONDS = 420_000
// The longest path Windows lets the cdd server's Python open.
const LONGEST_WINDOWS_PATH = 259
// The time a person leaves the page after folding, while it reads the map again every two seconds and saves.
const LEFT_OPEN_MILLISECONDS = 8_000

test.describe("Fold Epics And Sub-Epics, on this repository's real story map", () => {
  test.setTimeout(REAL_SCENARIO_MILLISECONDS)

  test.beforeEach(() => {
    const longest = Math.max(...readdirSync(join(REPOSITORY, 'story_tests'), { recursive: true }).map(path => join(fixtureRoot, 'story_tests', String(path)).length))
    if (process.platform === 'win32' && longest > LONGEST_WINDOWS_PATH) throw new Error(`the fixture folder ${fixtureRoot} puts story files ${longest} characters deep, past Windows' ${LONGEST_WINDOWS_PATH}: set BOARD_FIXTURE_ROOT to a shorter folder`)
    for (const folder of ['.context', 'story_tests']) rmSync(join(fixtureRoot, folder), { recursive: true, force: true })
    cpSync(join(REPOSITORY, '.context', 'story-map.md'), join(fixtureRoot, MAP_FILE))
    cpSync(join(REPOSITORY, '.context', 'thin-slice.md'), join(fixtureRoot, '.context', 'thin-slice.md'))
    cpSync(join(REPOSITORY, 'story_tests'), join(fixtureRoot, 'story_tests'), { recursive: true, filter: source => !source.endsWith('.png') })
  })

  test('Keep every sub-epic folded when the page is refreshed', async ({ page }) => {
    const folded = () => page.locator('button[aria-label^="Unfold sub-epic "]').count()
    const unfolded = () => page.locator('button[aria-label^="Fold sub-epic "]').count()
    let foldedBefore = 0
    await step(page, "Given the Story UI shows this repository's story map", async () => {
      await page.goto(`/story-map?project=${encodeURIComponent(fixtureRoot)}&file=${encodeURIComponent(MAP_FILE)}`)
      await expect(page.locator('.story-card').first()).toBeVisible({ timeout: REAL_OPENED_MILLISECONDS })
    })
    await step(page, 'When the person collapses every sub-epic and leaves the page open a while', async () => {
      await page.getByRole('button', { name: 'Collapse every sub-epic', exact: true }).click()
      await expect.poll(unfolded).toBe(0)
      await page.waitForTimeout(LEFT_OPEN_MILLISECONDS)
      foldedBefore = await folded()
      expect(foldedBefore).toBeGreaterThan(0)
    })
    await step(page, 'And refreshes the page', async () => {
      await page.reload()
      await expect(page.locator('.epic-lane').first()).toBeVisible({ timeout: REAL_OPENED_MILLISECONDS })
    })
    await step(page, 'Then every sub-epic is still folded', async () => {
      await page.waitForTimeout(LEFT_OPEN_MILLISECONDS)
      expect([await folded(), await unfolded()]).toEqual([foldedBefore, 0])
    })
  })
})
