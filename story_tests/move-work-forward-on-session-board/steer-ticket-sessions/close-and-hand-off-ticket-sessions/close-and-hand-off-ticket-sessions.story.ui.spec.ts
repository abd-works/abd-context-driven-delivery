/**
 * Close And Hand Off Ticket Sessions at the browser tier: the scenarios, and the Thens of the Python tiers' scenarios, that only the
 * board app's page shows.
 *
 * Scenarios: story_tests/move-work-forward-on-session-board/steer-ticket-sessions/close-and-hand-off-ticket-sessions/close_and_hand_off_ticket_sessions_story.test.md. The Python tiers replay the rest from close-and-hand-off-ticket-sessions.story.shared.py.
 *
 * Each scenario runs against the board app built and served on the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts) with its real cdd server. A Given seeds the fixture project's
 * `.sessions/` or its git checkout; a chat is `FakeChat`, which checks in through the board's server as the cdd-board
 * mod does. A dialog that would commit, push, or merge is read and then cancelled, because the fixture's checkout is
 * shared by every later spec.
 */

import { execFileSync } from 'node:child_process'
import { join } from 'node:path'

import { boardColumn, card, connectChat, dragCard, expect, fixtureRoot, openBoard, openBoardWithChat, receivedBy, resetSessions, step, test, toast, waitForNoChat, writeInto } from '../../../../space/kanban/app/tests/story-ui'

const CHAT_CHECKED_IN_MILLISECONDS = 10_000

const git = (...args: string[]): string => execFileSync('git', args, { cwd: fixtureRoot, encoding: 'utf-8', stdio: ['ignore', 'pipe', 'ignore'] })

// The fixture's checkout on main with no branch of a ticket, as fixture-repo.ts commits it.
function checkOutMainAlone(): void {
  git('checkout', '-f', 'main')
  for (const branch of git('branch', '--format=%(refname:short)').split('\n').filter(name => name && name !== 'main')) git('branch', '-D', branch)
}

test.beforeEach(() => resetSessions(fixtureRoot))
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Write Ticket Handoff', () => {
  test.describe('Keep Handoff off with no chat', () => {
    test.beforeEach(async ({ page }) => {
      await openBoard(page)
      await waitForNoChat(page)
    })

    test('Then Handoff is off', async ({ page }) => {
      await expect(card(page, 'checkout-flow').getByRole('button', { name: 'Handoff' }).first()).toBeDisabled()
    })

    test('And the header says No chat connected: load the cdd-board mod in a chat to send commands', async ({ page }) => {
      await expect(page.locator('.chat-missing')).toHaveText('No chat connected: load the cdd-board mod in a chat to send commands')
    })
  })

  test.describe('Ask the chat to write a handoff', () => {
    const chat = connectChat('steer-chat', 'Steer chat')
    test.beforeEach(async ({ page }) => {
      chat.isBusy = false
      await openBoardWithChat(page, chat)
    })

    test.beforeEach(async ({ page }) => {
      await card(page, 'checkout-flow').getByRole('button', { name: 'Handoff' }).first().click()
    })

    test("Then the chat's prompt holds Write a handoff for ticket checkout-flow with /space-session-handoff-session.", async () => {
      await expect.poll(() => receivedBy(chat)).toContain('Write a handoff for ticket checkout-flow with /space-session-handoff-session session=.sessions/checkout-flow/session.json')
    })

    // The toast also names the chat: "Queued for the prompt of Steer chat, for you to review: …".
    test('And a toast says Queued for the prompt, for you to review', async ({ page }) => {
      await expect(toast(page, /^Queued for the prompt of Steer chat, for you to review/)).toBeVisible()
    })
  })

  test.describe("Hold the handoff until the chat's turn ends", () => {
    const chat = connectChat('steer-chat', 'Steer chat')
    test.beforeEach(async ({ page }) => {
      chat.isBusy = false
      await openBoardWithChat(page, chat)
    })

    test.beforeEach(async ({ page }) => {
      chat.isBusy = true
      await expect(page.getByRole('option', { name: 'Steer chat (busy)' })).toBeAttached({ timeout: CHAT_CHECKED_IN_MILLISECONDS })
      await card(page, 'checkout-flow').getByRole('button', { name: 'Handoff' }).first().click()
    })

    test('Then a toast says the fill goes in when this turn ends', async ({ page }) => {
      await expect(toast(page, 'It goes in when this turn ends.')).toBeVisible()
    })

    test('And the prompt receives the text once the turn has ended', async ({ page }) => {
      await expect(toast(page, 'It goes in when this turn ends.')).toBeVisible()
      const before = chat.received.length
      chat.isBusy = false
      await expect.poll(() => receivedBy(chat).slice(before)).toContain('Write a handoff for ticket checkout-flow with /space-session-handoff-session session=.sessions/checkout-flow/session.json')
    })
  })
})

test.describe('Close Active Session', () => {
  test.describe('Complete the active ticket with its work committed', () => {
    test.beforeEach(async ({ page }) => {
      checkOutMainAlone()
      git('checkout', '-b', 'checkout-flow')
      await openBoard(page)
      await dragCard(page, card(page, 'checkout-flow'), boardColumn(page, 'Complete').locator('.card-list').first())
    })

    test.afterEach(async ({ page }) => {
      await page.getByRole('dialog').getByRole('button', { name: 'Cancel' }).click()
      checkOutMainAlone()
    })

    test('Then a dialog headed Close session Checkout flow offers commit and push, none chosen', async ({ page }) => {
      const dialog = page.getByRole('dialog')
      await expect(dialog.getByRole('heading', { name: 'Close session Checkout flow' })).toBeVisible({ timeout: 8_000 })
      await expect(dialog.getByRole('checkbox', { name: 'Commit changes on checkout-flow' })).not.toBeChecked()
      await expect(dialog.getByRole('checkbox', { name: 'Push checkout-flow to origin' })).not.toBeChecked()
    })
  })

  test.describe('Close the active session from its card', () => {
    const chat = connectChat('steer-chat', 'Steer chat')
    test.beforeEach(async ({ page }) => {
      chat.isBusy = false
      await openBoardWithChat(page, chat)
    })

    test.beforeEach(async ({ page }) => {
      await card(page, 'checkout-flow').getByRole('button', { name: 'Close' }).first().click()
    })

    test('Then the chat is sent /space:session:close-session', async () => {
      await expect.poll(() => receivedBy(chat)).toContain('/space:session:close-session session=.sessions/checkout-flow/session.json')
    })

    test('And checkout-flow stays In progress in Discovery', async ({ page }) => {
      await expect.poll(() => receivedBy(chat)).toContain('/space:session:close-session session=.sessions/checkout-flow/session.json')
      await expect(boardColumn(page, 'Discovery').locator('.card-list').first().locator('[data-ticket="checkout-flow"]')).toBeVisible()
    })
  })
})

test.describe('Protect Work When Closing Session', () => {
  // The reset before the next scenario removes the worktree and its branch.
  test.afterEach(async ({ page }) => {
    await page.getByRole('dialog').getByRole('button', { name: 'Cancel' }).click()
  })

  // Deleting a worktree or a branch without a commit takes the work nobody committed with it, so the Close dialog
  // shows Python's warning and the files it means while those are the choices made.
  test('Warn on the board before a close deletes work nobody committed', async ({ page }) => {
    const dialog = page.getByRole('dialog')
    await step(page, 'Given checkout-flow is open in its own worktree, which holds a change to app/checkout/order.py and a new file notes.txt that nobody committed', async () => {
      checkOutMainAlone()
      const worktree = `${fixtureRoot}-checkout-flow`
      git('worktree', 'add', '-b', 'checkout-flow', worktree)
      writeInto(join(worktree, 'app', 'checkout', 'order.py'), 'def order():\n    return "changed in the worktree"\n')
      writeInto(join(worktree, 'notes.txt'), 'A note nobody committed.\n')
      await openBoard(page)
      // The chat of the scenario before is still counted for three idle check-ins; while it is, Close goes to it and opens no dialog.
      await waitForNoChat(page)
    })
    await step(page, 'When the Person closes checkout-flow, choosing to delete its worktree', async () => {
      await card(page, 'checkout-flow').getByRole('button', { name: 'Close' }).first().click()
      await dialog.getByRole('checkbox', { name: 'Delete the worktree of checkout-flow' }).check()
    })
    await step(page, 'Then the close dialog warns that deleting the worktree without a commit loses the work in app/checkout/order.py and notes.txt', async () => {
      await expect(dialog.getByRole('alert')).toContainText("Deleting checkout-flow's worktree or branch without a commit loses the work nobody committed")
      await expect(dialog.getByRole('alert').getByRole('listitem')).toHaveText(['app/checkout/order.py', 'notes.txt'])
    })
    await step(page, 'When the Person also chooses to commit checkout-flow', async () => {
      await dialog.getByRole('checkbox', { name: 'Commit changes on checkout-flow' }).check()
    })
    await step(page, 'Then the close dialog no longer warns of lost work', async () => {
      await expect(dialog.getByRole('alert')).toHaveCount(0)
    })
  })
})
