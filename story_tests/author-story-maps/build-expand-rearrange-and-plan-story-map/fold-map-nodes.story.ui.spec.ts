/**
 * Folding the Story UI's epics and sub-epics at the browser tier: what a person folded and unfolded on a story map is
 * still folded and unfolded after the page is refreshed, kept by the browser for that story map file, served through
 * the board's server and the real cdd server from the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts). Nothing here intercepts a request.
 *
 * Epic: Build, Expand, Rearrange And Plan Story Map (.context/story-map.md).
 */
import { join } from 'node:path'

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
