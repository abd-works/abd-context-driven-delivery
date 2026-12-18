/**
 * Guide Work Through Practices at the browser tier: the scenarios, and the Thens of the Python tiers' scenarios, that
 * only the board app's page shows.
 *
 * Scenarios: story_tests/move-work-forward-on-board/guide-work-through-practices-on-board/guide_work_through_practices_on_board_story.test.md; Add Active Ticket To System Prompt is in story_tests/move-work-forward-from-chat-bar/see-work-in-chat-bar/see_work_in_chat_bar_story.test.md. The Python tiers
 * replay the rest from guide-work-through-practices.story.shared.py.
 *
 * Each scenario runs against the board app built and served on the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts) with its real cdd server. A Given seeds the fixture project's
 * `.sessions/`; a chat is `FakeChat`, which checks in through the board's server as the cdd-board mod does.
 *
 * Left out here: Add Active Ticket To System Prompt (all three), because the cdd-board mod in harness/chat-ui composes
 * the system prompt, not the board app.
 */

import { BOARD_POST_HEADERS, card, connectChat, dragCard, expect, fixtureRoot, generatedLine, openBoard, openCardOf, receivedBy, resetSessions, seedActive, test, toast, turnOffActiveSessionOnly, validatedLine, waitForChat, waitForNoChat, writeSession } from '../../../../../space/kanban/app/tests/story-ui'
import type { Locator, Page } from '../../../../../space/kanban/app/tests/story-ui'

const RESTING_MILLISECONDS = 500
const STILL_CLOSED_MILLISECONDS = 800

const details = (page: Page) => page.locator('.details-body')
const tileIn = (where: Locator, slug: string) => where.locator(`[data-tile="${slug}"]`)
const barOf = (where: Locator, slug: string) => tileIn(where, slug).locator('.expansion')
const pressTile = (where: Locator, slug: string) => tileIn(where, slug).locator('.tile-name').click()

async function selectTicket(page: Page, ticket: string, title: string): Promise<void> {
  await card(page, ticket).getByRole('button', { name: `Show ${title}` }).click({ position: { x: 4, y: 4 } })
  await expect(page.locator('.details-title h2')).toHaveText(title)
}

test.beforeEach(() => resetSessions(fixtureRoot))
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Open Practice Tile', () => {
  test.describe('Open a tile on a short hover', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      const opened = await openCardOf(page, 'billing-report')
      await tileIn(opened, 'stories-story-map').hover()
      await page.waitForTimeout(RESTING_MILLISECONDS)
    })

    test("Then the story_map tile's action bar opens above the grid, at full width", async ({ page }) => {
      const opened = page.locator('[data-open-card="billing-report"]')
      await expect(opened.locator('.expansion')).toBeVisible()
      const inside = await opened.evaluate(element => element.clientWidth - parseFloat(getComputedStyle(element).paddingLeft) - parseFloat(getComputedStyle(element).paddingRight))
      expect((await opened.locator('.expansion').boundingBox())!.width).toBeGreaterThanOrEqual(inside - 1)
    })

    test.describe('the Person moves the pointer away', () => {
      test.beforeEach(async ({ page }) => {
        await expect(page.locator('[data-open-card="billing-report"] .expansion')).toBeVisible()
        await page.locator('.board-header').hover()
      })

      test('Then the action bar closes', async ({ page }) => {
        await expect(page.locator('[data-open-card="billing-report"] .expansion')).toHaveCount(0)
      })
    })
  })

  test.describe('Keep a pressed tile open', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await selectTicket(page, 'billing-report', 'Billing report')
      await pressTile(details(page), 'stories-story-map')
      await page.locator('.board-header').hover()
      await page.waitForTimeout(STILL_CLOSED_MILLISECONDS)
    })

    test('Then the story_map action bar stays open after the pointer leaves', async ({ page }) => {
      await expect(barOf(details(page), 'stories-story-map')).toBeVisible()
    })

    test.describe('the Person presses the story_map tile again', () => {
      test.beforeEach(async ({ page }) => {
        await pressTile(details(page), 'stories-story-map')
      })

      test('Then the story_map action bar closes', async ({ page }) => {
        await expect(barOf(details(page), 'stories-story-map')).toHaveCount(0)
      })
    })
  })

  test.describe('Keep two pressed tiles open at once', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      // A bar's action is off on a ticket that is not the active session while Active session only is on.
      await turnOffActiveSessionOnly(page)
      await selectTicket(page, 'billing-report', 'Billing report')
      await pressTile(details(page), 'stories-story-map')
      await pressTile(details(page), 'ddd-bounded-context')
    })

    test('Then both action bars are open', async ({ page }) => {
      await expect(details(page).locator('[data-tile="stories-story-map"] .expansion, [data-tile="ddd-bounded-context"] .expansion')).toHaveCount(2)
    })

    test.describe('the Person chooses sketch on the bounded_context bar', () => {
      test.beforeEach(async ({ page }) => {
        await barOf(details(page), 'ddd-bounded-context').getByRole('combobox', { name: 'Action' }).selectOption('sketch')
      })

      test("Then only the bounded_context bar's action is sketch", async ({ page }) => {
        const actions = [await barOf(details(page), 'ddd-bounded-context').getByRole('combobox', { name: 'Action' }).inputValue(), await barOf(details(page), 'stories-story-map').getByRole('combobox', { name: 'Action' }).inputValue()]
        expect(actions).toEqual(['sketch', 'generate'])
      })
    })
  })

  test.describe('Open a hovered tile beside a pressed one', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      const opened = await openCardOf(page, 'billing-report')
      await pressTile(opened, 'stories-story-map')
      await tileIn(opened, 'ux-ia').hover()
      await page.waitForTimeout(RESTING_MILLISECONDS)
    })

    test('Then the ia bar opens beside the story_map bar', async ({ page }) => {
      await expect(page.locator('[data-open-card="billing-report"] .expansion')).toHaveCount(2)
    })

    test.describe('the Person moves the pointer away from the ia tile', () => {
      test.beforeEach(async ({ page }) => {
        await expect(page.locator('[data-open-card="billing-report"] .expansion')).toHaveCount(2)
        await page.locator('.board-header').hover()
      })

      test('Then the ia bar closes and the story_map bar stays open', async ({ page }) => {
        await expect(page.locator('[data-open-card="billing-report"] .expansion')).toHaveCount(1)
        await expect(barOf(page.locator('[data-open-card="billing-report"]'), 'stories-story-map')).toBeVisible()
      })
    })
  })

  test.describe('Leave a tile in the details closed under a resting pointer', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await selectTicket(page, 'billing-report', 'Billing report')
      await tileIn(details(page), 'stories-story-map').hover()
      await page.waitForTimeout(STILL_CLOSED_MILLISECONDS)
    })

    test('Then the story_map action bar stays closed', async ({ page }) => {
      await expect(barOf(details(page), 'stories-story-map')).toHaveCount(0)
    })
  })
})

test.describe('Send Action To Stage Practices', () => {
  test.describe('Keep two stage heads open at once', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await selectTicket(page, 'billing-report', 'Billing report')
      await details(page).getByRole('button', { name: 'Actions for Discovery' }).click()
      await details(page).getByRole('button', { name: 'Actions for Specification' }).click()
    })

    test('Then both stage bars are open', async ({ page }) => {
      await expect(details(page).getByRole('button', { name: /^Actions for (Discovery|Specification)$/ }).and(page.locator('[aria-expanded="true"]'))).toHaveCount(2)
    })
  })

  test.describe('Sketch every fidelity of a stage in one command', () => {
    const chat = connectChat('guide-chat', 'Guide chat')

    test.beforeEach(async ({ page }) => {
      seedActive('billing-report')
      await openBoard(page)
      await waitForChat(page, chat)
      await details(page).getByRole('button', { name: 'Actions for Discovery' }).click()
      const bar = details(page).locator('.expansion').first()
      await bar.getByRole('combobox', { name: 'Action' }).selectOption('sketch')
      if ((await bar.getByRole('button', { name: /selected$/ }).count()) === 0) await bar.locator('.format-icon').first().click()
      await bar.getByRole('button', { name: 'Run', exact: true }).click()
    })

    // The command also names the ticket's session.json, because a command runs in whichever chat it is sent to.
    test('Then the chat receives the command /actions-sketch stories-story-map ddd-bounded-context ux-ia clean-engineering-modules bdd-behavior', async () => {
      await expect.poll(() => receivedBy(chat)).toContain('/actions-sketch stories-story-map ddd-bounded-context ux-ia clean-engineering-modules bdd-behavior session=.sessions/billing-report/session.json format=python')
    })
  })
})

test.describe('Choose Practices Within A Ticket', () => {
  test.describe('Turn a practice off for a ticket', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await pressTile(details(page), 'ddd-bounded-context')
      await expect(barOf(details(page), 'ddd-bounded-context')).toBeVisible()
      await page.getByRole('switch', { name: 'Disable DDD for Checkout flow' }).click()
    })

    test('Then a toast says DDD off for Checkout flow · saved to .sessions/checkout-flow/session.json', async ({ page }) => {
      await expect(toast(page, 'DDD off for Checkout flow · saved to .sessions/checkout-flow/session.json')).toBeVisible()
    })

    test('And the bounded_context tile closes and fades', async ({ page }) => {
      await expect(barOf(details(page), 'ddd-bounded-context')).toHaveCount(0)
      await expect(tileIn(details(page), 'ddd-bounded-context')).toHaveCSS('opacity', '0.12')
    })
  })

  test.describe('Keep practice switches off on a locked ticket', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await expect(page.getByRole('switch', { name: 'Active session only' })).toBeChecked()
      await selectTicket(page, 'billing-report', 'Billing report')
    })

    test('Then each practice switch is off until Active session only is turned off', async ({ page }) => {
      // The details name each practice the board sends, so every switch the details show is checked.
      const switches = details(page).getByRole('switch', { name: /^Disable .+ for Billing report$/ })
      await expect(switches.first()).toBeVisible()
      for (const practiceSwitch of await switches.all()) await expect(practiceSwitch).toBeDisabled()
    })
  })
})

test.describe('Mark Ticket Done In Stage', () => {
  test.describe('Mark a ticket done in its stage', () => {
    test.beforeEach(async ({ page }) => {
      writeSession(fixtureRoot, { name: 'pet-visits', title: 'Pet visits', log: [generatedLine('stories', 'story_map')] })
      await openBoard(page)
      await dragCard(page, card(page, 'pet-visits'), page.locator('.board-column[data-column="Discovery"] .card-list').nth(1))
    })

    test('Then a toast says Pet visits moved to Discovery · Done', async ({ page }) => {
      await expect(toast(page, 'Pet visits moved to Discovery · Done')).toBeVisible({ timeout: 8_000 })
    })
  })
})

test.describe('Send Next Fidelity Action', () => {
  test.describe('Keep Run next off where it cannot run', () => {
    test.beforeEach(async ({ page }) => {
      seedActive('billing-report')
      await openBoard(page)
      await waitForNoChat(page)
    })

    test('Then Run next is off', async ({ page }) => {
      await expect(card(page, 'billing-report').getByRole('button', { name: 'Run next: generate' }).first()).toBeDisabled()
    })
  })

  test.describe('Fill the prompt to validate', () => {
    const chat = connectChat('guide-chat', 'Guide chat')

    test.beforeEach(async ({ page }) => {
      seedActive('back-to-backlog')
      await openBoard(page)
      await waitForChat(page, chat)
      await card(page, 'back-to-backlog').getByRole('button', { name: 'Run next: validate' }).first().click()
    })

    // The command also names the ticket's session.json, because a command runs in whichever chat it is sent to.
    test("Then the chat's prompt holds /actions-validate stories-story-map", async () => {
      await expect.poll(() => chat.received.filter(command => command.kind === 'fill').map(command => command.text)).toContain('/actions-validate stories-story-map session=.sessions/back-to-backlog/session.json')
    })
  })
})

test.describe('Display Fidelity Progress', () => {
  test.describe('Announce a fidelity done', () => {
    test.beforeEach(async ({ page, request }) => {
      writeSession(fixtureRoot, { name: 'billing-report', title: 'Billing report', log: [generatedLine('stories', 'story_map')] })
      await openBoard(page)
      await expect(card(page, 'billing-report')).toBeVisible()
      // A clean validate written to the log, then a cdd tool call, which the board reads the board again after.
      writeSession(fixtureRoot, { name: 'billing-report', title: 'Billing report', log: [generatedLine('stories', 'story_map'), validatedLine('Stories', 'story_map')] })
      await request.post('/api/fidelity-progress/billing-report/stories-story-map/report', { headers: BOARD_POST_HEADERS, data: {} })
    })

    test('Then a toast says stories-story-map done on billing-report', async ({ page }) => {
      await expect(toast(page, 'stories-story-map done on billing-report')).toBeVisible({ timeout: 8_000 })
    })
  })
})
