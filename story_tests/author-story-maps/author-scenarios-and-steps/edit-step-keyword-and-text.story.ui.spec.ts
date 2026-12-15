/**
 * Edit Step Keyword And Text at the browser tier: a step's text field on an opened story card, saved through the board's
 * server and the real cdd server into the story's own scenarios file in the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts). Nothing here intercepts a request. A keyword changed on its own is not
 * sent yet (no step tool changes a keyword), so only the text is tested here.
 *
 * Story: Edit Step Keyword And Text (.context/story-map.md, Author Scenarios And Steps).
 */
import { BROWSE_CATALOGUE_SCENARIOS as SCENARIOS, BROWSE_CATALOGUE_SCENARIOS_FILE as SCENARIOS_FILE, contentLines, expect, failureShown, fieldHolding, fieldValues, fixtureRoot, fixtureText, openStoryScenarios, resetSessions, seedBookshopScenarios, step, test, typeInto } from '../../../space/kanban/app/tests/story-ui'

// The longest an edit may take to reach the file and the page.
const SAVED_MILLISECONDS = 30_000
const SCENARIO_MILLISECONDS = 180_000

test.use({ viewport: { width: 2400, height: 1400 } })

test.beforeEach(() => seedBookshopScenarios())
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Edit Step Keyword And Text', () => {
  test.setTimeout(SCENARIO_MILLISECONDS)

  test('Edit what a step says', async ({ page }) => {
    await step(page, 'Given the Story Designer has Search Books open in the Story UI, its scenarios shown from its scenarios file', () => openStoryScenarios(page, 'Search Books'))
    await step(page, 'When the Story Designer types the shopper searches for the title Dune over the shopper searches for Dune, and presses Enter', async () => {
      await typeInto(await fieldHolding(page, '.step-text-input', 'the shopper searches for Dune'), 'the shopper searches for the title Dune')
    })
    await step(page, 'Then the scenarios file holds the step as typed, and every other line as it was', async () => {
      await expect.poll(() => contentLines(fixtureText(SCENARIOS_FILE)), { timeout: SAVED_MILLISECONDS }).toEqual(contentLines(SCENARIOS.replace('*When* the shopper searches for Dune', '*When* the shopper searches for the title Dune')))
    })
    await step(page, 'And the Story UI shows the step as typed', () => expect.poll(() => fieldValues(page, '.step-text-input'), { timeout: SAVED_MILLISECONDS }).toContain('the shopper searches for the title Dune'))
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })
})
