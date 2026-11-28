// (S) Chat Bar --> Check CDD Server Health In Chat Bar
// The health mark reads server-health.report from the cdd server. A server that holds its port without answering, such
// as a hung or paused one, must not hold the mark on one try forever, and a server busy restarting, which answers that
// the report is still running, is up: it is never read as missing its tools.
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

// Interaction: the wait between reconnect tries, and the time limit the mark gives one call to the server.
const RECONNECT_WAIT_MS = 2000
const CALL_LIMIT_MS = 12000
// Seed: the health stored after a read that found the server stopped.
const DISCONNECTED = { connection: 'disconnected', report: null, toolCount: 0, problem: 'no connected MCP tool', attempt: 0 }
// Seed: the tools the chat loaded from cdd, server-health.report among them.
const TOOLS = [{ name: 'mcp__plugin_cdd_cdd__server-health.report' }, { name: 'mcp__plugin_cdd_cdd__board.overview' }]

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]
type Engine = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[0]

/** A chat whose stored health is stored, and whose cdd server answers its nth server-health.report with reply(n): a
 * reply object, or a promise that never settles for a server that never answers. The waits named in waitsThatPass pass
 * at once; every other wait on the clock never ends. Answers how many reports were asked for and the stored health. */
function chatWith(on: TestOn, stored: unknown, reply: (n: number) => unknown, waitsThatPass: number[]) {
  const state: Record<string, { value: unknown; version: number }> = { 'cdd-board:serverHealth': { value: stored, version: 1 } }
  let reports = 0
  const keyOf = (e: unknown) => {
    const { plugin, key } = e as { plugin: string; key: string }
    return `${plugin}:${key}`
  }
  on('session.root', () => ({ value: 'C:/work/shop' }))
  on('session.id', () => ({ value: 'chat-1' }))
  on('session.messages', () => ({ value: [] }))
  on('mcp.call', (_, e) => {
    if ((e as { tool: string }).tool !== 'server-health.report') return { deny: 'no MCP server cdd' }
    reports += 1
    const answer = reply(reports)
    return answer instanceof Promise ? answer : { value: answer }
  })
  on('prompt.submit', (_, e) => ({ text: (e as { text: string }).text }))
  on('tool.list', () => ({ value: TOOLS }))
  on('ui.toast', () => ({ value: undefined }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.invalidate', () => ({ value: undefined }))
  on('process.run', () => ({ value: { exitCode: 128, stdout: '', stderr: 'fatal: not a git repository', isStdoutTruncated: false, isStderrTruncated: false } }))
  on('fs.exists', () => ({ value: true }))
  on('fs.read', () => ({ value: '{}' }))
  on('clock.after', (_, e) => {
    if (!waitsThatPass.includes((e as { ms: number }).ms)) return new Promise(() => undefined)
    return new Promise(resolve => setTimeout(() => resolve({ value: undefined }), 1))
  })
  on('clock.every', () => new Promise(() => undefined))
  on('clock.sleep', () => ({ value: undefined }))
  on('state.get', (_, e) => ({ value: state[keyOf(e)] ?? { value: undefined, version: 0 } }))
  on('state.set', (_, e) => {
    const key = keyOf(e)
    const version = (state[key]?.version ?? 0) + 1
    state[key] = { value: (e as { value: unknown }).value, version }
    return { value: { isSet: true, version } }
  })
  const health = () => state['cdd-board:serverHealth']?.value as { connection: string; attempt: number }
  return { reports: () => reports, health }
}

const NEVER_ANSWERS = () => new Promise(() => undefined)

async function pressReconnect($: Engine) {
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'health-reconnect' })
  await ui.unmount()
}

// The tries and reads run on the engine's clock, so a test waits until the stored health reaches what it expects.
const WAIT_MS = 20
const WAITS = 50
async function settled(until: () => boolean): Promise<void> {
  for (let tries = 0; tries < WAITS && !until(); tries += 1) await new Promise(resolve => setTimeout(resolve, WAIT_MS))
}

test('a reconnect to a server that never answers gives up after its third try', async ($, on) => {
  const chat = chatWith(on, DISCONNECTED, NEVER_ANSWERS, [RECONNECT_WAIT_MS, CALL_LIMIT_MS])

  await pressReconnect($)
  await settled(() => chat.health().connection === 'disconnected')

  expect(chat.reports()).toBe(3)
})

test('a reconnect to a server that never answers ends disconnected, offering Reconnect again', async ($, on) => {
  const chat = chatWith(on, DISCONNECTED, NEVER_ANSWERS, [RECONNECT_WAIT_MS, CALL_LIMIT_MS])

  await pressReconnect($)
  await settled(() => chat.health().connection === 'disconnected')

  expect(chat.health()).toMatchObject({ connection: 'disconnected', attempt: 0 })
})

test('a prompt sent after a reconnect that gave up reads the health again', async ($, on) => {
  const chat = chatWith(on, DISCONNECTED, NEVER_ANSWERS, [RECONNECT_WAIT_MS, CALL_LIMIT_MS])
  await pressReconnect($)
  await settled(() => chat.health().connection === 'disconnected')

  await $.prompt.submit({ text: 'next prompt', asUser: true })
  await settled(() => chat.reports() > 3)

  expect(chat.reports()).toBe(4)
})
