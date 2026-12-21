/**
 * Add, Edit, Remove And Reorder Example Lines at the browser tier: a cell of a scenario outline's examples table and the
 * Delete on an example line, on an opened story card, saved through the board's server and the real cdd server into the
 * story's own scenarios file in the throwaway fixture project (space/kanban/app/test-utils/fixture-repo.ts). Nothing here
 * intercepts a request. The Story UI has no control to add or reorder an example line yet.
 *
 * Story: Add, Edit, Remove And Reorder Example Lines (.context/story-map.md, Author Examples).
 */
import { BROWSE_CATALOGUE_SCENARIOS as SCENARIOS, BROWSE_CATALOGUE_SCENARIOS_FILE as SCENARIOS_FILE, contentLines, expect, failureShown, fixtureRoot, fixtureText, openStoryScenarios, pressDelete, resetSessions, seedBookshopScenarios, step, test, typeInto } from '../../../space/kanban/app/tests/story-ui'
import type { Page } from '../../../space/kanban/app/tests/story-ui'

// The longest an edit or a delete may take to reach the file and the page: a cell took about 15 seconds by hand.
const SAVED_MILLISECONDS = 30_000
const SCENARIO_MILLISECONDS = 180_000

// An example's cell, labelled by its column and the example's name.
const cell = (page: Page, column: string, example: string) => page.getByLabel(`${column} of ${example}`, { exact: true })
const exampleLine = (page: Page, example: string) => page.locator('.example-block tbody tr').filter({ has: cell(page, 'title', example) })

test.use({ viewport: { width: 2400, height: 1400 } })

test.beforeEach(() => seedBookshopScenarios())
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Add, Edit, Remove And Reorder Example Lines', () => {
  test.setTimeout(SCENARIO_MILLISECONDS)

  test('Edit a cell of an example line', async ({ page }) => {
    await step(page, 'Given the Story Designer has Search Books open in the Story UI, its outline\'s examples shown from its scenarios file', () => openStoryScenarios(page, 'Search Books'))
    await step(page, 'When the Story Designer types Persuasion over Emma, the title of example-2, and presses Enter', () => typeInto(cell(page, 'title', 'example-2'), 'Persuasion'))
    await step(page, 'Then the scenarios file holds Persuasion in that line, and every other line as it was', async () => {
      await expect.poll(() => contentLines(fixtureText(SCENARIOS_FILE)), { timeout: SAVED_MILLISECONDS }).toEqual(contentLines(SCENARIOS.replace('| Emma | author |', '| Persuasion | author |')))
    })
    await step(page, 'And the Story UI shows Persuasion in the cell', () => expect(cell(page, 'title', 'example-2')).toHaveValue('Persuasion', { timeout: SAVED_MILLISECONDS }))
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })

  test('Delete an example line', async ({ page }) => {
    await step(page, 'Given the Story Designer has Search Books open in the Story UI, its outline\'s examples shown from its scenarios file', () => openStoryScenarios(page, 'Search Books'))
    await step(page, 'When the Story Designer deletes example-2, sure of it', async () => {
      expect(await pressDelete(page, exampleLine(page, 'example-2'), 'Delete Example')).toContain('Delete the example "example-2"? Are you sure?')
    })
    await step(page, 'Then the scenarios file no longer holds that line, and keeps every other line as it was', async () => {
      await expect.poll(() => contentLines(fixtureText(SCENARIOS_FILE)), { timeout: SAVED_MILLISECONDS }).toEqual(contentLines(SCENARIOS.replace('| Emma | author |\n', '')))
    })
    await step(page, 'And the Story UI shows only example-1', async () => {
      await expect(cell(page, 'title', 'example-2')).toHaveCount(0, { timeout: SAVED_MILLISECONDS })
      await expect(cell(page, 'title', 'example-1')).toHaveValue('Dune')
    })
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })
})
