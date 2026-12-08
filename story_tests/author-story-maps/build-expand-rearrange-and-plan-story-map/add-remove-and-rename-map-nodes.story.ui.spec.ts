/**
 * Add, Remove And Rename Map Nodes at the browser tier: the Story UI page's Delete buttons, saved through the board's
 * server and the real cdd server into the story map file of the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts). Nothing here intercepts a request.
 *
 * Story: Add, Remove And Rename Map Nodes (.context/story-map.md).
 */
import { chmodSync, cpSync, rmSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { addNamed, contentLines, expect, failureShown, fixtureRoot, fixtureText, laneNamed, openStoryUi, pressDelete, resetSessions, seedActive, step, STORY_MAP_FILE as MAP_FILE, storyCard, test, THIN_SLICE_FILE, typeOverName, writeInto } from '../../../space/kanban/app/tests/story-ui'
import type { Locator, Page } from '../../../space/kanban/app/tests/story-ui'

// The longest an add, a rename or a delete may take to reach the file and the page.
const SAVED_MILLISECONDS = 10_000
const SCENARIO_MILLISECONDS = 180_000
// How long a refused edit is given to reach the file, were it wrongly sent.
const NOTHING_SENT_MILLISECONDS = 2_500

// Seed: the bookshop story map, two epics of two sub-epics, each of two stories.
const STORY_MAP = `# (E) Shop For Books

## (E) Browse Catalogue

### (S) Shopper --> Search Books

### (S) Shopper --> View Book

## (E) Keep Wishlist

### (S) Shopper --> Add Book To Wishlist

### (S) Shopper --> Share Wishlist

# (E) Buy Books

## (E) Fill Cart

### (S) Shopper --> Add Book To Cart

### (S) Shopper --> Empty Cart

## (E) Pay For Order

### (S) Shopper --> Enter Card Details

### (S) Shopper --> Print Receipt
`

// Seed: the bookshop thin slice, one increment delivering a story.
const THIN_SLICE = `# Thin slicing

## Increments

### Increment 1: Browse

**Stories in this increment:**

- *Search Books*
`

// Seed: the scenarios file of the Browse Catalogue sub-epic, one scenario for each of its stories.
const SCENARIOS_FILE = 'story_tests/shop-for-books/browse-catalogue/browse_catalogue_story.test.md'
const SCENARIOS = `# Sub-epic: Browse Catalogue

## Story: Search Books

#### Scenario: A shopper finds a book by its title

*Given* a catalogue holding Dune
*When* the shopper searches for Dune
*Then* the results show Dune

## Story: View Book

#### Scenario: A shopper opens a book

*Given* a catalogue holding Dune
*When* the shopper opens Dune
*Then* the page shows Dune's details
`

// The epics, sub-epics or stories the story map file holds, in the order it writes them, each by its name.
const headed = (marker: string) => [...fixtureText(MAP_FILE).matchAll(new RegExp(`^#+ \\(${marker}\\)(?: \\w*\\s*-->)? (.+?)(?: <!--.*)?$`, 'gm'))].map(found => found[1].trim())
const storiesInFile = () => headed('S')
const epicsInFile = () => headed('E')
// An epic's or a sub-epic's name field, inside its lane.
const nameField = (lane: Locator) => lane.locator('textarea.node-label')

// What a person reads as at once: well before a save on this repository's map answers.
const AT_ONCE_MILLISECONDS = 1_000

const openBookshop = (page: Page) => openStoryUi(page, 'Print Receipt')

test.use({ viewport: { width: 3000, height: 900 } })

test.beforeEach(() => {
  resetSessions(fixtureRoot)
  rmSync(join(fixtureRoot, 'story_tests'), { recursive: true, force: true })
  writeInto(join(fixtureRoot, MAP_FILE), STORY_MAP)
  writeInto(join(fixtureRoot, THIN_SLICE_FILE), THIN_SLICE)
  seedActive('checkout-flow')
})
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Add, Remove And Rename Map Nodes', () => {
  test.setTimeout(SCENARIO_MILLISECONDS)

  test('Delete two stories, one straight after the other', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in the Story UI', () => openBookshop(page))
    await step(page, 'When the Story Designer deletes View Book, sure of it', async () => {
      expect(await pressDelete(page, storyCard(page, 'View Book'), 'Delete Story')).toContain('Delete the story "View Book", with 0 scenarios? Are you sure?')
    })
    await step(page, 'Then the Story UI no longer shows View Book', () => expect(storyCard(page, 'View Book')).toHaveCount(0, { timeout: SAVED_MILLISECONDS }))
    await step(page, 'When the Story Designer at once deletes Empty Cart, sure of it', () => pressDelete(page, storyCard(page, 'Empty Cart'), 'Delete Story'))
    await step(page, 'Then the story map file no longer holds View Book nor Empty Cart', async () => {
      await expect.poll(storiesInFile, { timeout: SAVED_MILLISECONDS }).toEqual(['Search Books', 'Add Book To Wishlist', 'Share Wishlist', 'Add Book To Cart', 'Enter Card Details', 'Print Receipt'])
    })
    await step(page, 'And the story map file keeps every other line as it was', () => expect(contentLines(fixtureText(MAP_FILE))).toEqual(contentLines(STORY_MAP.replace('### (S) Shopper --> View Book\n\n', '').replace('### (S) Shopper --> Empty Cart\n\n', ''))))
    await step(page, 'And the Story UI no longer shows Empty Cart', () => expect(storyCard(page, 'Empty Cart')).toHaveCount(0, { timeout: SAVED_MILLISECONDS }))
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })

  test('Cancel a delete', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in the Story UI', () => openBookshop(page))
    await step(page, 'When the Story Designer presses Delete on View Book, then cancels', () => pressDelete(page, storyCard(page, 'View Book'), 'Delete Story', 'Cancel'))
    await step(page, 'Then the Story UI still shows View Book', async () => {
      await page.waitForTimeout(2_500)
      await expect(storyCard(page, 'View Book')).toBeVisible()
    })
    await step(page, 'And the story map file is as it was', () => expect(contentLines(fixtureText(MAP_FILE))).toEqual(contentLines(STORY_MAP)))
  })

  test('A delete the story map file refuses', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in the Story UI', () => openBookshop(page))
    await step(page, 'And the story map file can no longer be written', () => chmodSync(join(fixtureRoot, MAP_FILE), 0o444))
    try {
      await step(page, 'When the Story Designer deletes View Book, sure of it', () => pressDelete(page, storyCard(page, 'View Book'), 'Delete Story'))
      await step(page, 'Then the Story UI shows the failed save', () => expect(failureShown(page)).toHaveCount(1, { timeout: SAVED_MILLISECONDS }))
      await step(page, 'And the Story UI shows View Book again', () => expect(storyCard(page, 'View Book')).toBeVisible())
      await step(page, 'And the story map file still holds View Book', () => expect(storiesInFile()).toContain('View Book'))
    } finally {
      chmodSync(join(fixtureRoot, MAP_FILE), 0o666)
    }
  })

  // A story's scenarios are kept in its scenarios file, which the story map's graph reads with the map.
  test('Delete a story whose scenarios file is beside the map', async ({ page }) => {
    await step(page, 'Given the bookshop story map has a scenarios file for Browse Catalogue', () => {
      writeInto(join(fixtureRoot, SCENARIOS_FILE), SCENARIOS)
    })
    await step(page, 'And the Story Designer has the bookshop story map open in the Story UI', () => openBookshop(page))
    await step(page, 'When the Story Designer deletes View Book, sure of it', () => pressDelete(page, storyCard(page, 'View Book'), 'Delete Story'))
    await step(page, 'Then the Story UI no longer shows View Book', () => expect(storyCard(page, 'View Book')).toHaveCount(0, { timeout: SAVED_MILLISECONDS }))
    await step(page, 'And the story map file no longer holds View Book', async () => {
      await expect.poll(storiesInFile, { timeout: SAVED_MILLISECONDS }).not.toContain('View Book')
    })
    await step(page, 'And the scenarios file keeps every line it held', () => expect(contentLines(fixtureText(SCENARIOS_FILE))).toEqual(contentLines(SCENARIOS)))
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })

  test('Delete a sub-epic with its stories, then an epic, one straight after the other', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in the Story UI', () => openBookshop(page))
    await step(page, 'When the Story Designer deletes Keep Wishlist, sure of it', async () => {
      expect(await pressDelete(page, await laneNamed(page, 'sub-epic', 'Keep Wishlist'), 'Delete SubEpic')).toContain('Delete the sub-epic "Keep Wishlist", with 0 sub-epics and 2 stories? Are you sure?')
    })
    await step(page, 'Then the Story UI no longer shows Share Wishlist', () => expect(storyCard(page, 'Share Wishlist')).toHaveCount(0, { timeout: SAVED_MILLISECONDS }))
    await step(page, 'When the Story Designer at once deletes Buy Books, sure of it', async () => {
      expect(await pressDelete(page, await laneNamed(page, 'epic', 'Buy Books'), 'Delete Epic')).toContain('Delete the epic "Buy Books", with 2 sub-epics and 4 stories? Are you sure?')
    })
    await step(page, 'Then the story map file holds no Keep Wishlist nor Buy Books, nor their stories', async () => {
      await expect.poll(epicsInFile, { timeout: SAVED_MILLISECONDS }).toEqual(['Shop For Books', 'Browse Catalogue'])
      expect(storiesInFile()).toEqual(['Search Books', 'View Book'])
    })
    await step(page, 'And the Story UI no longer shows Print Receipt', () => expect(storyCard(page, 'Print Receipt')).toHaveCount(0, { timeout: SAVED_MILLISECONDS }))
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })

  test('Add an epic after another, named as it is added', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in the Story UI', () => openBookshop(page))
    await step(page, 'When the Story Designer adds the epic Sell Gift Cards after Shop For Books', async () => addNamed(page, await laneNamed(page, 'epic', 'Shop For Books'), 'Add Epic', 'Sell Gift Cards'))
    await step(page, 'Then the Story UI shows Sell Gift Cards between Shop For Books and Buy Books', async () => {
      await expect.poll(() => page.locator('.epic-lane textarea.node-label').evaluateAll(found => found.map(each => (each as HTMLTextAreaElement).value)), { timeout: AT_ONCE_MILLISECONDS }).toEqual(['Shop For Books', 'Sell Gift Cards', 'Buy Books'])
    })
    await step(page, 'And the story map file holds Sell Gift Cards between Shop For Books and Buy Books', async () => {
      await expect.poll(epicsInFile, { timeout: SAVED_MILLISECONDS }).toEqual(['Shop For Books', 'Browse Catalogue', 'Keep Wishlist', 'Sell Gift Cards', 'Buy Books', 'Fill Cart', 'Pay For Order'])
    })
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })

  test('Add a sub-epic after another, named as it is added', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in the Story UI', () => openBookshop(page))
    await step(page, 'When the Story Designer adds the sub-epic Compare Prices after Browse Catalogue', async () => addNamed(page, await laneNamed(page, 'sub-epic', 'Browse Catalogue'), 'Add SubEpic', 'Compare Prices'))
    await step(page, 'Then the story map file holds Compare Prices between Browse Catalogue and Keep Wishlist, under Shop For Books', async () => {
      await expect.poll(epicsInFile, { timeout: SAVED_MILLISECONDS }).toEqual(['Shop For Books', 'Browse Catalogue', 'Compare Prices', 'Keep Wishlist', 'Buy Books', 'Fill Cart', 'Pay For Order'])
      expect(fixtureText(MAP_FILE)).toMatch(/^## \(E\) Compare Prices\r?$/m)
    })
    await step(page, 'And the Story UI shows Compare Prices', async () => expect(await laneNamed(page, 'sub-epic', 'Compare Prices')).toBeVisible())
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })

  test('Add a story after another, named as it is added', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in the Story UI', () => openBookshop(page))
    await step(page, 'When the Story Designer adds the story Read Reviews after View Book', () => addNamed(page, storyCard(page, 'View Book'), 'Add Story', 'Read Reviews'))
    await step(page, 'Then the Story UI shows Read Reviews, at once', () => expect(storyCard(page, 'Read Reviews')).toBeVisible({ timeout: AT_ONCE_MILLISECONDS }))
    await step(page, 'And the story map file holds Read Reviews after View Book, in Browse Catalogue', async () => {
      await expect.poll(storiesInFile, { timeout: SAVED_MILLISECONDS }).toEqual(['Search Books', 'View Book', 'Read Reviews', 'Add Book To Wishlist', 'Share Wishlist', 'Add Book To Cart', 'Empty Cart', 'Enter Card Details', 'Print Receipt'])
    })
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })

  test('Cancel an add', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in the Story UI', () => openBookshop(page))
    await step(page, 'When the Story Designer starts adding a story after View Book, then cancels', async () => {
      await storyCard(page, 'View Book').getByTitle('Add Story', { exact: true }).click()
      const asked = page.getByRole('dialog', { name: 'Add Story dialog' })
      await asked.getByRole('textbox').fill('Read Reviews')
      await asked.getByRole('button', { name: 'Cancel' }).click()
    })
    await step(page, 'Then the Story UI shows no Read Reviews', async () => {
      await page.waitForTimeout(NOTHING_SENT_MILLISECONDS)
      await expect(storyCard(page, 'Read Reviews')).toHaveCount(0)
    })
    await step(page, 'And the story map file is as it was', () => expect(contentLines(fixtureText(MAP_FILE))).toEqual(contentLines(STORY_MAP)))
  })

  // A node has a name on the map whatever is typed, so a name cleared and left saves nothing.
  test('Clear an epic name and leave it', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in the Story UI', () => openBookshop(page))
    const shopForBooks = await laneNamed(page, 'epic', 'Shop For Books')
    await step(page, 'When the Story Designer clears the name of Shop For Books and leaves it', () => typeOverName(page, nameField(shopForBooks), ''))
    await step(page, 'Then the Story UI shows Shop For Books again', () => expect(nameField(shopForBooks)).toHaveValue('Shop For Books'))
    await step(page, 'And the story map file is as it was', async () => {
      await page.waitForTimeout(NOTHING_SENT_MILLISECONDS)
      expect(contentLines(fixtureText(MAP_FILE))).toEqual(contentLines(STORY_MAP))
    })
  })

  test('Clear a story name and leave it', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in the Story UI', () => openBookshop(page))
    await step(page, 'When the Story Designer clears the name of View Book and leaves it', () => typeOverName(page, storyCard(page, 'View Book').locator('.story-name-input'), ''))
    await step(page, 'Then the Story UI shows View Book again', () => expect(storyCard(page, 'View Book')).toBeVisible())
    await step(page, 'And the story map file is as it was', async () => {
      await page.waitForTimeout(NOTHING_SENT_MILLISECONDS)
      expect(contentLines(fixtureText(MAP_FILE))).toEqual(contentLines(STORY_MAP))
    })
  })
})

// This repository's own story map, its thin slice and every story file beside it: a delete on it is read back through a
// graph of hundreds of stories, each sub-epic's scenarios file beside the map, which the bookshop map never shows.
const REPOSITORY = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..', '..')
const REAL_OPENED_MILLISECONDS = 180_000
const REAL_SCENARIO_MILLISECONDS = 420_000

// The sub-epics of the real map, top down, each with its stories in the order the file writes them.
function subEpicsInFile(): { name: string; stories: string[] }[] {
  const found: { name: string; stories: string[] }[] = []
  for (const line of fixtureText(MAP_FILE).split(/\r?\n/)) {
    const subEpic = /^## \(E\) (.+?)(?: <!--.*)?$/.exec(line)
    const story = /^### \(S\) (?:.*? --> )?(.+?)(?: <!--.*)?$/.exec(line)
    if (subEpic) found.push({ name: subEpic[1].trim(), stories: [] })
    else if (story && found.length) found.at(-1)!.stories.push(story[1].trim())
  }
  return found
}

test.describe('Add, Remove And Rename Map Nodes', () => {
  test.setTimeout(REAL_SCENARIO_MILLISECONDS)

  test.beforeEach(() => {
    for (const folder of ['.context', 'story_tests']) rmSync(join(fixtureRoot, folder), { recursive: true, force: true })
    cpSync(join(REPOSITORY, '.context', 'story-map.md'), join(fixtureRoot, MAP_FILE))
    cpSync(join(REPOSITORY, '.context', 'thin-slice.md'), join(fixtureRoot, THIN_SLICE_FILE))
    cpSync(join(REPOSITORY, 'story_tests'), join(fixtureRoot, 'story_tests'), { recursive: true, filter: source => !source.endsWith('.png') })
  })

  test('Delete two stories whose sub-epic has a scenarios file, one straight after the other', async ({ page }) => {
    const [first] = subEpicsInFile().filter(each => each.stories.length >= 3)
    const [, deleted, next] = first.stories
    const storiesOfFirst = () => subEpicsInFile().find(each => each.name === first.name)?.stories ?? []
    await step(page, "Given the Story Designer has this repository's story map open in the Story UI", () => openStoryUi(page, deleted, REAL_OPENED_MILLISECONDS))
    const before = contentLines(fixtureText(MAP_FILE))
    await step(page, `When the Story Designer deletes ${deleted}, sure of it`, () => pressDelete(page, storyCard(page, deleted), 'Delete Story'))
    // The save takes seconds on a map this size; the page takes the story off as the yes is clicked.
    await step(page, `Then the Story UI no longer shows ${deleted}, at once`, () => expect(storyCard(page, deleted)).toHaveCount(0, { timeout: AT_ONCE_MILLISECONDS }))
    await step(page, `And the story map file no longer holds ${deleted}, saved in seconds`, async () => {
      await expect.poll(storiesOfFirst, { timeout: SAVED_MILLISECONDS }).not.toContain(deleted)
    })
    await step(page, `When the Story Designer at once deletes ${next}, sure of it`, () => pressDelete(page, storyCard(page, next), 'Delete Story'))
    await step(page, `Then the story map file no longer holds ${next}, saved in seconds`, async () => {
      await expect.poll(storiesOfFirst, { timeout: SAVED_MILLISECONDS }).not.toContain(next)
    })
    await step(page, `And the Story UI no longer shows ${next}`, () => expect(storyCard(page, next)).toHaveCount(0, { timeout: SAVED_MILLISECONDS }))
    await step(page, 'And the story map file keeps every other line as it was', () => {
      const after = contentLines(fixtureText(MAP_FILE))
      expect(before.filter(line => !after.includes(line)).every(line => line.includes(deleted) || line.includes(next) || !/^#/.test(line))).toBe(true)
      expect(after.filter(line => !before.includes(line))).toEqual([])
    })
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })
})
