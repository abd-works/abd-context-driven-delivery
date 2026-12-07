/**
 * Read Violations In The Violations Window at the browser tier: the scenarios that only the board app's page shows.
 *
 * Scenarios: story_tests/interact-with-knowledge-graph-using-ui-components/review-violations-in-a-violations-window/read-violations-in-the-violations-window/read_violations_in_the_violations_window_story.test.md. The Python tiers
 * replay the rest from read-violations-in-the-violations-window.story.shared.py.
 *
 * Each scenario runs against the board app built and served on the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts) with its real cdd server. A Given seeds the fixture project's
 * `.sessions/`, where Validate saves its reports and writes its validate lines; a chat is `FakeChat`, which checks in
 * through the board's server as the cdd-board mod does.
 */

import { join } from 'node:path'

import { catchFilesAppLinks, CHECKOUT_FLOW_REPORTS, expect, fixtureRoot, openBoard, openStoryMapReport, reportPanel, resetSessions, step, test, writeInto } from '../../../../space/kanban/app/tests/story-ui'

// What a validate cut off before it saved its result leaves: the report it claimed, empty, newer than the fixture's own.
const CUT_OFF_REPORT = 'stories-story-map-20261101T110000'

test.beforeEach(() => resetSessions(fixtureRoot))
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Open Validation Report', () => {
  test.describe("Open a violation's file at its line", () => {
    test('Then the Files app opens .context/story-map.md at line 6', async ({ page }) => {
      const opened = await catchFilesAppLinks(page)
      await openBoard(page)
      await (await openStoryMapReport(page)).getByRole('button', { name: '.context/story-map.md:6', exact: true }).click()
      await expect.poll(async () => (await opened()).map(url => [url.searchParams.get('file'), url.searchParams.get('line')])).toEqual([['.context/story-map.md', '6']])
    })
  })

  // A validate cut off before it saved its result, such as by its cdd server restarting, leaves the report it
  // claimed: the board says so and offers to validate again, never 0 violations.
  test('Say a validate did not finish', async ({ page }) => {
    await step(page, "Given checkout-flow's latest story_map report was left by a validate cut off before it saved its result", async () => {
      writeInto(join(CHECKOUT_FLOW_REPORTS, `${CUT_OFF_REPORT}.md`), '')
    })
    await step(page, 'When the Person opens the story_map report', async () => {
      // The chat bar's link to a fidelity's report, which opens its panel as a press on the board does.
      await page.goto('/?report=checkout-flow&fidelity=stories-story-map')
      await expect(reportPanel(page)).toBeVisible({ timeout: 20_000 })
    })
    await step(page, 'Then the report panel says the validate did not finish, in place of counting violations', async () => {
      await expect(reportPanel(page).getByText('This validate did not finish')).toBeVisible()
      await expect(page.locator('.report-stat')).toHaveCount(0)
    })
    await step(page, 'And it offers to validate the story_map again', async () => {
      await expect(reportPanel(page).getByRole('button', { name: 'Validate again' })).toBeVisible()
    })
  })
})
