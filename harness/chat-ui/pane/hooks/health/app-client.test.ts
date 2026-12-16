// (S) Chat Bar --> Open App From Health Panel
// A press on an app calls app.open, which can outlast the ten seconds the cdd server waits on a call, as while it starts
// or restarts the app's server: the server then answers that the call is still running, flagged still_running in its
// data, and an identical call waits for that same run. The press waits for that run's answer rather than showing a
// failure.
import { expect, test } from 'claude-code/testing'

const BAND = {
  plugin: 'cdd-board',
  component: 'AbovePrompt',
  requestId: 'above-prompt',
  props: {
    hasSurvey: false,
    isCollapsed: false,
    isWorking: false,
    maxRows: 24,
    bodyColumns: 120,
    scroll: { offset: 0, bodyRows: 24 },
    view: {},
  },
} as const

// Seed: the sentence the cdd server answers an app.open it could not finish in 10 seconds with.
const STILL_RUNNING = 'app.open is still running after 10 seconds; it was not started again. Call app.open again with the same arguments to get its result: an identical call waits for the run already going instead of starting another.'
const STILL_RUNNING_REPLY = {
  content: [{ type: 'text', text: STILL_RUNNING }],
  isError: false,
  structuredContent: { still_running: { tool: 'app.open', seconds: 10, message: STILL_RUNNING } },
}
// Seed: the Story UI as app.open answers it once its server answers, and the health panel showing it.
const STORY_UI = {
  label: 'Story UI',
  status: 'running',
  port: 8778,
  url: 'http://127.0.0.1:8778/story-map',
  server: { folder: 'C:/work/space/kanban/app', command: ['node', '--import', 'tsx', 'packages/session-board/serve.ts'] },
}
const STORY_UI_REPLY = { content: [{ type: 'text', text: JSON.stringify(STORY_UI) }], isError: false }
const HEALTH = { connection: 'connected', report: { apps: [STORY_UI] }, toolCount: 1, problem: null, attempt: 0 }

// Interaction: Claude Desktop's refusal of a plugin's own call to the browser pane in auto mode; the bar hands the page to
// Claude instead.
const AUTO_MODE_REASON = "Not run: in auto mode Claude Desktop doesn't run this tool when a plugin's own code calls it. Have Claude make the call."

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]
type Engine = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[0]

/** A chat whose health panel shows the Story UI, whose cdd server answers its nth app.open with reply(n), and whose
 * browser pane hands the page to Claude to open. With healthReply, the server answers its health report with it;
 * without, the report goes unanswered. Answers how many app.open calls were made and the opening stored. */
function chatWith(on: TestOn, reply: (n: number) => unknown, healthReply?: unknown) {
  let opens = 0
  const stored: Record<string, { value: unknown; version: number }> = { 'cdd-board:serverHealth': { value: HEALTH, version: 1 } }
  const keyOf = (e: unknown) => {
    const { plugin, key } = e as { plugin: string; key: string }
    return `${plugin}:${key}`
  }
  on('session.root', () => ({ value: 'C:/work' }))
  on('session.id', () => ({ value: 'chat-1' }))
  on('mcp.call', (_, e) => {
    const { server, tool } = e as { server: string; tool: string }
    if (server === 'Claude_Browser') return { deny: AUTO_MODE_REASON }
    if (tool === 'server-health.report' && healthReply) return { value: healthReply }
    if (tool !== 'app.open') return { deny: 'no MCP server cdd' }
    opens += 1
    return { value: reply(opens) }
  })
  on('tool.list', () => ({ value: [] }))
  on('process.run', () => ({ value: { exitCode: 128, stdout: '', stderr: 'fatal: not a git repository', isStdoutTruncated: false, isStderrTruncated: false } }))
  on('clock.after', () => new Promise(() => undefined))
  on('clock.every', () => new Promise(() => undefined))
  on('state.get', (_, e) => ({ value: stored[keyOf(e)] ?? { value: undefined, version: 0 } }))
  on('state.set', (_, e) => {
    const key = keyOf(e)
    const version = (stored[key]?.version ?? 0) + 1
    stored[key] = { value: (e as { value: unknown }).value, version }
    return { value: { isSet: true, version } }
  })
  on('prompt.submit', (_, e) => ({ text: (e as { text: string }).text }))
  const opening = () => (stored['cdd-board:appOpening']?.value ?? null) as { state: string; error: string | null } | null
  return { opens: () => opens, opening }
}

async function pressStoryUi($: Engine) {
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'health-app-Story UI' })
  await ui.unmount()
}

test('an app.open still running is called again, and the app it then answers opens with no failure', async ($, on) => {
  const chat = chatWith(on, n => (n === 1 ? STILL_RUNNING_REPLY : STORY_UI_REPLY))

  await pressStoryUi($)

  expect(chat.opening()).toMatchObject({ state: 'idle', error: null })
})

test('an app.open still running is asked again until it answers', async ($, on) => {
  const chat = chatWith(on, n => (n < 3 ? STILL_RUNNING_REPLY : STORY_UI_REPLY))

  await pressStoryUi($)

  expect(chat.opens()).toBe(3)
})

// Seed: the Story UI as app.open answers it when it left a server on the app's port whose folder it could not read, which
// may serve code from before the last install (review of card 2cd172f04c16).
const LEFT_RUNNING = 'port 8778 is held by process 7777, which was left running because the folder it works in cannot be read, so it may serve code from before the last install: stop process 7777 and open the app again to start the current code'
const STORY_UI_LEFT_REPLY = { content: [{ type: 'text', text: JSON.stringify({ ...STORY_UI, left_running: LEFT_RUNNING }) }], isError: false }

/** Whether the band, drawn again once the Story UI was pressed, shows text. */
async function shownOncePressed($: Engine, text: RegExp): Promise<boolean> {
  await pressStoryUi($)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const shown = Boolean(await ui.find({ type: 'Text', text }))
  await ui.unmount()
  return shown
}

test('an app opened while app.open left an old server on its port says so beside the app', async ($, on) => {
  chatWith(on, () => STORY_UI_LEFT_REPLY)

  expect(await shownOncePressed($, /held by process 7777/)).toBe(true)
})

test('an app opened with no old server left on its port says nothing of one', async ($, on) => {
  chatWith(on, () => STORY_UI_REPLY)

  expect(await shownOncePressed($, /held by process/)).toBe(false)
})

/** The cdd server's answer to a health report call, report. */
function reportReply(report: object) {
  return { content: [{ type: 'text', text: JSON.stringify(report) }], isError: false }
}

// The person stopped the old process by hand: the next health report lists the app with no left_running, and the bar
// stops saying it may be out of date (review of card 144c4a840cd1).
test('an app whose next health report names no old server left on its port no longer says it may be out of date', async ($, on) => {
  chatWith(on, () => STORY_UI_LEFT_REPLY, reportReply({ apps: [STORY_UI] }))

  expect(await shownOncePressed($, /held by process/)).toBe(false)
})

test('an app whose next health report still names the old server left on its port still says it may be out of date', async ($, on) => {
  chatWith(on, () => STORY_UI_LEFT_REPLY, reportReply({ apps: [{ ...STORY_UI, left_running: LEFT_RUNNING }] }))

  expect(await shownOncePressed($, /held by process 7777/)).toBe(true)
})

// The report the bar holds was read before app.open answered, and the server is too busy to send a new one: that report
// says nothing of the server app.open just found, so the warning stays (review of card c8c22405c510).
test('an app opened with an old server left on its port says so while the only health report was read before it opened', async ($, on) => {
  const busy = { ...STILL_RUNNING_REPLY, structuredContent: { still_running: { tool: 'server-health.report', seconds: 10, message: STILL_RUNNING } } }
  chatWith(on, () => STORY_UI_LEFT_REPLY, busy)

  expect(await shownOncePressed($, /held by process 7777/)).toBe(true)
})
