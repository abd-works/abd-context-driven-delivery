/**
 * Build, Expand, Rearrange And Plan Story Map at the browser tier: the Story UI page dragging epics, sub-epics and
 * stories, and stories between increments, saved through the board's server and the real cdd server into the story
 * map and thin slice files of the throwaway fixture project (space/kanban/app/test-utils/fixture-repo.ts).
 *
 * Stories: Rearrange Map Nodes By Dragging, Assign Stories To Increments (.context/story-map.md). Each scenario makes
 * two moves one straight after the other, as a person does, while the page reads the map every two seconds and the cdd
 * server checks each edit: a save that reads its own write back from the knowledge graph while another call changes
 * the graph, or that loads a map the graph is still reading, is refused, and only a run of the whole stack shows it.
 * Nothing here intercepts a request.
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'

import { expect, fixtureRoot, resetSessions, seedActive, step, test, writeInto } from '../../../space/kanban/app/tests/story-ui'
import type { Locator, Page } from '../../../space/kanban/app/tests/story-ui'

const MAP_FILE = '.context/story-map.md'
const THIN_SLICE_FILE = '.context/thin-slice.md'
// The longest the page may take to open: the first show reads the whole working copy into the session's graph.
const OPENED_MILLISECONDS = 60_000
// The longest a save may take to reach the file once the page shows the map: a move writes only the moved node's lines
// and moves it on the graph the server holds, so it saves in seconds, the second of two as fast as the first.
const SAVED_MILLISECONDS = 10_000
const SCENARIO_MILLISECONDS = 240_000
const DRAG_STEPS = 12

// Seed: the bookshop story map, two epics of two sub-epics, each of three stories.
const STORY_MAP = `# (E) Shop For Books

## (E) Browse Catalogue

### (S) Shopper --> Search Books

### (S) Shopper --> View Book

### (S) Shopper --> Filter Books

## (E) Keep Wishlist

### (S) Shopper --> Add Book To Wishlist

### (S) Shopper --> Remove Book From Wishlist

### (S) Shopper --> Share Wishlist

# (E) Buy Books

## (E) Fill Cart

### (S) Shopper --> Add Book To Cart

### (S) Shopper --> Change Quantity

### (S) Shopper --> Empty Cart

## (E) Pay For Order

### (S) Shopper --> Enter Card Details

### (S) Shopper --> Confirm Order

### (S) Shopper --> Print Receipt
`

// Seed: the bookshop thin slice, two increments delivering some of its stories.
const THIN_SLICE = `# Thin slicing

## Increments

### Increment 1: Browse

**Stories in this increment:**

- *Search Books*
- *View Book*

### Increment 2: Buy

**Stories in this increment:**

- *Add Book To Cart*
- *Enter Card Details*
`

const fileText = (file: string) => readFileSync(join(fixtureRoot, file), 'utf-8')
// The epics, sub-epics or stories the story map file holds, in the order it writes them, each by its name.
const headed = (marker: string) => [...fileText(MAP_FILE).matchAll(new RegExp(`^#+ \\(${marker}\\)(?: \\w+ -->)? (.+?)(?: <!--.*)?$`, 'gm'))].map(found => found[1].trim())
const storiesInFile = () => headed('S')
const epicsInFile = () => headed('E')
// The stories an increment of the thin slice delivers, by name.
const deliveredBy = (increment: string) => {
  const section = fileText(THIN_SLICE_FILE).split(/^### /m).find(part => part.startsWith(`Increment ${increment}`)) ?? ''
  return [...section.matchAll(/^- \*(.+?)\*/gm)].map(found => found[1])
}

// A story's name is written in its card; an epic's, a sub-epic's and an increment's are in a name field, whose value
// the page sets, so they are found by what each field holds.
const storyCard = (page: Page, name: string) => page.locator('.story-card').filter({ has: page.locator('.story-name-input', { hasText: new RegExp(`^${name}$`) }) }).first()
async function named(page: Page, selector: string, name: string): Promise<Locator> {
  const values = await page.locator(selector).evaluateAll(found => found.map(each => (each.querySelector('input, textarea') as HTMLInputElement | HTMLTextAreaElement | null)?.value ?? ''))
  expect(values).toContain(name)
  return page.locator(selector).nth(values.indexOf(name))
}
const epicLane = (page: Page, name: string) => named(page, '.epic-lane', name)
const subEpicLane = (page: Page, name: string) => named(page, '.sub-epic-lane', name)
const incrementRow = (page: Page, name: string) => named(page, '.increment-row', name)
const failureShown = (page: Page) => page.locator('.edit-failure')

// Drag by the handle of from and release on the left edge of onto, so it lands before onto, as a person drags with the
// mouse: the page starts a drag on the task after dragstart, so the pointer moves in steps rather than jumping. What
// happens while the pointer is held over onto, such as another edit of the file, happens just before the release.
async function drag(page: Page, from: Locator, onto: Locator, whileHeld: () => void = () => {}): Promise<void> {
  const handle = from.locator('.drag-handle').first()
  const start = (await handle.boundingBox())!
  await page.mouse.move(start.x + start.width / 2, start.y + start.height / 2)
  await page.mouse.down()
  const end = (await onto.boundingBox())!
  await page.mouse.move(end.x + 6, end.y + Math.min(end.height / 2, 20), { steps: DRAG_STEPS })
  await page.mouse.move(end.x + 4, end.y + Math.min(end.height / 2, 20), { steps: 2 })
  await page.mouse.up()
  whileHeld()
}

// Drop a story card on an increment's name bar, which takes the story into that increment.
async function dropOnIncrement(page: Page, story: string, increment: string): Promise<void> {
  const handle = storyCard(page, story).locator('.drag-handle').first()
  const start = (await handle.boundingBox())!
  await page.mouse.move(start.x + start.width / 2, start.y + start.height / 2)
  await page.mouse.down()
  const end = (await (await incrementRow(page, increment)).boundingBox())!
  await page.mouse.move(end.x + end.width / 2, end.y + end.height / 2, { steps: DRAG_STEPS })
  await page.mouse.up()
}

async function openStoryUi(page: Page): Promise<void> {
  await page.goto(`/story-map?project=${encodeURIComponent(fixtureRoot)}&file=${encodeURIComponent(MAP_FILE)}`)
  await expect(storyCard(page, 'Print Receipt')).toBeVisible({ timeout: OPENED_MILLISECONDS })
}

// Wide enough to show every story of the bookshop map side by side, so each card a drag reaches is on the screen.
test.use({ viewport: { width: 4000, height: 900 } })

test.beforeEach(() => {
  resetSessions(fixtureRoot)
  writeInto(join(fixtureRoot, MAP_FILE), STORY_MAP)
  writeInto(join(fixtureRoot, THIN_SLICE_FILE), THIN_SLICE)
  seedActive('checkout-flow')
})
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Rearrange Map Nodes By Dragging', () => {
  test.setTimeout(SCENARIO_MILLISECONDS)

  test('Reorder stories under their sub-epic twice in a row', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in the Story UI', () => openStoryUi(page))
    await step(page, 'When the Story Designer drags Filter Books before Search Books', () => drag(page, storyCard(page, 'Filter Books'), storyCard(page, 'Search Books')))
    await step(page, 'Then the story map file holds Filter Books before Search Books', async () => {
      await expect.poll(() => storiesInFile().slice(0, 3), { timeout: SAVED_MILLISECONDS }).toEqual(['Filter Books', 'Search Books', 'View Book'])
    })
    await step(page, 'When the Story Designer at once drags View Book before Filter Books', () => drag(page, storyCard(page, 'View Book'), storyCard(page, 'Filter Books')))
    await step(page, 'Then the story map file holds View Book, Filter Books, Search Books', async () => {
      await expect.poll(() => storiesInFile().slice(0, 3), { timeout: SAVED_MILLISECONDS }).toEqual(['View Book', 'Filter Books', 'Search Books'])
    })
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })

  test('Move a story to another sub-epic and straight back', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in the Story UI', () => openStoryUi(page))
    await step(page, 'When the Story Designer drags Share Wishlist before Add Book To Cart under Fill Cart', () => drag(page, storyCard(page, 'Share Wishlist'), storyCard(page, 'Add Book To Cart')))
    await step(page, 'Then the story map file holds Share Wishlist first under Fill Cart', async () => {
      await expect.poll(() => storiesInFile().slice(5, 9), { timeout: SAVED_MILLISECONDS }).toEqual(['Share Wishlist', 'Add Book To Cart', 'Change Quantity', 'Empty Cart'])
    })
    await step(page, 'When the Story Designer at once drags Share Wishlist back before Add Book To Wishlist', () => drag(page, storyCard(page, 'Share Wishlist'), storyCard(page, 'Add Book To Wishlist')))
    await step(page, 'Then the story map file holds Share Wishlist first under Keep Wishlist', async () => {
      await expect.poll(() => storiesInFile().slice(3, 6), { timeout: SAVED_MILLISECONDS }).toEqual(['Share Wishlist', 'Add Book To Wishlist', 'Remove Book From Wishlist'])
    })
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })

  test('Reorder sub-epics, then epics, one straight after the other', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in the Story UI', () => openStoryUi(page))
    await step(page, 'When the Story Designer drags Pay For Order before Fill Cart', async () => drag(page, await subEpicLane(page, 'Pay For Order'), await subEpicLane(page, 'Fill Cart')))
    await step(page, 'Then the story map file holds Pay For Order before Fill Cart', async () => {
      await expect.poll(epicsInFile, { timeout: SAVED_MILLISECONDS }).toEqual(['Shop For Books', 'Browse Catalogue', 'Keep Wishlist', 'Buy Books', 'Pay For Order', 'Fill Cart'])
    })
    await step(page, 'When the Story Designer at once drags Buy Books before Shop For Books', async () => drag(page, await epicLane(page, 'Buy Books'), await epicLane(page, 'Shop For Books')))
    await step(page, 'Then the story map file holds Buy Books with its sub-epics before Shop For Books', async () => {
      await expect.poll(epicsInFile, { timeout: SAVED_MILLISECONDS }).toEqual(['Buy Books', 'Pay For Order', 'Fill Cart', 'Shop For Books', 'Browse Catalogue', 'Keep Wishlist'])
    })
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })
})

  // A move made after another edit changed the file since the page showed it keeps both: the move names its nodes by
  // identity. When the other edit lands inside the move's own call, the move is refused as changed since it was shown,
  // and the page shows the map again and repeats it by itself (story-map-client.spec.tsx); no browser run can time
  // that, so this run shows the edit written before the move's call.
  test('Move a story while another edit changes the story map file', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in the Story UI', () => openStoryUi(page))
    // The other edit is written while the Story Designer holds the card over its place, so no read of the page's shows it.
    await step(page, 'When another edit adds Gift Wrap Order to the story map file while the Story Designer drags Filter Books before Search Books', () => drag(page, storyCard(page, 'Filter Books'), storyCard(page, 'Search Books'), () => {
      writeInto(join(fixtureRoot, MAP_FILE), `${fileText(MAP_FILE)}\n### (S) Shopper --> Gift Wrap Order\n`)
    }))
    await step(page, 'Then the story map file holds Filter Books before Search Books', async () => {
      await expect.poll(() => storiesInFile().slice(0, 3), { timeout: SAVED_MILLISECONDS }).toEqual(['Filter Books', 'Search Books', 'View Book'])
    })
    await step(page, 'And the story map file still holds Gift Wrap Order', () => expect(storiesInFile()).toContain('Gift Wrap Order'))
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })

test.describe('Assign Stories To Increments', () => {
  test.setTimeout(SCENARIO_MILLISECONDS)

  test('Move a story to another increment and straight back', async ({ page }) => {
    await step(page, 'Given the Story Designer has the bookshop story map open in the Story UI, showing its increments', async () => {
      await openStoryUi(page)
      await page.getByRole('button', { name: 'Increments' }).click()
      await expect(await incrementRow(page, 'Buy')).toBeVisible()
    })
    await step(page, 'When the Story Designer drops View Book on the Buy increment', () => dropOnIncrement(page, 'View Book', 'Buy'))
    await step(page, 'Then the thin slice delivers View Book in Buy, not in Browse', async () => {
      await expect.poll(() => deliveredBy('2').includes('View Book') && !deliveredBy('1').includes('View Book'), { timeout: SAVED_MILLISECONDS }).toBe(true)
    })
    await step(page, 'When the Story Designer at once drops View Book back on the Browse increment', () => dropOnIncrement(page, 'View Book', 'Browse'))
    await step(page, 'Then the thin slice delivers View Book in Browse again', async () => {
      await expect.poll(() => deliveredBy('1').includes('View Book') && !deliveredBy('2').includes('View Book'), { timeout: SAVED_MILLISECONDS }).toBe(true)
    })
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })
})
