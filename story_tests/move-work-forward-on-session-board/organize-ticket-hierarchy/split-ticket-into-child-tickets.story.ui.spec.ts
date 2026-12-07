/**
 * Split Ticket Into Child Tickets at the browser tier: the scenarios, and the Thens of the Python tiers' scenarios, that only the
 * board app's page shows.
 *
 * Scenarios: story_tests/move-work-forward-on-session-board/organize-ticket-hierarchy/organize_ticket_hierarchy_story.test.md. The Python tiers replay the rest from organize-ticket-hierarchy.story.shared.py.
 *
 * Each scenario runs against the board app built and served on the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts) with its real cdd server. A Given seeds the fixture project's
 * `.sessions/` or its git checkout; a chat is `FakeChat`, which checks in through the board's server as the cdd-board
 * mod does. A dialog that would commit, push, or merge is read and then cancelled, because the fixture's checkout is
 * shared by every later spec.
 */

import { card, connectChat, expect, fixtureRoot, openBoard, openBoardWithChat, receivedBy, resetSessions, test, waitForNoChat } from '../../../space/kanban/app/tests/story-ui'

test.beforeEach(() => resetSessions(fixtureRoot))
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Split Ticket Into Child Tickets', () => {
  test.describe('Keep Split off where nothing can take the prompt', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await waitForNoChat(page)
    })

    test('Then Split is off', async ({ page }) => {
      await expect(card(page, 'checkout-flow').getByRole('button', { name: 'Split' }).first()).toBeDisabled()
    })
  })

  test.describe('Ask the chat to split a ticket into child tickets', () => {
    const chat = connectChat('steer-chat', 'Steer chat')
    test.beforeEach(async ({ page }) => {
      chat.isBusy = false
      await openBoardWithChat(page, chat)
    })

    test.beforeEach(async ({ page }) => {
      await card(page, 'checkout-flow').getByRole('button', { name: 'Split' }).first().click()
    })

    test("Then the chat's prompt holds Split ticket checkout-flow into child tickets, one per story on its story map: call ticket.create with parent checkout-flow for each story.", async () => {
      await expect.poll(() => receivedBy(chat)).toContain('Split ticket checkout-flow into child tickets, one per story on its story map: call ticket.create with parent checkout-flow for each story. session=.sessions/checkout-flow/session.json')
    })
  })

  test.describe('Keep Split off on a closed ticket', () => {
    const chat = connectChat('steer-chat', 'Steer chat')
    test.beforeEach(async ({ page }) => {
      chat.isBusy = false
      await openBoardWithChat(page, chat)
    })

    test('Then Split is off', async ({ page }) => {
      await expect(card(page, 'shipped-work').getByRole('button', { name: 'Split' }).first()).toBeDisabled()
    })
  })

  test.describe('Keep Split off on a locked ticket', () => {
    const chat = connectChat('steer-chat', 'Steer chat')
    test.beforeEach(async ({ page }) => {
      chat.isBusy = false
      await openBoardWithChat(page, chat)
    })

    test.beforeEach(async ({ page }) => {
      await expect(page.getByRole('switch', { name: 'Active session only' })).toBeChecked()
    })

    test('Then Split is off', async ({ page }) => {
      await expect(card(page, 'billing-report').getByRole('button', { name: 'Split' }).first()).toBeDisabled()
    })
  })
})
