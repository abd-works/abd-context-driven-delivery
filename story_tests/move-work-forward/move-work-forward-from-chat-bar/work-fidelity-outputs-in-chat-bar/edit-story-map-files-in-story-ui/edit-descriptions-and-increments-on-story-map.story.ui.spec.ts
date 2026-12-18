/**
 * Edit Descriptions And Increments On Story Map at the browser tier: an epic's, a sub-epic's and a story's description is
 * typed in the Story UI and saved as the paragraph under its heading in the story map file of the throwaway fixture
 * project (space/kanban/app/test-utils/fixture-repo.ts), every other line staying as written, through the board's server
 * and the real cdd server. Nothing here intercepts a request. Increments are walked in Add, Rename, Reorder And Remove
 * Increments (story_tests/author-story-maps/build-expand-rearrange-and-plan-story-map).
 *
 * Story: Edit Descriptions And Increments On Story Map (.context/story-map.md).
 */
import { join } from 'node:path'

import { contentLines, expect, failureShown, fixtureRoot, fixtureText, openStoryUi, resetSessions, seedActive, step, STORY_MAP_FILE, storyCard, test, writeInto } from '../../../../../space/kanban/app/tests/story-ui'
import type { Page } from '../../../../../space/kanban/app/tests/story-ui'

// The longest a description may take to reach the file.
const SAVED_MILLISECONDS = 10_000
const SCENARIO_MILLISECONDS = 180_000

// Seed: the bookshop story map, one epic of two sub-epics.
const STORY_MAP = `# (E) Shop For Books

## (E) Browse Catalogue

### (S) Shopper --> Search Books

### (S) Shopper --> View Book

## (E) Keep Wishlist

### (S) Shopper --> Add Book To Wishlist

### (S) Shopper --> Share Wishlist
`

const description = (page: Page, name: string) => page.getByLabel(`Description of ${name}`, { exact: true })

// A description typed into its field and left, as a person leaves it for the next field.
async function typeDescription(page: Page, name: string, text: string): Promise<void> {
  await description(page, name).click()
  await page.keyboard.type(text)
  await page.keyboard.press('Tab')
}

// The story map as seeded, with text as the paragraph under heading.
const withParagraph = (heading: string, text: string) => contentLines(STORY_MAP.replace(`${heading}\n`, `${heading}\n\n${text}\n`))

test.use({ viewport: { width: 2400, height: 1100 } })

test.beforeEach(() => {
  resetSessions(fixtureRoot)
  writeInto(join(fixtureRoot, STORY_MAP_FILE), STORY_MAP)
  seedActive('checkout-flow')
})
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Edit Descriptions And Increments On Story Map', () => {
  test.setTimeout(SCENARIO_MILLISECONDS)

  test.beforeEach(async ({ page }) => {
    await openStoryUi(page, 'Share Wishlist')
  })

  test("Describe an epic", async ({ page }) => {
    await step(page, 'Given the Story Designer shows the description of every epic and sub-epic', () => page.getByRole('button', { name: '✎ Descriptions' }).click())
    await step(page, 'When the Story Designer describes Shop For Books as A shopper finds and keeps books.', () => typeDescription(page, 'Shop For Books', 'A shopper finds and keeps books.'))
    await step(page, 'Then the story map file holds the description under Shop For Books, every other line as it was', async () => {
      await expect.poll(() => contentLines(fixtureText(STORY_MAP_FILE)), { timeout: SAVED_MILLISECONDS }).toEqual(withParagraph('# (E) Shop For Books', 'A shopper finds and keeps books.'))
    })
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })

  test("Describe a sub-epic", async ({ page }) => {
    await step(page, 'Given the Story Designer shows the description of every epic and sub-epic', () => page.getByRole('button', { name: '✎ Descriptions' }).click())
    await step(page, 'When the Story Designer describes Keep Wishlist as A shopper keeps books to buy later.', () => typeDescription(page, 'Keep Wishlist', 'A shopper keeps books to buy later.'))
    await step(page, 'Then the story map file holds the description under Keep Wishlist, every other line as it was', async () => {
      await expect.poll(() => contentLines(fixtureText(STORY_MAP_FILE)), { timeout: SAVED_MILLISECONDS }).toEqual(withParagraph('## (E) Keep Wishlist', 'A shopper keeps books to buy later.'))
    })
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })

  test("Describe a story", async ({ page }) => {
    await step(page, 'Given the Story Designer has expanded the story View Book', () => storyCard(page, 'View Book').getByTitle('Expand story').click())
    await step(page, "When the Story Designer describes View Book as A shopper reads a book's details.", () => typeDescription(page, 'View Book', "A shopper reads a book's details."))
    await step(page, 'Then the story map file holds the description under View Book, every other line as it was', async () => {
      await expect.poll(() => contentLines(fixtureText(STORY_MAP_FILE)), { timeout: SAVED_MILLISECONDS }).toEqual(withParagraph('### (S) Shopper --> View Book', "A shopper reads a book's details."))
    })
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })
})
