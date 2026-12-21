/**
 * Remove Scenario From Story at the browser tier: the Delete on a scenario of an opened story card and the question it
 * asks, saved through the board's server and the real cdd server into the story's own scenarios file in the throwaway
 * fixture project (space/kanban/app/test-utils/fixture-repo.ts). Nothing here intercepts a request.
 *
 * Story: Remove Scenario From Story (.context/story-map.md, Author Scenarios And Steps).
 */
import { BROWSE_CATALOGUE_SCENARIOS as SCENARIOS, BROWSE_CATALOGUE_SCENARIOS_FILE as SCENARIOS_FILE, contentLines, expect, failureShown, fixtureRoot, fixtureText, openStoryScenarios, pressDelete, resetSessions, scenarioNamesShown, scenarioPanel, scenariosInFile, seedBookshopScenarios, step, test } from '../../../space/kanban/app/tests/story-ui'

// The longest a delete may take to reach the file and the page.
const SAVED_MILLISECONDS = 30_000
const SCENARIO_MILLISECONDS = 180_000
// How long a cancelled delete is given to reach the file, were it wrongly sent.
const NOTHING_SENT_MILLISECONDS = 2_500

// The scenarios file without Search Books' scenario outline and its examples.
const OUTLINE = SCENARIOS.slice(SCENARIOS.indexOf('#### Scenario Outline'), SCENARIOS.indexOf('## Story: View Book'))

test.use({ viewport: { width: 2400, height: 1400 } })

test.beforeEach(() => seedBookshopScenarios())
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Remove Scenario From Story', () => {
  test.setTimeout(SCENARIO_MILLISECONDS)

  test('Delete a scenario outline with its examples', async ({ page }) => {
    await step(page, 'Given the Story Designer has Search Books open in the Story UI, its scenarios shown from its scenarios file', () => openStoryScenarios(page, 'Search Books'))
    await step(page, 'When the Story Designer deletes A shopper searches by a field, sure of it', async () => {
      expect(await pressDelete(page, await scenarioPanel(page, 'A shopper searches by a field'), 'Delete Scenario')).toContain('Delete the scenario "A shopper searches by a field", with 3 steps and 2 examples? Are you sure?')
    })
    await step(page, 'Then the scenarios file no longer holds the outline', async () => {
      await expect.poll(() => scenariosInFile(SCENARIOS_FILE), { timeout: SAVED_MILLISECONDS }).toEqual(['A shopper finds a book by its title', 'A shopper opens a book'])
    })
    await step(page, 'And the scenarios file keeps every other line as it was', () => expect(contentLines(fixtureText(SCENARIOS_FILE))).toEqual(contentLines(SCENARIOS.replace(OUTLINE, ''))))
    await step(page, 'And the Story UI no longer shows the outline', () => expect.poll(() => scenarioNamesShown(page), { timeout: SAVED_MILLISECONDS }).toEqual(['A shopper finds a book by its title']))
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })

  test('Cancel a scenario delete', async ({ page }) => {
    await step(page, 'Given the Story Designer has Search Books open in the Story UI, its scenarios shown from its scenarios file', () => openStoryScenarios(page, 'Search Books'))
    await step(page, 'When the Story Designer presses Delete on A shopper finds a book by its title, then cancels', async () => {
      await pressDelete(page, await scenarioPanel(page, 'A shopper finds a book by its title'), 'Delete Scenario', 'Cancel')
    })
    await step(page, 'Then the Story UI still shows the scenario', async () => {
      await page.waitForTimeout(NOTHING_SENT_MILLISECONDS)
      expect(await scenarioNamesShown(page)).toContain('A shopper finds a book by its title')
    })
    await step(page, 'And the scenarios file is as it was', () => expect(contentLines(fixtureText(SCENARIOS_FILE))).toEqual(contentLines(SCENARIOS)))
  })
})
