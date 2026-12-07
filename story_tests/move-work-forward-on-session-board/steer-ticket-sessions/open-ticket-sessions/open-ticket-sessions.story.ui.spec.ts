/**
 * Open Ticket Sessions at the browser tier: the scenarios, and the Thens of the Python tiers' scenarios, that only the
 * board app's page shows.
 *
 * Scenarios: story_tests/move-work-forward-on-session-board/steer-ticket-sessions/open-ticket-sessions/open_ticket_sessions_story.test.md. The Python tiers replay the rest from open-ticket-sessions.story.shared.py.
 *
 * Each scenario runs against the board app built and served on the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts) with its real cdd server. A Given seeds the fixture project's
 * `.sessions/` or its git checkout; a chat is `FakeChat`, which checks in through the board's server as the cdd-board
 * mod does. A dialog that would commit, push, or merge is read and then cancelled, because the fixture's checkout is
 * shared by every later spec.
 */

import { connectChat, expect, fixtureRoot, openBoard, openBoardWithChat, receivedBy, resetSessions, test, waitForNoChat } from '../../../../space/kanban/app/tests/story-ui'

test.beforeEach(() => resetSessions(fixtureRoot))
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Open Ticket Session', () => {
  test.describe('Keep + Ticket off with no chat', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await waitForNoChat(page)
    })

    test('Then + Ticket is off', async ({ page }) => {
      await expect(page.getByRole('button', { name: '+ Ticket' })).toBeDisabled()
    })
  })

  test.describe('Ask a chat to open a ticket', () => {
    const chat = connectChat('steer-chat', 'Steer chat')
    test.beforeEach(async ({ page }) => {
      chat.isBusy = false
      await openBoardWithChat(page, chat)
    })

    test.beforeEach(async ({ page }) => {
      await page.getByRole('button', { name: '+ Ticket' }).click()
    })

    test("Then the chat's prompt holds Open a new ticket with ticket.create, titled: for the Person to finish", async () => {
      await expect.poll(() => receivedBy(chat)).toContain('Open a new ticket with ticket.create session=.sessions/checkout-flow/session.json, titled: ')
    })
  })
})
