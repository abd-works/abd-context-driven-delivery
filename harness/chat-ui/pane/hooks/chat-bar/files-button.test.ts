// Asked 2026-12-17: "have this buttn openm graph instaf of legacy file app". The chat bar's files button, drawn as ▤
// beside the stages, opens the Graph app's page on the Knowledge Graph pane, never on the File Explorer and Content
// Viewer alone. The bar reads the board and the session's guidance selection once the chat starts, so the test starts
// the chat and waits for the button before pressing it.
import { expect, test } from 'claude-code/testing'

import { askedToOpen } from '../shared/browser-pane'

const BAND = {
  plugin: 'cdd-board',
  component: 'AbovePrompt',
  requestId: 'above-prompt',
  props: { hasSurvey: false, isCollapsed: false, isWorking: false, maxRows: 24, bodyColumns: 120, scroll: { offset: 0, bodyRows: 24 }, view: {} },
} as const

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]
type Engine = Parameters<Parameters<typeof test>[1]>[0]

const FOLDER = 'C:/work/shop'
const GUIDANCE_RETRY_MS = 1000
const SESSION_FILE = `${FOLDER}/.sessions/main/session.json`
const AUTO_MODE_REASON = "Not run: in auto mode Claude Desktop doesn't run this tool when a plugin's own code calls it. Have Claude make the call."

// Seed: the story map fidelity of the Discovery stage, as board.overview answers a ticket's progress.
const STORY_MAP = {
  ticket: { name: 'main' }, stage: { name: 'Discovery' }, practice: { key: 'stories', name: 'Stories' },
  fidelity: { slug: 'stories-story-map', name: 'Story Map' }, state: 'not_started', is_on: true, violation_count: 0,
  violating: [], report_file: '', next_action: 'generate', help: '', fidelities: [],
}
// Seed: the main ticket, open in the chat's folder, in Discovery.
const MAIN = {
  title: 'main', last_activity: '', name: 'main', is_main: true, text: '', tags: [], children: [], is_pulled_out: false, is_stacked: false,
  session: { name: 'main', session_file: SESSION_FILE, title: 'main', repo_name: 'shop', branch: 'main', is_repository: true, root: FOLDER, scope: '', parent: '', workpath: '', practices: { every: [] }, handoff: '' },
  progress: [STORY_MAP], column: { name: 'Discovery' }, is_closed: false, is_active: true, is_open: true, parent_choices: [], drop_targets: [], is_done: false,
  next: null, agent_context: '', worktree: FOLDER, new_chat_link: '', session_path: '', working_chat: null, stage_work: [], next_place: null, previous_place: null, dropped_work: [],
}
const OVERVIEW = { project: 'shop', is_clone: true, folder: FOLDER, practices: [], fidelities: [], columns: [{ name: 'Discovery', tickets: [{ name: 'main' }] }], active: MAIN }
// Seed: the session's guidance selection, covering the Discovery stage.
const SELECTION = { version: 1, is_stage_chosen: false, stages: [], covered_stages: ['Discovery'], practices: [], fidelities: [], commands: {}, formats: { every: [], names: [], enabled: [], master: '', leading: [] } }
// Seed: the Graph app, running, as app.open answers it.
const GRAPH_APP = { label: 'Graph', status: 'running', port: 6173, url: 'http://127.0.0.1:6173/', server: { folder: 'C:/cdd/guidance-page', command: ['node', 'start.ts'] } }

/** A chat in FOLDER in auto mode, its session in Discovery: Claude Desktop refuses the bar's own call to the browser
 * pane, so the bar asks Claude to open the page. Answers what the chat was asked. */
function chatInDiscovery(on: TestOn) {
  const asked: string[] = []
  const stored: Record<string, { value: unknown; version: number }> = {}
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
  on('fs.exists', () => ({ value: true }))
  on('fs.read', () => ({ value: '{}' }))
  on('mcp.call', (_, e) => {
    const { server, tool } = e as { server: string; tool: string }
    if (server === 'Claude_Browser') return { deny: AUTO_MODE_REASON }
    if (tool === 'board.overview') return answer(OVERVIEW)
    if (tool === 'session.guidance_selection') return answer(SELECTION)
    if (tool === 'session.guidance_selection_after') return new Promise(() => undefined)
    if (tool === 'app.open') return answer(GRAPH_APP)
    return { value: { content: [{ type: 'text', text: 'not stubbed' }], isError: true } }
  })
  on('process.run', () => ({ value: { exitCode: 0, stdout: '', stderr: '' } }))
  on('tool.list', () => ({ value: [] }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('ui.invalidate', () => ({ value: undefined }))
  on('clock.after', (_, e) => {
    if ((e as { ms: number }).ms !== GUIDANCE_RETRY_MS) return new Promise(() => undefined)
    return new Promise(resolve => setTimeout(() => resolve({ value: undefined }), 1))
  })
  on('clock.every', () => new Promise(() => undefined))
  on('clock.sleep', () => new Promise(() => undefined))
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
    return { text }
  })
  return { asked }
}

const WAIT_MS = 20
const WAITS = 50
const FILES_BUTTON = 'files-button'

const settled = () => new Promise(resolve => setTimeout(resolve, WAIT_MS))

async function drawn($: Engine) {
  await settled()
  return $.ui.mount({ ...BAND, surface: 'desktop' })
}

// The bar of a started chat, drawn once it shows the files button: the board and the selection are read after the start.
async function drawnWithFilesButton($: Engine) {
  await $.session.start({ cwd: FOLDER, surface: 'desktop', isInteractive: true })
  let bar = await drawn($)
  for (let tries = 0; tries < WAITS && !(await bar.find({ type: 'Button', key: FILES_BUTTON })); tries += 1) {
    await bar.unmount()
    bar = await drawn($)
  }
  return bar
}

test('the files button opens the Graph app on the Knowledge Graph pane', async ($, on) => {
  const { asked } = chatInDiscovery(on)
  const bar = await drawnWithFilesButton($)

  await bar.press({ key: FILES_BUTTON })
  await settled()
  await bar.unmount()

  expect(asked).toEqual([askedToOpen(`${GRAPH_APP.url}?chat=chat-1&session=main&panes=knowledge-graph`)])
})
