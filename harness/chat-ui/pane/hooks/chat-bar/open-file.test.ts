// Issue 305: a chat working in a second worktree of the repository was sent open_file for its robot brief, and the Files
// app read the file in the session of another checkout, whose roots do not hold it (PathOutsideRootsError). An open_file
// names the file with the checkout and the session the asking call works in (FileToOpen), and the chat bar opens the
// Files page for that checkout and session, never for the checkout the bar itself works in.
import { expect, test } from 'claude-code/testing'

import { askedToOpen } from '../shared/browser-pane'

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]

// Seed: the checkout the chat bar works in, as git names its top.
const FOLDER = 'C:/work/shop'
// Seed: the file to open, kept in another checkout of the same repository, and the session it is read in there.
const OTHER_CHECKOUT = 'C:/work/shop-worktrees/overlay-migrate'
const BRIEF = `${OTHER_CHECKOUT}/.sessions/overlay-patterns/robot-brief.md`
const FILE_TO_OPEN = { path: BRIEF, project: OTHER_CHECKOUT, session: 'overlay-patterns' }
// Seed: the Graph app, running, as app.open answers it.
const GRAPH_APP = { label: 'Graph', status: 'running', port: 6173, url: 'http://127.0.0.1:6173/', server: { folder: 'C:/cdd/guidance-page', command: ['node', 'start.ts'] } }
const CHECK_IN_MS = 1000
const AUTO_MODE_REASON = "Not run: in auto mode Claude Desktop doesn't run this tool when a plugin's own code calls it. Have Claude make the call."

/** A chat in FOLDER, in auto mode, whose first check-in takes command; every later one takes nothing. Claude Desktop
 * refuses the bar's own call to the browser pane, so the bar asks Claude to open the page: answers what Claude was asked
 * and what the bar confirmed. */
function chatSentOpenFile(on: TestOn, command: { message: string; kind: string; text: string }) {
  const asked: string[] = []
  const confirmed: unknown[] = []
  const stored: Record<string, { value: unknown; version: number }> = {}
  let checkIns = 0
  const keyOf = (e: unknown) => {
    const { plugin, key } = e as { plugin: string; key: string }
    return `${plugin}:${key}`
  }
  const answer = (value: unknown) => ({ value: { content: [{ type: 'text', text: JSON.stringify(value) }], isError: false } })
  on('session.root', () => ({ value: FOLDER }))
  on('session.id', () => ({ value: 'chat-1' }))
  on('session.messages', () => ({ value: [] }))
  on('session.start', (_, e) => ({ cwd: (e as { cwd: string }).cwd }))
  on('command.register', () => ({ value: undefined }))
  on('mcp.call', (_, e) => {
    const { server, tool, args } = e as { server: string; tool: string; args: Record<string, unknown> }
    if (server === 'Claude_Browser') return { deny: AUTO_MODE_REASON }
    if (tool === 'chat.check_in') return answer((checkIns += 1) === 1 ? [command] : [])
    if (tool === 'chat.confirm') {
      confirmed.push(args)
      return answer(null)
    }
    if (tool === 'app.open') return answer(GRAPH_APP)
    return { value: { content: [{ type: 'text', text: 'not stubbed' }], isError: true } }
  })
  on('tool.list', () => ({ value: [] }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.invalidate', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('clock.after', () => new Promise(() => undefined))
  on('clock.sleep', () => ({ value: undefined }))
  on('clock.every', (_, e) => {
    if ((e as { ms: number }).ms !== CHECK_IN_MS || checkIns >= 1) return new Promise(() => undefined)
    return new Promise(resolve => setTimeout(() => resolve({ value: undefined }), 1))
  })
  on('state.get', (_, e) => ({ value: stored[keyOf(e)] ?? { value: undefined, version: 0 } }))
  on('state.set', (_, e) => {
    const key = keyOf(e)
    const version = (stored[key]?.version ?? 0) + 1
    stored[key] = { value: (e as { value: unknown }).value, version }
    return { value: { isSet: true, version } }
  })
  on('fs.exists', () => ({ value: true }))
  on('fs.read', () => ({ value: '{}' }))
  on('process.run', () => ({ value: { exitCode: 0, stdout: `${FOLDER}\n`, stderr: '' } }))
  on('prompt.submit', (_, e) => {
    const { text } = e as { text: string }
    asked.push(text)
    return { text }
  })
  return { asked, confirmed }
}

const WAIT_MS = 20
const WAITS = 50

async function opened(asked: string[]): Promise<string | undefined> {
  for (let tries = 0; tries < WAITS && !asked.length; tries += 1) await new Promise(resolve => setTimeout(resolve, WAIT_MS))
  return asked[0]
}

test("an open_file opens the Files page of the checkout and session it names, not the bar's own checkout", async ($, on) => {
  const { asked } = chatSentOpenFile(on, { message: 'm1', kind: 'open_file', text: JSON.stringify(FILE_TO_OPEN) })

  await $.session.start({ cwd: FOLDER, surface: 'desktop', isInteractive: true })

  const link = new URL(`${GRAPH_APP.url}?project=${encodeURIComponent(OTHER_CHECKOUT)}&chat=chat-1&session=overlay-patterns&panes=file-explorer%2Ccontent-viewer&file=${encodeURIComponent(BRIEF)}`)
  expect(await opened(asked)).toBe(askedToOpen(link.toString()))
})

test('an open_file that does not name its checkout and session is refused, naming what it held, and opens nothing', async ($, on) => {
  const { asked, confirmed } = chatSentOpenFile(on, { message: 'm1', kind: 'open_file', text: BRIEF })

  await $.session.start({ cwd: FOLDER, surface: 'desktop', isInteractive: true })

  for (let tries = 0; tries < WAITS && !confirmed.length; tries += 1) await new Promise(resolve => setTimeout(resolve, WAIT_MS))
  expect([asked, confirmed]).toEqual([[], [{ chat: 'chat-1', message: 'm1', is_shown: false, reason: `the open_file does not name its file as JSON with its path, project and session: ${BRIEF}`, chat_folder: FOLDER, conversation_id: 'chat-1' }]])
})
