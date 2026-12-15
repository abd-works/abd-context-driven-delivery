/**
 * Add, Rename, Reorder And Remove Increments at the browser tier: the Story UI's Increment View adds, renames and deletes
 * increments, saved through the board's server and the real cdd server into the thin slice beside the story map of the
 * throwaway fixture project (space/kanban/app/test-utils/fixture-repo.ts). Nothing here intercepts a request.
 *
 * Story: Add, Rename, Reorder And Remove Increments (.context/story-map.md).
 */
import { join } from 'node:path'

import { contentLines, expect, failureShown, fixtureRoot, fixtureText, openStoryUi, pressDelete, resetSessions, seedActive, step, STORY_MAP_FILE, storyCard, test, THIN_SLICE_FILE, typeOverName, writeInto } from '../../../space/kanban/app/tests/story-ui'
import type { Page } from '../../../space/kanban/app/tests/story-ui'

// The longest an increment edit may take to reach the thin slice: a thin slice edit is read back with the story map.
const SAVED_MILLISECONDS = 30_000
const SCENARIO_MILLISECONDS = 180_000
// How long a refused edit is given to reach the file, were it wrongly sent.
const NOTHING_SENT_MILLISECONDS = 2_500

// Seed: the bookshop story map, one epic of two sub-epics.
const STORY_MAP = `# (E) Shop For Books

## (E) Browse Catalogue

### (S) Shopper --> Search Books

### (S) Shopper --> View Book

## (E) Keep Wishlist

### (S) Shopper --> Add Book To Wishlist

### (S) Shopper --> Share Wishlist
`

// Seed: the bookshop thin slice, two increments each delivering a story.
const THIN_SLICE = `# Thin slicing

## Increments

### Increment 1: Browse

**Stories in this increment:**

- *Search Books*

### Increment 2: Wish

**Stories in this increment:**

- *Add Book To Wishlist*
`

// The increments the thin slice holds, in the order it writes them, each by its name.
const incrementsInFile = () => [...fixtureText(THIN_SLICE_FILE).matchAll(/^### Increment \d+: (.+?)\s*$/gm)].map(found => found[1])
const incrementName = (page: Page, name: string) => page.getByLabel(`Increment name for ${name}`, { exact: true })
const incrementLabel = (page: Page, name: string) => page.locator('.increment-label').filter({ has: incrementName(page, name) })

async function openIncrementView(page: Page): Promise<void> {
  await openStoryUi(page, 'Share Wishlist')
  await page.getByRole('button', { name: 'Increments', exact: true }).click()
  await expect(incrementName(page, 'Browse')).toBeVisible()
}

test.use({ viewport: { width: 2400, height: 1100 } })

test.beforeEach(() => {
  resetSessions(fixtureRoot)
  writeInto(join(fixtureRoot, STORY_MAP_FILE), STORY_MAP)
  writeInto(join(fixtureRoot, THIN_SLICE_FILE), THIN_SLICE)
  seedActive('checkout-flow')
})
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Add, Rename, Reorder And Remove Increments', () => {
  test.setTimeout(SCENARIO_MILLISECONDS)

  test('Add an increment', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in Increment View', () => openIncrementView(page))
    await step(page, 'When the Story Designer adds an increment', () => page.getByTitle('Add Increment', { exact: true }).click())
    await step(page, 'Then the Story UI shows New Increment after Wish', () => expect(incrementName(page, 'New Increment')).toBeVisible())
    await step(page, 'And the thin slice holds New Increment after Browse and Wish', () => expect.poll(incrementsInFile, { timeout: SAVED_MILLISECONDS }).toEqual(['Browse', 'Wish', 'New Increment']))
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })

  test('Rename an increment', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in Increment View', () => openIncrementView(page))
    await step(page, 'When the Story Designer renames the increment Wish to Keep', () => typeOverName(page, incrementName(page, 'Wish'), 'Keep'))
    await step(page, 'Then the thin slice names the second increment Keep, still delivering Add Book To Wishlist', async () => {
      await expect.poll(incrementsInFile, { timeout: SAVED_MILLISECONDS }).toEqual(['Browse', 'Keep'])
      expect(contentLines(fixtureText(THIN_SLICE_FILE))).toEqual(contentLines(THIN_SLICE.replace('Increment 2: Wish', 'Increment 2: Keep')))
    })
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })

  test('Clear an increment name and leave it', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in Increment View', () => openIncrementView(page))
    const field = page.locator('.increment-name-input').nth(1)
    await step(page, 'When the Story Designer clears the name of Wish and leaves it', () => typeOverName(page, field, ''))
    await step(page, 'Then the Story UI shows Wish again', () => expect(field).toHaveValue('Wish'))
    await step(page, 'And the thin slice is as it was', async () => {
      await page.waitForTimeout(NOTHING_SENT_MILLISECONDS)
      expect(contentLines(fixtureText(THIN_SLICE_FILE))).toEqual(contentLines(THIN_SLICE))
    })
  })

  test('Delete an increment, its stories staying on the map', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in Increment View', () => openIncrementView(page))
    await step(page, 'When the Story Designer deletes the increment Wish, sure of it', async () => {
      expect(await pressDelete(page, incrementLabel(page, 'Wish'), 'Delete Increment')).toContain('Delete the increment "Wish"? Its stories stay on the map. Are you sure?')
    })
    await step(page, 'Then the Story UI no longer shows Wish', () => expect(incrementName(page, 'Wish')).toHaveCount(0))
    await step(page, 'And the thin slice holds only Browse', () => expect.poll(incrementsInFile, { timeout: SAVED_MILLISECONDS }).toEqual(['Browse']))
    await step(page, 'And the Story UI still shows Add Book To Wishlist', () => expect(storyCard(page, 'Add Book To Wishlist')).toBeVisible())
    await step(page, 'And the story map file is as it was', () => expect(contentLines(fixtureText(STORY_MAP_FILE))).toEqual(contentLines(STORY_MAP)))
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })
})
