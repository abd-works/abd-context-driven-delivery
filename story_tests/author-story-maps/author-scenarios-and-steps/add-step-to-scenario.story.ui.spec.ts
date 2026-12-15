/**
 * Add Step To Scenario at the browser tier: the + beside Steps on a scenario of an opened story card, then the new step's
 * text typed over, saved through the board's server and the real cdd server into the story's own scenarios file in the
 * throwaway fixture project (space/kanban/app/test-utils/fixture-repo.ts). Nothing here intercepts a request.
 *
 * Story: Add Step To Scenario (.context/story-map.md, Author Scenarios And Steps).
 */
import { BROWSE_CATALOGUE_SCENARIOS as SCENARIOS, BROWSE_CATALOGUE_SCENARIOS_FILE as SCENARIOS_FILE, contentLines, expect, failureShown, fieldHolding, fieldValues, fixtureRoot, fixtureText, openStoryScenarios, resetSessions, scenarioPanel, seedBookshopScenarios, step, test, typeInto } from '../../../space/kanban/app/tests/story-ui'

// The longest an add or an edit may take to reach the file and the page.
const SAVED_MILLISECONDS = 30_000
const SCENARIO_MILLISECONDS = 180_000

const LAST_STEP = '*Then* the results show Dune\n'
// The scenarios template ends every step line another step line follows in two spaces, a markdown line break, so the
// step that was last gains one when a step is added after it (card a5a69512f194).
const LAST_STEP_FOLLOWED = '*Then* the results show Dune  \n'

test.use({ viewport: { width: 2400, height: 1400 } })

test.beforeEach(() => seedBookshopScenarios())
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Add Step To Scenario', () => {
  test.setTimeout(SCENARIO_MILLISECONDS)

  test('Add a step, then write what it says', async ({ page }) => {
    await step(page, 'Given the Story Designer has Search Books open in the Story UI, its scenarios shown from its scenarios file', () => openStoryScenarios(page, 'Search Books'))
    await step(page, 'When the Story Designer presses Add Step on A shopper finds a book by its title', async () => {
      await (await scenarioPanel(page, 'A shopper finds a book by its title')).getByTitle('Add Step', { exact: true }).click()
    })
    await step(page, 'Then the scenarios file holds Given New step after the scenario\'s last step', async () => {
      await expect.poll(() => contentLines(fixtureText(SCENARIOS_FILE)), { timeout: SAVED_MILLISECONDS }).toEqual(contentLines(SCENARIOS.replace(LAST_STEP, `${LAST_STEP_FOLLOWED}*Given* New step\n`)))
    })
    await step(page, 'And the Story UI shows New step last in the scenario', async () => {
      const panel = await scenarioPanel(page, 'A shopper finds a book by its title')
      await expect.poll(() => fieldValues(panel, '.step-text-input'), { timeout: SAVED_MILLISECONDS }).toEqual(['a catalogue holding Dune', 'the shopper searches for Dune', 'the results show Dune', 'New step'])
    })
    await step(page, 'When the Story Designer types the result names its author over New step, and presses Enter', async () => {
      await typeInto(await fieldHolding(page, '.step-text-input', 'New step'), 'the result names its author')
    })
    await step(page, 'Then the scenarios file holds what the new step says', async () => {
      await expect.poll(() => contentLines(fixtureText(SCENARIOS_FILE)), { timeout: SAVED_MILLISECONDS }).toEqual(contentLines(SCENARIOS.replace(LAST_STEP, `${LAST_STEP_FOLLOWED}*Given* the result names its author\n`)))
    })
    await step(page, 'And the Story UI shows no failed save', () => expect(failureShown(page)).toHaveCount(0))
  })
})
