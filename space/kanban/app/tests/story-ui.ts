/**
 * What a `story_tests/{epic}/{sub_epic}/{sub_epic}.story.ui.spec.ts` file reaches the board app's Playwright setup through. Those files
 * sit beside the sub-epic's shared Python scenarios, outside this package, where `@playwright/test` cannot be resolved,
 * so the browser tier, its fixture project, and the Seed fixtures and page readings the sub-epics share come from here.
 */


import { join } from 'node:path'

import { expect, test, type Locator, type Page } from '@playwright/test'

import { fixtureRoot, openSession, STAMP } from '../test-utils/fixture-repo'
import { card, FakeChat, openBoard } from './support'

export { expect, test } from '@playwright/test'
export type { Locator, Page } from '@playwright/test'

export * from './support'
export { step } from './step-capture'
export { STAMP, fixtureRoot, resetSessions, writeInto, writeSession } from '../test-utils/fixture-repo'

const CHAT_GONE_MILLISECONDS = 22_000
const CHAT_CHECKED_IN_MILLISECONDS = 10_000

// Seed: the lines Generate and Validate write to a session log on a fidelity, as fixture-repo.ts writes them.
export const generatedLine = (practice: string, fidelity: string, stamp = STAMP): string => `${stamp} generate /work ${practice} ${fidelity} markdown ${practice} no-chat`
export const validatedLine = (practiceClass: string, fidelity: string, stamp = STAMP): string => `${stamp} validate ${practiceClass} ${fidelity} no-chat`

// Seed: the session open in the fixture project, kept by the cdd server as Session.switch keeps it.
export function seedActive(ticket: string): void {
  openSession(fixtureRoot, ticket)
}

// A chat connected for the scenarios of the describe this is called in: it checks in before the first and closes after
// the last, so a scenario of the same story that wants no chat finds none.
export function connectChat(id: string, name: string, folder = ''): FakeChat {
  const chat = new FakeChat(id, name, folder)
  test.beforeAll(async ({ playwright, baseURL }) => chat.start(await playwright.request.newContext({ baseURL })))
  test.afterAll(() => chat.close())
  return chat
}

// What the chat was given, as the cdd-board mod took it at its check-ins.
export const receivedBy = (chat: FakeChat): string[] => chat.received.map(command => command.text)

// A chat that stopped checking in counts as gone only after three idle check-ins (harness/chat CHAT_GONE_SECONDS, 15 s),
// so a page waits for the header to say so.
export async function waitForNoChat(page: Page): Promise<void> {
  await expect(page.getByText('No chat connected: load the cdd-board mod in a chat to send commands')).toBeVisible({ timeout: CHAT_GONE_MILLISECONDS })
}

// The board picks no chat on its own, since its list reorders as chats work, so the Person picks the one that checked in.
export async function waitForChat(page: Page, chat: FakeChat): Promise<void> {
  const picker = page.getByRole('combobox', { name: 'Chat to send commands to' })
  await expect(picker.locator(`option[value="${chat.id}"]`)).toBeAttached({ timeout: CHAT_CHECKED_IN_MILLISECONDS })
  await picker.selectOption(chat.id)
  await expect(picker).toHaveValue(chat.id)
}

// The board opened with chat picked to send commands to.
export async function openBoardWithChat(page: Page, chat: FakeChat): Promise<void> {
  await openBoard(page)
  await waitForChat(page, chat)
}

// Where Validate saves checkout-flow's reports in the fixture project.
export const CHECKOUT_FLOW_REPORTS = join(fixtureRoot, '.sessions', 'checkout-flow', 'validation-reports')

// The panel a fidelity's report opens in.
export const reportPanel = (page: Page): Locator => page.locator('[data-panel="report"]')

// checkout-flow's story_map report, opened from its tile in the details, where it lists verb-noun-format.
export async function openStoryMapReport(page: Page): Promise<Locator> {
  await page.locator('.details-body [data-tile="stories-story-map"]').getByRole('button', { name: 'violations' }).click()
  await expect(reportPanel(page).getByRole('button', { name: /verb-noun-format/ })).toBeVisible()
  return reportPanel(page)
}

// The board's column named name, such as Backlog or Complete.
export const boardColumn = (page: Page, name: string): Locator => page.locator(`.board-column[data-column="${name}"]`)

// The backlog items the Backlog column shows.
export const backlogCards = (page: Page): Locator => boardColumn(page, 'Backlog').locator('[data-item]')

// The Discovery fidelities of every practice, in the order a ticket's card draws them.
export const DISCOVERY_FIDELITIES = ['stories-story-map', 'ddd-bounded-context', 'ux-ia', 'clean-engineering-modules', 'bdd-behavior']

// A ticket's files, opened from its card.
export const openFilesOf = (page: Page, ticket: string) => card(page, ticket).getByRole('button', { name: 'files', exact: true }).first().click()

// A ticket's violations report, opened from its card.
export const openReportOf = (page: Page, ticket: string) => card(page, ticket).locator('.card-violations').click()
