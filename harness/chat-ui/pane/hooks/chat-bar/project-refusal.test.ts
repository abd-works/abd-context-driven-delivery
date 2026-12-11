// (S) Claude Code --> Check In With CDD
// Card 894aaa51aa95: a desktop chat waiting in one of the app's spare folders, before the person opens it in a project,
// checked in, read the board and checked the CDD version every second, and the cdd server refused each call as naming
// no project: 488 refused calls in under an hour. The bar asks cdd from that folder until the first refusal, then shows
// the server's words for it, and asks again only once the chat works in another folder or the person sends a prompt.
import { expect, test } from 'claude-code/testing'

// Seed: a desktop spare folder, where the app keeps a chat before it opens in a project.
const SPARE = 'C:/Users/person/.claude/spares/spare-DjZ0J7'
// Seed: the project the chat opens in.
const FOLDER = 'C:/work/shop'
// Seed: what the cdd server answered chat.check_in from the spare folder (server log 2026-12-10).
const REFUSAL = `ProjectNotNamed: chat.check_in was called from the chat chat-1, which sent ${SPARE}, a spare folder the desktop app keeps a chat in before it opens in a project, whose folder the server cannot find`
// The check-in's period, in milliseconds, and how many periods the test lets pass: more than the ten failed check-ins
// the bar waits for before it shows one.
const CHECK_IN_MS = 1000
const PERIODS = 12

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]

/** A chat in SPARE whose cdd server refuses every call made from SPARE as naming no project, and answers check-ins made
 * from any other folder. The folder moves to FOLDER after movesAfter periods. Answers the calls each tool reached cdd
 * with, each failure the bar showed, and how many periods have passed. */
function chatInSpareFolder(on: TestOn, movesAfter = PERIODS) {
  const reached: Record<string, number> = {}
  const shown: string[] = []
  const stored: Record<string, { value: unknown; version: number }> = {}
  let periods = 0
  const keyOf = (e: unknown) => {
    const { plugin, key } = e as { plugin: string; key: string }
    return `${plugin}:${key}`
  }
  on('session.root', () => ({ value: periods < movesAfter ? SPARE : FOLDER }))
  on('session.id', () => ({ value: 'chat-1' }))
  on('session.messages', () => ({ value: [] }))
  on('session.start', (_, e) => ({ cwd: (e as { cwd: string }).cwd }))
  on('command.register', () => ({ value: undefined }))
  on('mcp.call', (_, e) => {
    const { tool, args } = e as { tool: string; args: { chat_folder: string } }
    reached[tool] = (reached[tool] ?? 0) + 1
    if (args.chat_folder === SPARE) return { value: { content: [{ type: 'text', text: REFUSAL.replace('chat.check_in', tool) }], isError: true } }
    if (tool === 'chat.check_in') return { value: { content: [{ type: 'text', text: '[]' }], isError: false } }
    return { value: { content: [{ type: 'text', text: 'not stubbed' }], isError: true } }
  })
  on('tool.list', () => ({ value: [] }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.invalidate', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('clock.after', () => new Promise(() => undefined))
  on('clock.sleep', () => ({ value: undefined }))
  on('clock.every', (_, e) => {
    if ((e as { ms: number }).ms !== CHECK_IN_MS || periods >= PERIODS) return new Promise(() => undefined)
    periods += 1
    return new Promise(resolve => setTimeout(() => resolve({ value: undefined }), 1))
  })
  on('state.get', (_, e) => ({ value: stored[keyOf(e)] ?? { value: undefined, version: 0 } }))
  on('state.set', (_, e) => {
    const key = keyOf(e)
    const value = (e as { value: unknown }).value
    if (key === 'cdd-board:failure' && value) shown.push((value as { failure: string }).failure)
    const version = (stored[key]?.version ?? 0) + 1
    stored[key] = { value, version }
    return { value: { isSet: true, version } }
  })
  on('fs.exists', () => ({ value: true }))
  on('fs.read', () => ({ value: '{}' }))
  on('process.run', () => ({ value: { exitCode: 128, stdout: '', stderr: 'fatal: not a git repository' } }))
  on('command.run', () => ({}))
  return { reached, shown, periodsPassed: () => periods }
}

const start = ($: { session: { start: (e: object) => Promise<unknown> } }) => $.session.start({ cwd: SPARE, surface: 'desktop', isInteractive: true })

const WAIT_MS = 20
const WAITS = 50

// The check-ins run on the clock after the chat has started, so a test waits for every period to pass.
async function periodsRun(periodsPassed: () => number): Promise<void> {
  for (let tries = 0; tries < WAITS && periodsPassed() < PERIODS; tries += 1) await new Promise(resolve => setTimeout(resolve, WAIT_MS))
  await new Promise(resolve => setTimeout(resolve, WAIT_MS))
}

test('a chat in a desktop spare folder checks in with cdd once, not every second', async ($, on) => {
  const { reached, periodsPassed } = chatInSpareFolder(on)

  await start($)
  await periodsRun(periodsPassed)

  expect(reached['chat.check_in']).toBe(1)
})

test("a chat in a desktop spare folder shows the server's words once its check-ins keep failing", async ($, on) => {
  const { shown, periodsPassed } = chatInSpareFolder(on)

  await start($)
  await periodsRun(periodsPassed)

  const checkInFailure = shown.find(failure => failure.startsWith('This chat has not reached cdd for 10 check-ins: chat.check_in failed: ProjectNotNamed:'))
  expect(checkInFailure).toContain(`which sent ${SPARE}, a spare folder the desktop app keeps a chat in before it opens in a project`)
})

test('a chat that moves from its spare folder to a project checks in with cdd again', async ($, on) => {
  const { reached, periodsPassed } = chatInSpareFolder(on, 5)

  await start($)
  await periodsRun(periodsPassed)

  expect(reached['chat.check_in']).toBeGreaterThan(1)
})
