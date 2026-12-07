// (S) Claude Code --> Ask The Chat To Reconnect To CDD
// The cdd plugin's server can be connected while it holds no tools, after a restart (chat a2fe5559, 2026-12-07), while the
// chat's own cdd entry, from the project's .mcp.json, holds them all. The bar then reads the board from that entry. When
// neither server has the tool, the bar tells the person what only they can do in /mcp, and sends the agent its reconnect
// prompt at most once in the chat, never a step the agent cannot carry out.
import { expect, test } from 'claude-code/testing'

// Seed: the folder the chat works in.
const FOLDER = 'C:/work/shop'
// Seed: what Claude Code answered board.overview on the plugin's server while it held no tools (chat a2fe5559).
const NO_TOOL = 'no connected MCP tool "board.overview" on a server named "plugin:cdd:cdd"'
// Seed: the tools the project's cdd entry holds, as Claude Code names them.
const PROJECT_TOOLS = [{ name: 'mcp__cdd__board_overview' }, { name: 'mcp__cdd__server-health_report' }]
// Seed: the board the project's cdd entry answers.
const BOARD = { sessions: [] }
// The wait between the bar's opening reads of the board.
const OPENING_RETRY_MS = 2000
// The bar reads the board once as the chat starts and then up to 30 times while cdd connects.
const OPENING_READS = 31

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]

/** A chat in FOLDER whose plugin cdd server holds no tools, and whose project cdd entry holds tools. The opening retries
 * run at once. Answers the servers each board.overview went to, the prompts the bar sent, and the stored chat bar. */
function chatWithToollessPluginServer(on: TestOn, tools: { name: string }[]) {
  const calledOn: string[] = []
  const submitted: string[] = []
  const stored: Record<string, { value: unknown; version: number }> = {}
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
    const { server, tool } = e as { server: string; tool: string }
    if (tool === 'board.overview') calledOn.push(server)
    const held = tools.some(named => named.name === `mcp__cdd__${tool.replaceAll('.', '_')}`)
    if (server === 'cdd' && held) return { value: { content: [{ type: 'text', text: JSON.stringify(BOARD) }] } }
    return { value: { content: [{ type: 'text', text: NO_TOOL }], isError: true } }
  })
  on('prompt.submit', (_, e) => {
    const { text } = e as { text: string }
    submitted.push(text)
    return { text }
  })
  on('tool.list', () => ({ value: tools }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.invalidate', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('clock.after', (_, e) => {
    if ((e as { ms: number }).ms !== OPENING_RETRY_MS) return new Promise(() => undefined)
    return new Promise(resolve => setTimeout(() => resolve({ value: undefined }), 1))
  })
  on('clock.sleep', () => ({ value: undefined }))
  on('clock.every', () => new Promise(() => undefined))
  on('state.get', (_, e) => ({ value: stored[keyOf(e)] ?? { value: undefined, version: 0 } }))
  on('state.set', (_, e) => {
    const key = keyOf(e)
    const version = (stored[key]?.version ?? 0) + 1
    stored[key] = { value: (e as { value: unknown }).value, version }
    return { value: { isSet: true, version } }
  })
  on('fs.exists', () => ({ value: true }))
  on('fs.read', () => ({ value: '{}' }))
  on('process.run', () => ({ value: { exitCode: 128, stdout: '', stderr: 'fatal: not a git repository' } }))
  // The chat bar's atom is kept with the shape it was stored in.
  const chatBar = () => (stored['cdd-board:chatBar']?.value as { value: { problem: string | null } } | undefined)?.value
  return { calledOn, submitted, chatBar }
}

const start = ($: { session: { start: (e: object) => Promise<unknown> } }) => $.session.start({ cwd: FOLDER, surface: 'desktop', isInteractive: true })

const WAIT_MS = 20
const WAITS = 100
async function settled(until: () => boolean): Promise<void> {
  for (let tries = 0; tries < WAITS && !until(); tries += 1) await new Promise(resolve => setTimeout(resolve, WAIT_MS))
  await new Promise(resolve => setTimeout(resolve, WAIT_MS * 5))
}

const FINISHED_TURN = { answer: 'Done.', durationMs: 1, isAborted: false, turnId: 't1', reason: 'answer' } as const

test('a plugin server holding no tools has the board read from the chat\'s project cdd entry', async ($, on) => {
  const chat = chatWithToollessPluginServer(on, PROJECT_TOOLS)

  await start($)
  await settled(() => chat.calledOn.includes('cdd'))

  expect(chat.calledOn.slice(0, 2)).toEqual(['plugin:cdd:cdd', 'cdd'])
})

test('a board read from the project cdd entry shows no problem', async ($, on) => {
  const chat = chatWithToollessPluginServer(on, PROJECT_TOOLS)

  await start($)
  await settled(() => chat.calledOn.includes('cdd'))

  expect(chat.chatBar()?.problem).toBe(null)
})

test('a tool neither cdd server holds tells the person to clear authentication and reconnect the plugin server in /mcp', async ($, on) => {
  const chat = chatWithToollessPluginServer(on, [])

  await start($)
  await settled(() => chat.calledOn.length >= OPENING_READS)

  expect(chat.chatBar()?.problem).toContain('in /mcp, click Clear authentication, then Reconnect, on plugin:cdd:cdd')
})

test('a tool neither cdd server holds sends the agent its reconnect prompt only once in the chat', async ($, on) => {
  const chat = chatWithToollessPluginServer(on, [])
  on('turn.complete', () => ({ text: 'Done.' }))

  await start($)
  await settled(() => chat.calledOn.length >= OPENING_READS)
  for (const turn of [1, 2, 3]) await $.turn.complete({ ...FINISHED_TURN, turnId: `t${turn}` })
  await settled(() => false)

  expect(chat.submitted.length).toBe(1)
})

test('the reconnect prompt asks nothing of the agent that only the person can do', async ($, on) => {
  const chat = chatWithToollessPluginServer(on, [])

  await start($)
  await settled(() => chat.submitted.length > 0)

  expect(chat.submitted[0]).not.toContain('run /reload-plugins')
})
