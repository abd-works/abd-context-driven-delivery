// Why a page did not open in Claude's Browser pane, as the chat bar tells the person, and who opens it instead. The
// health panel's Graph icon is pressed: it opens its app through the same openInBrowserPane every app and the chat bar's
// files button open theirs through, and it needs no board to draw.
import { expect, test } from 'claude-code/testing'

import { askedToOpen, whyPaneNotCalled } from './browser-pane'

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

// Interaction: Claude Desktop's refusal of a plugin's own call to the browser pane while the chat is in auto mode.
const AUTO_MODE_REASON = "Not run: in auto mode Claude Desktop doesn't run this tool when a plugin's own code calls it. Have Claude make the call."
const AUTO_MODE_REFUSAL = `cdd-chat-ui: $.mcp.call(Claude_Browser, tabs_context) refused: PreToolUse:mcp__Claude_Browser__tabs_context hook error: ${AUTO_MODE_REASON}`
// Seed: the Graph app, running, as app.open and the server's health report answer it.
const GRAPH_APP = { label: 'Graph', status: 'running', port: 6173, url: 'http://127.0.0.1:6173/', server: { folder: 'C:/cdd/guidance-page', command: ['node', 'start.ts'] } }
const HEALTH = { connection: 'connected', report: { apps: [GRAPH_APP] }, toolCount: 1, problem: null, attempt: 0 }

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]
type Engine = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[0]

/** A chat in auto mode, its health panel showing the Graph app running: Claude Desktop refuses every call the plugin
 * makes to the browser pane, the cdd server answers app.open with the Graph app, and a prompt the bar submits reaches
 * the chat, or is dropped with dropReason. Answers what the chat was asked and the failure lines shown. */
function chatInAutoMode(on: TestOn, dropReason?: string, opened: typeof GRAPH_APP = GRAPH_APP) {
  const asked: string[] = []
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
    if (tool === 'app.open') return { value: { content: [{ type: 'text', text: JSON.stringify(opened) }], isError: false } }
    return { deny: 'no MCP server cdd' }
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
  on('prompt.submit', (_, e) => {
    const { text } = e as { text: string }
    asked.push(text)
    return dropReason === undefined ? { text } : { drop: dropReason }
  })
  const opening = () => (stored['cdd-board:appOpening']?.value ?? null) as { state: string; error: string | null } | null
  return { asked, opening }
}

async function pressGraph($: Engine) {
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'health-app-Graph' })
  await ui.unmount()
}

test('a page refused in auto mode tells the person to choose Bypass permissions at the bottom of the chat box', () => {
  expect(whyPaneNotCalled(AUTO_MODE_REFUSAL)).toContain('click the permission mode menu at the bottom of the chat box and choose Bypass permissions')
})

// Reported 2026-11-18 (Nov 18 demo): opening the Files viewer from the chat bar asked for Bypass permissions. Claude
// Desktop refuses only the plugin's own call; the same call made by Claude runs in auto mode.
test('a page refused in auto mode is handed to Claude to open in the browser pane', async ($, on) => {
  const { asked } = chatInAutoMode(on)

  await pressGraph($)

  expect(asked).toEqual([askedToOpen(`${GRAPH_APP.url}?project=C%3A%2Fwork&chat=chat-1`)])
})

// app.open answers a link naming the chat that called and its project, so a page an agent opens sends its failures to
// that chat; the bar sets both again in its own link, which names each once.
test('a page app.open answered naming the chat and project is opened naming each once', async ($, on) => {
  const { asked } = chatInAutoMode(on, undefined, { ...GRAPH_APP, url: `${GRAPH_APP.url}?project=C%3A%2Fwork&chat=chat-1` })

  await pressGraph($)

  expect(asked).toEqual([askedToOpen(`${GRAPH_APP.url}?project=C%3A%2Fwork&chat=chat-1`)])
})

test('a page handed to Claude leaves no failure to fix', async ($, on) => {
  const { opening } = chatInAutoMode(on)

  await pressGraph($)

  expect(opening()?.state).toBe('idle')
})

test('a page refused in auto mode that Claude was not asked to open still says how to let the bar open it', async ($, on) => {
  const { opening } = chatInAutoMode(on, 'a turn is running')

  await pressGraph($)

  expect(opening()?.error ?? '').toContain('choose Bypass permissions')
})
