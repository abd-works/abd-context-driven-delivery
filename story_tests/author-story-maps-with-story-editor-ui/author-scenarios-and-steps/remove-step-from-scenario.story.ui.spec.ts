/**
 * Remove Step From Scenario at the browser tier: the Delete on a step of an opened story card and the question it asks,
 * saved through the board's server and the real cdd server into the story's own scenarios file in the throwaway fixture
 * project (space/kanban/app/test-utils/fixture-repo.ts). Nothing here intercepts a request.
 *
 * Story: Remove Step From Scenario (.context/story-map.md, Author Scenarios And Steps).
 */
import { BROWSE_CATALOGUE_SCENARIOS as SCENARIOS, BROWSE_CATALOGUE_SCENARIOS_FILE as SCENARIOS_FILE, contentLines, expect, failureShown, fieldValues, fixtureRoot, fixtureText, openStoryScenarios, pressDelete, resetSessions, scenarioPanel, seedBookshopScenarios, step, stepRow, test } from '../../../space/kanban/app/tests/story-ui'

// The longest a delete may take to reach the file and the page.
const SAVED_MILLISECONDS = 30_000
const SCENARIO_MILLISECONDS = 180_000

test.use({ viewport: { width: 2400, height: 1400 } })

test.beforeEach(() => seedBookshopScenarios())
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Remove Step From Scenario', () => {
  test.setTimeout(SCENARIO_MILLISECONDS)

  test('Delete a step', async ({ page }) => {
    await step(page, 'Given the Story Designer has Search Books open in the Story UI, its scenarios shown from its scenarios file', () => openStoryScenarios(page, 'Search Books'))
    await step(page, 'When the Story Designer deletes the step the shopper searches for Dune, sure of it', async () => {
      expect(await pressDelete(page, await stepRow(page, 'the shopper searches for Dune'), 'Delete Step')).toContain('Delete the step "the shopper searches for Dune"? Are you sure?')
    })
    await step(page, 'Then the scenarios file no longer holds the step, and keeps every other line as it was', async () => {
      await expect.poll(() => contentLines(fixtureText(SCENARIOS_FILE)), { timeout: SAVED_MILLISECONDS }).toEqual(contentLines(SCENARIOS.replace('*When* the shopper searches for Dune  \n', '')))
    })
    await step(page, 'And the Story UI shows the scenario\'s other two steps', async () => {
      const panel = await scenarioPanel(page, 'A shopper finds a book by its title')
      await expect.poll(() => fieldValues(panel, '.step-text-input'), { timeout: SAVED_MILLISECONDS }).toEqual(['a catalogue holding Dune', 'the results show Dune'])
    })
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })

  test("Delete a scenario's last step", async ({ page }) => {
    await step(page, 'Given the Story Designer has Search Books open in the Story UI, its scenario A shopper finds a book by its title ending at the step the results show Dune', () => openStoryScenarios(page, 'Search Books'))
    await step(page, 'When the Story Designer deletes the step the results show Dune, sure of it', async () => {
      expect(await pressDelete(page, await stepRow(page, 'the results show Dune'), 'Delete Step')).toContain('Delete the step "the results show Dune"? Are you sure?')
    })
    // The whole text, not its content lines, so the two spaces a step line ends in are compared too.
    const left = SCENARIOS.replace('*When* the shopper searches for Dune  \n*Then* the results show Dune\n', '*When* the shopper searches for Dune\n')
    await step(page, 'Then the scenarios file ends the scenario at the step the shopper searches for Dune, written without the line break a step another step follows ends in', async () => {
      await expect.poll(() => fixtureText(SCENARIOS_FILE).replace(/\r\n/g, '\n').split('\n').find(line => line.includes('the shopper searches for Dune')), { timeout: SAVED_MILLISECONDS }).toBe('*When* the shopper searches for Dune')
    })
    await step(page, 'And the scenarios file keeps every other line as it was', () => expect(fixtureText(SCENARIOS_FILE).replace(/\r\n/g, '\n')).toBe(left))
  })
})
