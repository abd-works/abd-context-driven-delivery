// (S) Person --> Choose Graph Overlays
// A press on a pattern in the chat bar's + list turns that pattern alone on or off: the bar sends pattern-overlay.apply
// for the pattern pressed, and the session decides what is chosen. The bar's list can be older than the session's, as
// when the guidance panel chose another pattern since the bar read it, so a bar that sent the whole list it holds would
// take that other pattern off again (review of card c4f072ef9c9d).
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

// Seed: the main ticket, open in the chat's folder.
const MAIN = {
  title: 'main', last_activity: '', name: 'main', is_main: true, text: '', tags: [], children: [], is_pulled_out: false, is_stacked: false,
  session: { name: 'main', session_file: `${FOLDER}/.sessions/main/session.json`, title: 'main', repo_name: 'shop', branch: 'main', is_repository: true, root: FOLDER, scope: '', parent: '', workpath: '', practices: { every: [] }, handoff: '' },
  progress: [], column: { name: 'Discovery' }, is_closed: false, is_active: true, is_open: true, parent_choices: [], drop_targets: [], is_done: false,
  next: null, agent_context: '', worktree: FOLDER, new_chat_link: '', session_path: '', working_chat: null, stage_work: [], next_place: null, previous_place: null, dropped_work: [],
}
// Seed: the board of the chat's folder, a git repository.
const OVERVIEW = { project: 'shop', is_clone: true, folder: FOLDER, practices: [], fidelities: [], columns: [{ name: 'Discovery', tickets: [{ name: 'main' }] }], active: MAIN }

// Seed: pattern-overlays.show as the bar read it: cdd_architecture applied, lern_domain_driven not yet.
const overlay = (name: string, icon: string, applied: boolean) => ({ session_file: 'main', name, icon, folder: `cdd_guidance/patterns/${name}`, applied })
const READ_BY_THE_BAR = { session_file: 'main', every: [overlay('cdd_architecture', 'CE', true), overlay('lern_domain_driven', 'LN', false)] }
// Seed: the session's overlays once the guidance panel has chosen lern_domain_driven too and cdd_architecture is pressed.
const AFTER_THE_PRESS = { session_file: 'main', every: [overlay('cdd_architecture', 'CE', false), overlay('lern_domain_driven', 'LN', true)] }

/** A chat in FOLDER whose session overlays the patterns READ_BY_THE_BAR names, recording each overlay change sent. */
function chatWithOverlays(on: TestOn) {
  const sent: { tool: string; args: Record<string, unknown> }[] = []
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
    const { tool, args } = e as { tool: string; args: Record<string, unknown> }
    if (tool === 'board.overview') return answer(OVERVIEW)
    if (tool === 'pattern-overlays.show') return answer(sent.length ? AFTER_THE_PRESS : READ_BY_THE_BAR)
    if (tool === 'session.guidance_selection_after') return new Promise(() => undefined)
    if (tool === 'pattern-overlay.apply' || tool === 'pattern-overlays.choose') {
      sent.push({ tool, args })
      return answer(AFTER_THE_PRESS.every[0])
    }
    return { value: { content: [{ type: 'text', text: 'not stubbed' }], isError: true } }
  })
  on('process.run', () => ({ value: { exitCode: 0, stdout: '', stderr: '' } }))
  on('tool.list', () => ({ value: [] }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('ui.invalidate', () => ({ value: undefined }))
  on('clock.after', () => new Promise(() => undefined))
  on('clock.every', () => new Promise(() => undefined))
  on('clock.sleep', () => new Promise(() => undefined))
  on('state.get', (_, e) => ({ value: stored[keyOf(e)] ?? { value: undefined, version: 0 } }))
  on('state.set', (_, e) => {
    const key = keyOf(e)
    const version = (stored[key]?.version ?? 0) + 1
    stored[key] = { value: (e as { value: unknown }).value, version }
    return { value: { isSet: true, version } }
  })
  const kept = () => (stored['cdd-board:overlayChoices']?.value ?? null) as { choices: { name: string; applied: boolean }[] } | null
  return { sent, kept }
}

const WAIT_MS = 20
const WAITS = 50
const settled = () => new Promise(resolve => setTimeout(resolve, WAIT_MS))

async function drawn($: Engine) {
  await settled()
  return $.ui.mount({ ...BAND, surface: 'desktop' })
}

// The bar of a started chat with its + list open, once it shows cdd_architecture in the list.
async function drawnWithListOpen($: Engine) {
  await $.session.start({ cwd: FOLDER, surface: 'desktop', isInteractive: true })
  let bar = await drawn($)
  for (let tries = 0; tries < WAITS && !(await bar.find({ type: 'Button', key: 'overlay-list' })); tries += 1) {
    await bar.unmount()
    bar = await drawn($)
  }
  await bar.press({ key: 'overlay-list' })
  await bar.unmount()
  return drawn($)
}

test('a press on a pattern in the list sends that pattern alone for the session to turn', async ($, on) => {
  const chat = chatWithOverlays(on)
  const ui = await drawnWithListOpen($)

  await ui.press({ key: 'overlay-pick-cdd_architecture' })
  await settled()

  expect(chat.sent.map(each => [each.tool, each.args.session, each.args.name, each.args.is_applied])).toEqual([['pattern-overlay.apply', 'main', 'cdd_architecture', false]])
  await ui.unmount()
})

test('the list shows the overlays the session answers after the press', async ($, on) => {
  const chat = chatWithOverlays(on)
  const ui = await drawnWithListOpen($)

  await ui.press({ key: 'overlay-pick-cdd_architecture' })
  await settled()

  expect(chat.kept()?.choices.filter(choice => choice.applied).map(choice => choice.name)).toEqual(['lern_domain_driven'])
  await ui.unmount()
})
