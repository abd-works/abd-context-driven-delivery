// Requested 2026-12-09: a press on a chip, a stage or a practice's dot must show at once and never wait for cdd. The bar
// shows the chip turned the moment it is pressed and sends formats.enable without waiting; a second press is taken at
// once and sends its own, the other way; an answer to an earlier press never draws over a later one still on its way.
// The bar reads the board and follows the session's guidance selection once the chat starts, never while it draws, so
// each test starts the chat and waits for the chip before pressing it.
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

// Seed: the session's guidance selection, offering the markdown format, as session.guidance_selection answers it.
const formats = (isChosen: boolean) => ({
  session_file: SESSION_FILE, every: [{ name: 'markdown', fidelity: 'stories-scenarios', enabled: isChosen, used: ['markdown'], master: false, behind: 0, failure: '' }], names: ['markdown'], enabled: isChosen ? ['markdown'] : [], master: '', leading: [],
})
const selection = (version: number, isChosen: boolean) => ({
  version, is_stage_chosen: false, stages: [], covered_stages: [], practices: [], fidelities: [], commands: {}, formats: formats(isChosen),
})

/** A chat in FOLDER, with CDD installed there, whose session offers the markdown chip, and whose formats.enable answers only
 * when the test lets it. */
function chatWithFormatChip(on: TestOn) {
  const toggles: boolean[] = []
  const answers: (() => void)[] = []
  let answerToggle: () => void = () => undefined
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
    const tool = (e as { tool: string }).tool
    if (tool === 'board.overview') return answer(OVERVIEW)
    if (tool === 'session.guidance_selection') return answer(selection(1, false))
    // The waiting read answers only once something changes, which nothing in this test does.
    if (tool === 'session.guidance_selection_after') return new Promise(() => undefined)
    if (tool === 'formats.enable') {
      const isEnabled = (e as { args: { is_enabled: boolean } }).args.is_enabled
      toggles.push(isEnabled)
      const previous = answerToggle
      return new Promise(resolve => {
        answerToggle = () => {
          previous()
          resolve(answer(formats(isEnabled)))
        }
        answers.push(() => resolve(answer(formats(isEnabled))))
      })
    }
    return { value: { content: [{ type: 'text', text: 'not stubbed' }], isError: true } }
  })
  on('process.run', () => ({ value: { exitCode: 0, stdout: '', stderr: '' } }))
  on('tool.list', () => ({ value: [] }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('ui.invalidate', () => ({ value: undefined }))
  // Only the guidance selection's retry comes round, so the bar follows the selection once the board names the session.
  on('clock.after', (_, e) => {
    if ((e as { ms: number }).ms !== GUIDANCE_RETRY_MS) return new Promise(() => undefined)
    return new Promise(resolve => setTimeout(() => resolve({ value: undefined }), 1))
  })
  on('clock.every', () => new Promise(() => undefined))
  // The busy wheel turns on each sleep while the press runs, so a sleep that answers at once would turn it forever.
  on('clock.sleep', () => new Promise(() => undefined))
  on('state.get', (_, e) => ({ value: stored[keyOf(e)] ?? { value: undefined, version: 0 } }))
  on('state.set', (_, e) => {
    const key = keyOf(e)
    const version = (stored[key]?.version ?? 0) + 1
    stored[key] = { value: (e as { value: unknown }).value, version }
    return { value: { isSet: true, version } }
  })
  return { toggles, answer: () => answerToggle(), answerFirst: () => answers[0]!() }
}

const start = ($: Engine) => $.session.start({ cwd: FOLDER, surface: 'desktop', isInteractive: true })

const WAIT_MS = 20
const WAITS = 50
const CHIP = 'format-chip-markdown'

const settled = () => new Promise(resolve => setTimeout(resolve, WAIT_MS))

// The bar drawn again, as the engine draws it once what it shows has changed.
async function drawn($: Engine) {
  await settled()
  return $.ui.mount({ ...BAND, surface: 'desktop' })
}

// The bar of a started chat, drawn once it shows the markdown chip: the board and the selection are read after the start.
async function drawnWithChip($: Engine) {
  await start($)
  let bar = await drawn($)
  for (let tries = 0; tries < WAITS && !(await bar.find({ type: 'Button', key: CHIP })); tries += 1) {
    await bar.unmount()
    bar = await drawn($)
  }
  return bar
}

// Whether the markdown chip is drawn chosen: its box carries the accent behind it.
async function isChosen(bar: Awaited<ReturnType<typeof drawn>>) {
  const chip = await bar.find({ type: 'Box', key: 'format-markdown' })
  return Boolean(chip?.props.backgroundColor)
}

// The bar drawn again after a press on the markdown chip, with no answer from the server yet.
async function pressedOnce($: Engine) {
  const bar = await drawnWithChip($)
  await bar.press({ key: CHIP })
  await bar.unmount()
  return drawn($)
}

test('a pressed format chip shows chosen before formats.enable answers', async ($, on) => {
  chatWithFormatChip(on)

  const ui = await pressedOnce($)

  expect(await isChosen(ui)).toBe(true)
  await ui.unmount()
})

test('a second press while the first runs sends the chip turned back', async ($, on) => {
  const chat = chatWithFormatChip(on)
  const ui = await pressedOnce($)

  await ui.press({ key: CHIP })
  await settled()

  expect(chat.toggles).toEqual([true, false])
  await ui.unmount()
})

test('a second press shows the chip turned back before either press answers', async ($, on) => {
  chatWithFormatChip(on)
  const first = await pressedOnce($)
  await first.press({ key: CHIP })
  await first.unmount()

  const ui = await drawn($)

  expect(await isChosen(ui)).toBe(false)
  await ui.unmount()
})

test('the first answer landing while the second press runs leaves the second press shown', async ($, on) => {
  const chat = chatWithFormatChip(on)
  const first = await pressedOnce($)
  await first.press({ key: CHIP })
  await first.unmount()

  chat.answerFirst()
  const ui = await drawn($)

  expect(await isChosen(ui)).toBe(false)
  await ui.unmount()
})
