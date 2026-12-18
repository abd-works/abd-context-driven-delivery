/**
 * Maintain Tickets at the browser tier: what a person does on the board page to keep a ticket up to date.
 *
 * Scenarios: story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md,
 * the stories Edit Ticket Text, Reorder Tickets In Column, Delete Ticket, Comment On Ticket, and Tag Ticket Session. The Python tiers
 * replay them from maintain-tickets.story.shared.py; here each scenario is one test, done on the page.
 *
 * Each scenario runs against the board app built and served on the throwaway fixture project
 * (space/kanban/app/test-utils/fixture-repo.ts) with its real cdd server. A Given seeds the fixture project's
 * `.sessions/`, where the board reads it, and opens the board; a When does what the person does on the page; a Then
 * reads what the person sees, and the file the board keeps it in. Each step runs through `step`, which screenshots the
 * settled page and writes the step's row to the run's results.json (space/kanban/app/tests/step-capture.ts).
 */
import { existsSync, readFileSync, rmSync } from 'node:fs'
import { join } from 'node:path'

import { catchFileLinks, card, connectChat, dragCard, expect, FakeChat, fixtureRoot, openBoard, openWholeBoard, openCardOf, readBoardAgain, receivedBy, resetSessions, step, test, toast, waitForChat, writeInto, writeSession } from '../../../../../../space/kanban/app/tests/story-ui'
import type { Locator, Page } from '../../../../../../space/kanban/app/tests/story-ui'

const sessions = join(fixtureRoot, '.sessions')
const sessionFile = (ticket: string, file: string) => join(sessions, ticket, file)
const sessionJson = (ticket: string): { tags?: string[] } => JSON.parse(readFileSync(sessionFile(ticket, 'session.json'), 'utf-8'))
const textOf = (path: string) => (existsSync(path) ? readFileSync(path, 'utf-8') : '')
const backlogCard = (page: Page, title: string) => page.locator(`.ticket-card[data-item="${title}"]`)
const backlogFile = (slug: string) => join(sessions, '_backlog', `${slug}.md`)
const inProgressOf = (page: Page, column: string) => page.locator(`.board-column[data-column="${column}"] .card-list`).first()

// The text shown under a ticket's title: only its open card shows it, cut to its opening paragraphs.
const shownText = (page: Page, ticket: string) => page.locator(`[data-open-card="${ticket}"] > .ticket-text`)
const closedText = (page: Page, ticket: string) => card(page, ticket).locator(':scope > .ticket-text')

async function writeInField(page: Page, opened: Locator, control: string, field: string, typed: string): Promise<void> {
  await opened.getByRole('button', { name: control }).first().click()
  const input = page.getByRole('textbox', { name: field })
  await input.fill(typed)
  await input.press('Enter')
}

// The order a list shows these tickets in, top to bottom.
const orderOf = (list: Locator, names: string[]) => list.locator('[data-ticket]').evaluateAll((cards, wanted) => cards.map(shown => shown.getAttribute('data-ticket')).filter(name => wanted.includes(name ?? '')), names)
const itemOrderOf = (page: Page, titles: string[]) => page.locator('.board-column[data-column="Backlog"] [data-item]').evaluateAll((cards, wanted) => cards.map(shown => shown.getAttribute('data-item')).filter(title => wanted.includes(title ?? '')), titles)

test.beforeEach(() => resetSessions(fixtureRoot))
test.afterAll(() => resetSessions(fixtureRoot))

test.describe('Reorder Tickets In Column', () => {
  test('Keep a ticket where it was moved in its column', async ({ page }) => {
    const names = ['pet-visits', 'sign-up']
    await step(page, 'Given the Discovery column shows the ticket pet-visits above sign-up', async () => {
      writeSession(fixtureRoot, { name: 'pet-visits', title: 'Pet visits' })
      writeSession(fixtureRoot, { name: 'sign-up', title: 'Sign up' })
      await openWholeBoard(page)
      await expect.poll(() => orderOf(inProgressOf(page, 'Discovery'), names)).toEqual(names)
    })
    await step(page, 'When the Person moves sign-up above pet-visits in Discovery', async () => {
      await dragCard(page, card(page, 'sign-up'), card(page, 'pet-visits'), { onTop: true })
    })
    await step(page, 'Then Discovery shows sign-up above pet-visits', async () => {
      await expect.poll(() => orderOf(inProgressOf(page, 'Discovery'), names)).toEqual(['sign-up', 'pet-visits'])
    })
    await step(page, 'And Discovery still shows sign-up above pet-visits when the board is read again', async () => {
      await readBoardAgain(page)
      await expect.poll(() => orderOf(inProgressOf(page, 'Discovery'), names)).toEqual(['sign-up', 'pet-visits'])
    })
  })

  test('Keep a backlog item where it was moved', async ({ page }) => {
    const titles = ['Gift cards', 'Returns and refunds']
    await step(page, 'Given the Backlog shows the backlog item Gift cards above Returns and refunds', async () => {
      writeInto(backlogFile('gift-cards'), '# Gift cards\n\nSell gift cards.\n')
      writeInto(backlogFile('returns-and-refunds'), '# Returns and refunds\n\nTake goods back.\n')
      await openWholeBoard(page)
      await expect.poll(() => itemOrderOf(page, titles)).toEqual(titles)
    })
    await step(page, 'When the Person moves Returns and refunds above Gift cards', async () => {
      await dragCard(page, backlogCard(page, 'Returns and refunds'), backlogCard(page, 'Gift cards'), { onTop: true })
    })
    await step(page, 'Then the Backlog shows Returns and refunds above Gift cards', async () => {
      await expect.poll(() => itemOrderOf(page, titles)).toEqual(['Returns and refunds', 'Gift cards'])
    })
    await step(page, 'And the Backlog still shows Returns and refunds above Gift cards when the board is read again', async () => {
      await readBoardAgain(page)
      await expect.poll(() => itemOrderOf(page, titles)).toEqual(['Returns and refunds', 'Gift cards'])
    })
  })

  test('Keep a backlog item below the one it was dropped on', async ({ page }) => {
    const titles = ['Gift cards', 'Returns and refunds']
    await step(page, 'Given the Backlog shows the backlog item Gift cards above Returns and refunds', async () => {
      writeInto(backlogFile('gift-cards'), '# Gift cards\n\nSell gift cards.\n')
      writeInto(backlogFile('returns-and-refunds'), '# Returns and refunds\n\nTake goods back.\n')
      await openWholeBoard(page)
      await expect.poll(() => itemOrderOf(page, titles)).toEqual(titles)
    })
    await step(page, 'When the Person drops Gift cards on the bottom of Returns and refunds', async () => {
      await dragCard(page, backlogCard(page, 'Gift cards'), backlogCard(page, 'Returns and refunds'), { onBottom: true })
    })
    await step(page, 'Then the Backlog shows Gift cards below Returns and refunds', async () => {
      await expect.poll(() => itemOrderOf(page, titles)).toEqual(['Returns and refunds', 'Gift cards'])
    })
  })
})
