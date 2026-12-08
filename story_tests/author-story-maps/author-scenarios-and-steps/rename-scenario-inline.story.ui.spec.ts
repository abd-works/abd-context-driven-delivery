/**
 * Rename Scenario Inline at the browser tier: a scenario's name field on an opened story card, saved through the board's
 * server and the real cdd server into the story's own scenarios file in the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts). Nothing here intercepts a request.
 *
 * Story: Rename Scenario Inline (.context/story-map.md, Author Scenarios And Steps).
 */
import { BROWSE_CATALOGUE_SCENARIOS as SCENARIOS, BROWSE_CATALOGUE_SCENARIOS_FILE as SCENARIOS_FILE, contentLines, expect, failureShown, fieldHolding, fixtureRoot, fixtureText, openStoryScenarios, resetSessions, scenarioNamesShown, scenariosInFile, seedBookshopScenarios, step, test, typeInto } from '../../../space/kanban/app/tests/story-ui'

// The longest a rename may take to reach the file and the page.
const SAVED_MILLISECONDS = 30_000
const SCENARIO_MILLISECONDS = 180_000

test.use({ viewport: { width: 2400, height: 1400 } })

test.beforeEach(() => seedBookshopScenarios())
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Rename Scenario Inline', () => {
  test.setTimeout(SCENARIO_MILLISECONDS)

  test('Rename a scenario kept in the story\'s scenarios file', async ({ page }) => {
    await step(page, 'Given the Story Designer has Search Books open in the Story UI, its scenarios shown from its scenarios file', () => openStoryScenarios(page, 'Search Books'))
    await step(page, 'When the Story Designer types A shopper finds a book by title over A shopper finds a book by its title, and presses Enter', async () => {
      await typeInto(await fieldHolding(page, '.scenario-name-input', 'A shopper finds a book by its title'), 'A shopper finds a book by title')
    })
    await step(page, 'Then the scenarios file names the scenario A shopper finds a book by title', async () => {
      await expect.poll(() => scenariosInFile(SCENARIOS_FILE), { timeout: SAVED_MILLISECONDS }).toEqual(['A shopper finds a book by title', 'A shopper searches by a field', 'A shopper opens a book'])
    })
    await step(page, 'And the scenarios file keeps every other line as it was', () => {
      expect(contentLines(fixtureText(SCENARIOS_FILE))).toEqual(contentLines(SCENARIOS.replace('Scenario: A shopper finds a book by its title', 'Scenario: A shopper finds a book by title')))
    })
    await step(page, 'And the Story UI shows the new name', () => expect.poll(() => scenarioNamesShown(page), { timeout: SAVED_MILLISECONDS }).toContain('A shopper finds a book by title'))
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })
})
