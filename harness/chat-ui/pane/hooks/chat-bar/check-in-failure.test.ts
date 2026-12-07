// (S) Claude Code --> Check In With CDD
// The chat bar checks in with cdd every second through chat.check_in. When check-ins keep failing, the bar shows the
// server's own words for the failure, such as the LaneUnreachable a restarting dev lane gives, never a JSON parse error
// from reading those words as the commands the check-in answers. A check-in Claude Code itself fails, while the chat's
// connection to cdd is down or reconnecting, shows as cdd not answering, with Claude Code's own words after it.
import { expect, test } from 'claude-code/testing'

// Seed: the folder the chat works in.
const FOLDER = 'C:/work/shop'
// Seed: what the cdd server answered chat.check_in while the dev lane restarted (debug report 2026-11-20).
const LANE_UNREACHABLE = 'LaneUnreachable: the cdd server on port 47801 did not answer a tool call sent from the other lane: [WinError 10054] An existing connection was forcibly closed by the remote host'
// Seed: what Claude Code's own MCP client threw for chat.check_in while the dev lane's server stopped answering and was
// started again (debug report 2026-11-30, issue 112).
const HOST_FAILURE = '{} is not iterable'
// How Claude Code words a refused call in the test kit: the plugin and the call, then the refusal's own words.
const HOST_FAILURE_AS_THROWN = `cdd-board: $.mcp.call: ${HOST_FAILURE}`
// The check-in's period, in milliseconds, and how many periods the test lets pass: more than the ten failed check-ins
// the bar waits for before it shows one.
const CHECK_IN_MS = 1000
const PERIODS = 12

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]

// Seed: what a cdd server that is busy answers chat.check_in after its ten-second wait (debug report 2026-11-30).
const STILL_RUNNING_MESSAGE = 'chat.check_in is still running after 10 seconds; it was not started again. Call chat.check_in again with the same arguments to get its result: an identical call waits for the run already going instead of starting another.'
const STILL_RUNNING = { still_running: { tool: 'chat.check_in', seconds: 10, message: STILL_RUNNING_MESSAGE } }
// Seed: the still-running answer as the chat hears it, its data in place of its text, and as the server sends it, the
// data flagged beside the text.
const STILL_RUNNING_AS_DATA = { content: [{ type: 'text', text: JSON.stringify(STILL_RUNNING) }], isError: false }
const STILL_RUNNING_FLAGGED = { content: [{ type: 'text', text: STILL_RUNNING_MESSAGE }], isError: false, structuredContent: STILL_RUNNING }
// Seed: a check-in answered with JSON that is not the list of waiting commands.
const NOT_A_LIST = { content: [{ type: 'text', text: '{}' }], isError: false }

type CheckInReply = { content: { type: string; text: string }[]; isError: boolean; structuredContent?: object }

// What the stubbed Claude Code answers a chat.check_in call with: the cdd server's reply, or a refusal of the call itself.
type CheckInAnswer = { value: CheckInReply } | { deny: string }

/** A chat in FOLDER, with CDD installed there, whose cdd server answers chat.check_in with the server's failure text,
 * flagged isError or not; every other tool fails. Answers each failure the bar showed, in order. */
function chatWhoseCheckInFails(on: TestOn, isError: boolean) {
  return chatWhoseCheckInAnswers(on, { value: { content: [{ type: 'text', text: LANE_UNREACHABLE }], isError } })
}

/** A chat in FOLDER, with CDD installed there, whose chat.check_in Claude Code answers with answer: the server's reply or
 * a refusal of the call; every other tool fails. Answers each failure the bar showed, in order, and how many check-in
 * periods have passed. */
function chatWhoseCheckInAnswers(on: TestOn, answer: CheckInAnswer, periodsToRun = PERIODS) {
  const shown: string[] = []
  let checkIns = 0
  const stored: Record<string, { value: unknown; version: number }> = {}
  let periods = 0
  const keyOf = (e: unknown) => {
    const { plugin, key } = e as { plugin: string; key: string }
    return `${plugin}:${key}`
  }
  on('session.root', () => ({ value: FOLDER }))
  on('session.id', () => ({ value: 'chat-1' }))
  on('session.messages', () => ({ value: [] }))
  on('session.start', (_, e) => ({ cwd: (e as { cwd: string }).cwd }))
  on('command.register', () => ({ value: undefined }))
  on('mcp.call', (_, e) => {
    const tool = (e as { tool: string }).tool
    if (tool === 'chat.check_in') {
      checkIns += 1
      return answer
    }
    if (tool === 'chat.confirm') return { value: { content: [{ type: 'text', text: 'null' }], isError: false } }
    return { value: { content: [{ type: 'text', text: 'not stubbed' }], isError: true } }
  })
  on('tool.list', () => ({ value: [] }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.invalidate', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('clock.after', () => new Promise(() => undefined))
  on('clock.sleep', () => ({ value: undefined }))
  on('clock.every', (_, e) => {
    if ((e as { ms: number }).ms !== CHECK_IN_MS || periods >= periodsToRun) return new Promise(() => undefined)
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
  const ran: string[] = []
  on('command.run', (_, e) => {
    ran.push(`${(e as { command: string }).command} ${(e as { args: string }).args}`)
    return {}
  })
  return { shown, ran, periodsPassed: () => periods, checkInsMade: () => checkIns }
}

const start = ($: { session: { start: (e: object) => Promise<unknown> } }) => $.session.start({ cwd: FOLDER, surface: 'desktop', isInteractive: true })

const WAIT_MS = 20
const WAITS = 50

// The check-ins run on the clock after the chat has started, so a test waits for the bar to show a check-in failure.
async function checkInFailureShown(shown: string[]): Promise<string | undefined> {
  const checkInFailure = () => shown.find(failure => failure.startsWith('This chat has not reached cdd'))
  for (let tries = 0; tries < WAITS && !checkInFailure(); tries += 1) await new Promise(resolve => setTimeout(resolve, WAIT_MS))
  return checkInFailure()
}

// Reported 2026-11-20: while the dev lane restarted, chat.check_in answered LaneUnreachable, and the bar showed
// 'JSON Parse error: Unexpected identifier "chat"' instead.
test("a check-in answered with the server's failure text shows that text, not a JSON parse error", async ($, on) => {
  const { shown } = chatWhoseCheckInFails(on, false)

  await start($)

  expect(await checkInFailureShown(shown)).toBe(`This chat has not reached cdd for 10 check-ins: chat.check_in failed: ${LANE_UNREACHABLE}`)
})

test("a check-in the server flags as failed shows the server's text, naming chat.check_in", async ($, on) => {
  const { shown } = chatWhoseCheckInFails(on, true)

  await start($)

  expect(await checkInFailureShown(shown)).toBe(`This chat has not reached cdd for 10 check-ins: chat.check_in failed: ${LANE_UNREACHABLE}`)
})

// Reported 2026-11-30 (issue 112): while the dev lane's server stopped answering and was started again, Claude Code's own
// MCP client failed chat.check_in, and the bar showed only its words, '{} is not iterable', saying nothing of cdd.
test("a check-in Claude Code itself fails shows as cdd not answering, with Claude Code's words after it", async ($, on) => {
  const { shown } = chatWhoseCheckInAnswers(on, { deny: HOST_FAILURE })

  await start($)

  expect(await checkInFailureShown(shown)).toBe(`This chat has not reached cdd for 10 check-ins: cdd did not answer (plugin:cdd:cdd): ${HOST_FAILURE_AS_THROWN}`)
})

// Reported 2026-11-30: a check-in answered with JSON that was not a list showed '{} is not iterable'.
test("a check-in answered with JSON that is not a list shows the server's text, naming chat.check_in", async ($, on) => {
  const { shown } = chatWhoseCheckInAnswers(on, { value: NOT_A_LIST })

  await start($)

  expect(await checkInFailureShown(shown)).toBe('This chat has not reached cdd for 10 check-ins: chat.check_in failed: {}')
})

// Reported 2026-11-30: a busy server answered chat.check_in as still running, which the chat hears as its data, and
// the bar counted each such check-in as failed.
test('a check-in the server answers as still running, read as its data, is not a failed check-in', async ($, on) => {
  const { shown, periodsPassed } = chatWhoseCheckInAnswers(on, { value: STILL_RUNNING_AS_DATA })

  await start($)

  expect(await checkInFailureShown(shown)).toBeUndefined()
  expect(periodsPassed()).toBe(PERIODS)
})

test('a check-in the server flags as still running is not a failed check-in', async ($, on) => {
  const { shown, periodsPassed } = chatWhoseCheckInAnswers(on, { value: STILL_RUNNING_FLAGGED })

  await start($)

  expect(await checkInFailureShown(shown)).toBeUndefined()
  expect(periodsPassed()).toBe(PERIODS)
})

// Reported 2026-12-02 (card board-comment-send-reaches-chat): an idle chat checks in only every five seconds, so after a
// repin restarted cdd it stayed unreached until its next idle check-in, and the board's Send in that gap failed with
// the chat not connected. A chat whose check-in failed checks in again at the next tick, idle or not, until one answers.
// Seed: past the sixty ticks a chat checks in every second after it last worked, then ten idle ticks.
const IDLE_PERIODS = 70

test('an idle chat whose check-in failed checks in again at the next tick', async ($, on) => {
  const { checkInsMade, periodsPassed } = chatWhoseCheckInAnswers(on, { deny: HOST_FAILURE }, IDLE_PERIODS)

  await start($)
  for (let tries = 0; tries < WAITS && periodsPassed() < IDLE_PERIODS; tries += 1) await new Promise(resolve => setTimeout(resolve, WAIT_MS))
  await new Promise(resolve => setTimeout(resolve, WAIT_MS))

  expect(checkInsMade()).toBe(IDLE_PERIODS)
})

// Seed: a failure the Story UI sent the chat that opened it, as its check-in answers it.
const PAGE_FAILURE = { failure: 'cdd epic.move_before failed: StoryMapEditRefused', context: 'Dragging an epic in the Story UI' }
const PAGE_FAILURE_SENT = { content: [{ type: 'text', text: JSON.stringify([{ message: 'm-1', kind: 'failure', text: JSON.stringify(PAGE_FAILURE) }]) }], isError: false }

// Requested 2026-12-06: a failure a page sends its chat is fixed by the chat at once, without the person pressing Fix.
test('a failure a page sends the chat goes to the chat to fix, without the person pressing Fix', async ($, on) => {
  const { ran } = chatWhoseCheckInAnswers(on, { value: PAGE_FAILURE_SENT }, 1)

  await start($)
  for (let tries = 0; tries < WAITS && !ran.length; tries += 1) await new Promise(resolve => setTimeout(resolve, WAIT_MS))

  expect(ran.join(' ')).toContain(PAGE_FAILURE.failure)
})
