/**
 * Add Scenario To Story at the browser tier: the + beside Scenarios on an opened story card, saved through the board's
 * server and the real cdd server into the story's own scenarios file in the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts). Nothing here intercepts a request.
 *
 * Story: Add Scenario To Story (.context/story-map.md, Author Scenarios And Steps).
 */
import { BROWSE_CATALOGUE_SCENARIOS as SCENARIOS, BROWSE_CATALOGUE_SCENARIOS_FILE as SCENARIOS_FILE, contentLines, expect, failureShown, fixtureRoot, fixtureText, openStoryScenarios, resetSessions, scenarioNamesShown, scenariosInFile, seedBookshopScenarios, step, test } from '../../../space/kanban/app/tests/story-ui'

// The longest an add may take to reach the file and the page.
const SAVED_MILLISECONDS = 30_000
const SCENARIO_MILLISECONDS = 180_000

test.use({ viewport: { width: 2400, height: 1400 } })

test.beforeEach(() => seedBookshopScenarios())
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Add Scenario To Story', () => {
  test.setTimeout(SCENARIO_MILLISECONDS)

  test('Add a scenario to a story whose scenarios file holds its scenarios', async ({ page }) => {
    await step(page, 'Given the Story Designer has Search Books open in the Story UI, its scenarios shown from its scenarios file', () => openStoryScenarios(page, 'Search Books'))
    await step(page, 'When the Story Designer presses Add Scenario', () => page.getByTitle('Add Scenario', { exact: true }).click())
    await step(page, 'Then the scenarios file holds New Scenario after Search Books\' last scenario', async () => {
      await expect.poll(() => scenariosInFile(SCENARIOS_FILE), { timeout: SAVED_MILLISECONDS }).toEqual(['A shopper finds a book by its title', 'A shopper searches by a field', 'New Scenario', 'A shopper opens a book'])
    })
    await step(page, 'And the scenarios file keeps every other line as it was', () => {
      expect(contentLines(fixtureText(SCENARIOS_FILE))).toEqual(contentLines(SCENARIOS.replace('## Story: View Book', '#### Scenario: New Scenario\n\n## Story: View Book')))
    })
    await step(page, 'And the Story UI shows New Scenario under Search Books', async () => {
      await expect.poll(() => scenarioNamesShown(page), { timeout: SAVED_MILLISECONDS }).toEqual(['A shopper finds a book by its title', 'A shopper searches by a field', 'New Scenario'])
    })
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })
})
