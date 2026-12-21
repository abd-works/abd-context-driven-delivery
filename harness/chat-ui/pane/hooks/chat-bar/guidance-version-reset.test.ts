// Found 2026-12-09: a press on a practice dot or a format chip changed the session but not the bar. The bar had drawn a
// selection whose version was above the one session.json holds now, as after the chat switched sessions or the file was
// written over, so it threw away every answer as older than what it showed. The bar now draws a press's own answer, the
// resource it changed (formats.enable answers the session's formats), and
// the waiting read's answer below the version it asked about, which comes when the read's wait ends: each is the session
// as it stands, not a stale one.
import { expect, test } from 'claude-code/testing'

const BAND = {
  plugin: 'cdd-board',
  component: 'AbovePrompt',
  requestId: 'above-prompt',
  props: { hasSurvey: false, isCollapsed: false, isWorking: false, maxRows: 24, bodyColumns: 120, scroll: { offset: 0, bodyRows: 24 }, view: {} },
} as const

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]
type Engine = Parameters<Parameters<typeof test>[1]>[0]

const FOLDER = 'C:/work/shop'
// The wait before the bar follows the guidance selection again, as while the first board read has not named the session.
const GUIDANCE_RETRY_MS = 1000
const SESSION_FILE = `${FOLDER}/.sessions/main/session.json`

// Seed: the main ticket, open in the chat's folder.
const MAIN = {
  title: 'main', last_activity: '', name: 'main', is_main: true, text: '', tags: [], children: [], is_pulled_out: false, is_stacked: false,
  session: { name: 'main', session_file: SESSION_FILE, title: 'main', repo_name: 'shop', branch: 'main', is_repository: true, root: FOLDER, scope: '', parent: '', workpath: '', practices: { every: [] }, handoff: '' },
  progress: [], column: { name: 'Discovery' }, is_closed: false, is_active: true, is_open: true, parent_choices: [], drop_targets: [], is_done: false,
  next: null, agent_context: '', worktree: FOLDER, new_chat_link: '', session_path: '', working_chat: null, stage_work: [], next_place: null, previous_place: null, dropped_work: [],
}
// Seed: the board of the chat's folder, a git repository: in a plain folder the bar shows only Create the git repository.
const OVERVIEW = { project: 'shop', is_clone: true, folder: FOLDER, practices: [], fidelities: [], columns: [{ name: 'Discovery', tickets: [{ name: 'main' }] }], active: MAIN }

// Seed: the session's guidance selection, offering the markdown group, as session.guidance_selection answers it.
const formats = (isChosen: boolean) => ({
  session_file: SESSION_FILE, every: [{ name: 'markdown', fidelity: 'stories-scenarios', enabled: isChosen, used: ['markdown'], master: false, behind: 0, failure: '' }], names: ['markdown'], enabled: isChosen ? ['markdown'] : [], master: '', leading: [],
})
const selection = (version: number, isChosen: boolean) => ({
  version, is_stage_chosen: false, stages: [], covered_stages: [], practices: [], fidelities: [], commands: {}, formats: formats(isChosen),
})

/** A chat in FOLDER whose bar last drew the selection at version 9 with markdown off, while session.json now holds
 * version 5 with markdown on, as the waiting read answers at once. */
function chatDrawnPastItsSession(on: TestOn, isReadAnswering = true) {
  const stored: Record<string, { value: unknown; version: number }> = {
    'cdd-board:guidance': { value: selection(9, false), version: 1 },
  }
  const keyOf = (e: unknown) => {
    const { plugin, key } = e as { plugin: string; key: string }
    return `${plugin}:${key}`
  }
  const answer = (value: unknown) => ({ value: { content: [{ type: 'text', text: JSON.stringify(value) }], isError: false } })
  let isAnswered = false
  on('session.root', () => ({ value: FOLDER }))
  on('session.id', () => ({ value: 'chat-1' }))
  on('session.messages', () => ({ value: [] }))
  on('session.start', (_, e) => ({ cwd: (e as { cwd: string }).cwd }))
  on('command.register', () => ({ value: undefined }))
  on('fs.exists', () => ({ value: true }))
  on('fs.read', () => ({ value: '{}' }))
  on('mcp.call', (_, e) => {
    const tool = (e as { tool: string }).tool
    if (tool === 'board.overview') return answer(OVERVIEW)
    if (tool === 'session.guidance_selection') return answer(selection(5, true))
    if (tool === 'session.guidance_selection_after') {
      if (isAnswered || !isReadAnswering) return new Promise(() => undefined)
      isAnswered = true
      return answer(selection(5, true))
    }
    if (tool === 'formats.enable') return answer(formats(true))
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
}

const WAIT_MS = 20
const WAITS = 50
const settled = () => new Promise(resolve => setTimeout(resolve, WAIT_MS))

type Drawn = Awaited<ReturnType<Engine['ui']['mount']>>

// Whether the markdown chip is drawn chosen: its box carries the accent behind it.
async function isMarkdownChosen(bar: Drawn) {
  const chip = await bar.find({ type: 'Box', key: 'format-markdown' })
  return Boolean(chip?.props.backgroundColor)
}

test('a bar drawn past its session draws the selection the session holds now', async ($, on) => {
  chatDrawnPastItsSession(on)
  await $.session.start({ cwd: FOLDER, surface: 'desktop', isInteractive: true })

  let bar = await $.ui.mount({ ...BAND, surface: 'desktop' })
  for (let tries = 0; tries < WAITS && !(await isMarkdownChosen(bar)); tries += 1) {
    await bar.unmount()
    await settled()
    bar = await $.ui.mount({ ...BAND, surface: 'desktop' })
  }

  expect(await isMarkdownChosen(bar)).toBe(true)
  await bar.unmount()
})

test('a press on a bar drawn past its session draws the selection the press left', async ($, on) => {
  chatDrawnPastItsSession(on, false)
  await $.session.start({ cwd: FOLDER, surface: 'desktop', isInteractive: true })
  let bar = await $.ui.mount({ ...BAND, surface: 'desktop' })
  for (let tries = 0; tries < WAITS && !(await bar.find({ type: 'Button', key: 'format-chip-markdown' })); tries += 1) {
    await bar.unmount()
    await settled()
    bar = await $.ui.mount({ ...BAND, surface: 'desktop' })
  }

  await bar.press({ key: 'format-chip-markdown' })
  await bar.unmount()
  await settled()
  bar = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await isMarkdownChosen(bar)).toBe(true)
  await bar.unmount()
})
