import { spawn, type ChildProcess } from 'node:child_process'
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import { expect, test } from '@playwright/test'
import type { APIRequestContext, Locator, Page } from '@playwright/test'

import { fixtureRoot, openSession } from '../test-utils/fixture-repo'

export const BOARD_POST_HEADERS = { 'X-CDD-Board': '1' }
export const ACCENT = 'rgb(229, 83, 26)'
const CHAT_POLL_MILLISECONDS = 300
const APP_ROOT = join(dirname(fileURLToPath(import.meta.url)), '..')
const BOARD_STARTED_MILLISECONDS = 30_000
const BOARD_COLUMNS_MILLISECONDS = 40_000

// A board of a spec's own on the throwaway repository, started with the environment the spec gives it, so a spec can
// make cdd fail for real: a CDD_PYTHON that names no program leaves the board with a cdd that cannot start.
export async function startBoard(port: number, env: Record<string, string> = {}): Promise<{ url: string; stop: () => void }> {
  // A board started cold answers its page, then waits on its own cdd server for the columns: the spec's time is the
  // test's 30 seconds, hook included, so a first start alone used them all.
  test.setTimeout(test.info().timeout + BOARD_STARTED_MILLISECONDS + BOARD_COLUMNS_MILLISECONDS)
  const board: ChildProcess = spawn(process.execPath, [join(APP_ROOT, 'node_modules', 'tsx', 'dist', 'cli.mjs'), 'packages/session-board/serve.ts'], {
    cwd: APP_ROOT,
    env: { ...process.env, BOARD_PORT: String(port), BOARD_PROJECT: fixtureRoot, ...env },
    stdio: 'ignore',
  })
  const url = `http://127.0.0.1:${port}`
  await expect.poll(() => fetch(url).then(answer => answer.ok).catch(() => false), { timeout: BOARD_STARTED_MILLISECONDS }).toBe(true)
  return { url, stop: () => board.kill() }
}

// The checkout the board app belongs to, and the Python of its virtual environment, which runs the install's code.
const CHECKOUT = join(APP_ROOT, '..', '..', '..')
const VENV_PYTHON = [join(CHECKOUT, '.venv', 'Scripts', 'python.exe'), join(CHECKOUT, '.venv', 'bin', 'python')]
const RESTART_EVERYTHING = join(APP_ROOT, 'test-utils', 'restart_everything_board.py')

function runRestartEverything(port: number, ...words: string[]): Promise<string> {
  const python = VENV_PYTHON.find(path => existsSync(path)) ?? 'python'
  const running = spawn(python, [RESTART_EVERYTHING, ...words], {
    cwd: CHECKOUT,
    env: { ...process.env, PYTHONPATH: CHECKOUT, PYTHONUTF8: '1', BOARD_PORT: String(port), BOARD_PROJECT: fixtureRoot },
    stdio: ['ignore', 'pipe', 'pipe'],
  })
  let output = ''
  running.stdout!.on('data', chunk => (output += chunk))
  running.stderr!.on('data', chunk => (output += chunk))
  return new Promise((done, failed) => running.on('close', code => (code === 0 ? done(output) : failed(new Error(`restart_everything_board.py ${words.join(' ')} exited ${code}: ${output}`)))))
}

// What an install with --restart-everything does to the board of a spec's own on port: stops its server, waits while
// the install would run, then does what the install does with the servers it stopped. Answers what it printed.
export function restartEverythingOn(port: number, installSeconds: number): Promise<string> {
  return runRestartEverything(port, 'restart', String(port), String(installSeconds))
}

// Stops whatever board server answers on port, as the install would, so a spec leaves none behind.
export function stopBoardServerOn(port: number): Promise<string> {
  return runRestartEverything(port, 'stop', String(port))
}

// The board opens over the whole page; a spec that reads the details below it collapses the board first.
export async function openBoard(page: Page): Promise<void> {
  await openExpandedBoard(page)
  await page.getByRole('button', { name: 'Collapse board' }).click()
}

async function openExpandedBoard(page: Page): Promise<void> {
  await page.goto('/')
  await expect(page.locator('.board-column').first()).toBeVisible({ timeout: 20_000 })
}

// A board whose columns hold more cards than its region shows scrolls them under the details, where no drag can reach
// them, so a spec that drags between far cards opens the board over the whole of a tall page.
const TALL_PAGE = { width: 1600, height: 1600 }

export async function openWholeBoard(page: Page): Promise<void> {
  await page.setViewportSize(TALL_PAGE)
  await openExpandedBoard(page)
}

// A reload reads the board from its files again, and draws it as it opens, over the whole page, so the step's screen
// shows the cards it reads.
export async function readBoardAgain(page: Page): Promise<void> {
  await page.reload()
  await expect(page.locator('.board-column').first()).toBeVisible({ timeout: 20_000 })
}

export const card = (page: Page, ticket: string): Locator => page.locator(`.ticket-card[data-ticket="${ticket}"]`)

// A person grabs a card by its title; a drag cannot start on the buttons further down it.
const BY_ITS_TITLE = { x: 24, y: 14 }
const DRAG_STEPS = 10

// Where a drag grabs what it drags, and where on the target it lets go: by default a card by its title, onto the
// target's middle; a child's row is grabbed near its left end, a card dropped above another lets go on its top edge, and
// one dropped below a backlog item on its bottom edge.
export type DragPlaces = { grab?: { x: number; y: number }; onTop?: boolean; onBottom?: boolean }
const NEAR_THE_TOP_EDGE = 4
const BELOW_THE_LAST_CARD = 24
// How far inside the page's side edges a drag grabs and drops, so the mouse never rests on the edge itself.
const SIDEWAYS_MARGIN = 20

// The links of the new chats the cdd server opened since the spec started watching. The run's cdd server keeps each one
// in the file CDD_OPENED_CHATS names (see playwright.config.ts) instead of handing it to the system, which would open a
// real chat in the Claude app, and leave the chat's folder held open so the next spec cannot remove it.
// Playwright loads its specs with type stripping alone, which cannot read constructor parameter properties.
export class ClaudeLinks {
  private readonly file: string

  constructor(file: string) {
    this.file = file
    rmSync(file, { force: true })
  }

  get opened(): string[] {
    return existsSync(this.file) ? readFileSync(this.file, 'utf-8').split(/\r?\n/).filter(Boolean) : []
  }
}

// The Graph app as running, and every page the board opens in a window of its own kept on the page, so a spec reads the
// guidance page's link a press opens instead of opening it: the board shows no file itself.
const GRAPH_APP_RUNNING = { label: 'Graph', status: 'running', port: 6173, url: 'http://127.0.0.1:6173/', server: { folder: 'panel/apps/guidance_panel', command: ['node', 'start.ts'] } }

export async function catchFileLinks(page: Page): Promise<() => Promise<URL[]>> {
  await page.route('**/api/app/Graph/open', route => route.fulfill({ json: GRAPH_APP_RUNNING }))
  await page.addInitScript(() => {
    const opened: string[] = []
    Object.assign(window, { openedWindows: opened, open: (url: string) => void opened.push(String(url)) })
  })
  return async () => (await page.evaluate(() => (window as unknown as { openedWindows: string[] }).openedWindows)).map(url => new URL(url))
}

export function catchClaudeLinks(): ClaudeLinks {
  const file = process.env.CDD_OPENED_CHATS
  if (!file) throw new Error('CDD_OPENED_CHATS is not set: playwright.config.ts names the file the cdd server keeps new chat links in')
  return new ClaudeLinks(file)
}

// Drags a card by its title onto a list the way a person does, in small moves. Playwright's dragTo jumps to the target
// in one move, and a drag made that way was sometimes never dropped against the whole stack.
export async function dragCard(page: Page, dragged: Locator, target: Locator, places: DragPlaces = {}): Promise<void> {
  await holdOver(page, dragged, target, places)
  await page.mouse.up()
}

// Leaves the drag held over the target, before the drop, so a spec can see what the target shows while it is dragged over.
export async function holdOver(page: Page, dragged: Locator, target: Locator, { grab = BY_ITS_TITLE, onTop = false, onBottom = false }: DragPlaces = {}): Promise<void> {
  // The board region scrolls, and a card below its visible part cannot be grabbed where it is drawn; a list's label,
  // where a drop lands on no card, is brought into view first, then the card if that left it out of view.
  const labels = target.locator(':scope.card-list > .list-label')
  if (await labels.count()) await labels.first().scrollIntoViewIfNeeded()
  await dragged.scrollIntoViewIfNeeded()
  await showBothSideways(page, dragged, target, grab)
  const from = (await dragged.boundingBox())!
  await page.mouse.move(from.x + grab.x, from.y + grab.y)
  await page.mouse.down()
  await page.mouse.move(from.x + grab.x + 20, from.y + grab.y + 10, { steps: DRAG_STEPS })
  const to = (await target.boundingBox())!
  const [top, bottom] = await shownRange(page)
  // A drop on a card makes the dragged ticket its child, so a drag onto a list drops where no card is: on the list's
  // label while the board shows it, else below the list's cards. The label is used wherever it is inside the board
  // region: an opened card makes its list taller than the region, so below the cards would be clamped onto one.
  const isList = await target.evaluate(element => element.classList.contains('card-list'))
  const label = isList && (await labels.count()) ? await labels.first().boundingBox() : null
  const region = await page.locator('.board-region').boundingBox()
  const isLabelShown = !!label && (!region || (label.y >= region.y && label.y + label.height <= region.y + region.height))
  const down = onTop ? NEAR_THE_TOP_EDGE : onBottom ? to.height - NEAR_THE_TOP_EDGE : isList ? await belowTheLastCard(target, to) : Math.min(to.height / 2, 60)
  const y = isLabelShown ? label!.y + label!.height / 2 : Math.max(top, Math.min(to.y + down, bottom))
  await page.mouse.move(to.x + to.width / 2, y, { steps: DRAG_STEPS })
}

// The board is wider than the page and scrolls sideways, so a person dragging to a column off the page's edge scrolls
// first: the board region is scrolled until the point the card is grabbed at and the middle of the target, where it is
// dropped, are both on the page. A drop past the page's edge is never dropped at all.
async function showBothSideways(page: Page, dragged: Locator, target: Locator, grab: { x: number }): Promise<void> {
  const region = page.locator('.board-region')
  const shown = await region.boundingBox()
  const from = await dragged.boundingBox()
  const to = await target.boundingBox()
  if (!shown || !from || !to) return
  const grabbed = from.x + grab.x
  const dropped = to.x + to.width / 2
  const left = Math.max(shown.x, 0) + SIDEWAYS_MARGIN
  const right = Math.min(shown.x + shown.width, page.viewportSize()?.width ?? Number.POSITIVE_INFINITY) - SIDEWAYS_MARGIN
  const lowest = Math.min(grabbed, dropped)
  const highest = Math.max(grabbed, dropped)
  const scroll = highest > right ? Math.min(highest - right, lowest - left) : lowest < left ? -Math.min(left - lowest, right - highest) : 0
  if (scroll !== 0) await region.evaluate((element, by) => element.scrollBy({ left: by }), scroll)
}

// The part of the board region on screen, so a drop never lands above the board or on the details below it.
async function shownRange(page: Page): Promise<[number, number]> {
  const region = await page.locator('.board-region').boundingBox()
  return region ? [region.y + BELOW_THE_LAST_CARD, region.y + region.height - BELOW_THE_LAST_CARD] : [0, Number.POSITIVE_INFINITY]
}

// Just under the list's last card, where the list itself takes the drop.
async function belowTheLastCard(target: Locator, to: { y: number; height: number }): Promise<number> {
  const cards = target.locator(':scope > .ticket-card')
  const last = (await cards.count()) ? await cards.last().boundingBox() : null
  return Math.min(last ? last.y + last.height - to.y + BELOW_THE_LAST_CARD : to.height / 2, to.height - 2 * BELOW_THE_LAST_CARD)
}

export const openCard = (page: Page, ticket: string): Locator => page.locator(`[data-open-card="${ticket}"]`)

export const toast = (page: Page, text: string | RegExp): Locator => page.locator('.toast').filter({ hasText: text })

// A press on a card's empty area opens it as well, so a card already open is left open.
export async function openCardOf(page: Page, ticket: string): Promise<Locator> {
  if (!(await openCard(page, ticket).isVisible())) await card(page, ticket).locator('.card-mark').first().click()
  const opened = openCard(page, ticket)
  await expect(opened).toBeVisible()
  return opened
}

// An opened card shows its tiles only; pressing a tile's name opens that tile's action bar.
export async function openTileBarOf(opened: Locator): Promise<Locator> {
  await opened.locator('.tile-name').first().click()
  const bar = opened.locator('.expansion').first()
  await expect(bar).toBeVisible()
  return bar
}

export async function turnOffActiveSessionOnly(page: Page): Promise<void> {
  await page.getByRole('switch', { name: 'Active session only' }).uncheck()
}

// A chat with the cdd-board mod loaded, as cdd sees one: it checks in, says whether a turn is running, and takes its commands.
export class FakeChat {
  readonly received: { kind: string; text: string }[] = []
  isBusy = false
  readonly id: string
  readonly name: string
  private readonly folder: string
  private request: APIRequestContext | undefined
  private timer: ReturnType<typeof setInterval> | undefined

  // folder is where the chat works, as its mod reports it; none for a chat that names none.
  constructor(chat: string, name: string, folder = '') {
    this.id = chat
    this.name = name
    this.folder = folder
  }

  // Opens ticket's session in this chat, as its sessions.switch does: the cdd server keeps it by the chat's id.
  openSession(ticket: string): void {
    openSession(this.folder, ticket, this.id)
  }

  private async poll(): Promise<void> {
    const answer = await this.request!.post(`/api/chat/${this.id}/check-in`, { headers: BOARD_POST_HEADERS, data: { is_busy: this.isBusy, name: this.name, folder: this.folder } })
    const commands = (await answer.json()) as { kind: string; text: string }[]
    this.received.push(...commands)
  }

  // Where Claude Code records this chat as open while its process runs: the cdd server lists only the chats recorded
  // there whose process still runs, so the fake chat names the test's own process. A chat that stops checking in, as
  // while the cdd server restarts, is still open, so only close takes the record away.
  private get openRecord(): string {
    return join(process.env.CLAUDE_CONFIG_DIR ?? '', 'sessions', `fake-chat-${this.id}.json`)
  }

  // Checks in through request, the board's server, from now until it stops.
  async start(request: APIRequestContext): Promise<void> {
    this.request = request
    mkdirSync(dirname(this.openRecord), { recursive: true })
    writeFileSync(this.openRecord, JSON.stringify({ pid: process.pid, sessionId: this.id }))
    await this.resume()
  }

  // Checks in again after a stop, as a chat does once the cdd server is back.
  async resume(): Promise<void> {
    await this.poll()
    this.timer = setInterval(() => void this.poll().catch(() => undefined), CHAT_POLL_MILLISECONDS)
  }

  // Stops checking in, as a chat does while the cdd server restarts; the chat is still open.
  stop(): void {
    clearInterval(this.timer)
  }

  // Closes the chat, as the person closes it in Claude Code: it stops checking in and is no longer open.
  close(): void {
    this.stop()
    rmSync(this.openRecord, { force: true })
  }
}
