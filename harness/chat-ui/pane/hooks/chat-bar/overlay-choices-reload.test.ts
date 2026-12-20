// (S) Person --> Choose Graph Overlays
// The + list on the chat bar holds the pattern overlays the cdd server answers for the chat's session. That list is kept
// in an atom, which outlives a reload of the mod. A list read while the server named the wrong project, such as just
// after a restart, held CDD's own patterns instead of the project's, and the bar never asked again. Each load of the
// mod reads the list once, so a reload brings back the patterns the server answers now.
import { expect, test } from 'claude-code/testing'

const BAND = {
  plugin: 'cdd-board',
  component: 'AbovePrompt',
  requestId: 'above-prompt',
  props: { hasSurvey: false, isCollapsed: false, isWorking: false, maxRows: 24, bodyColumns: 120, scroll: { offset: 0, bodyRows: 24 }, view: {} },
} as const

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]

// Seed: the folder the chat works in.
const FOLDER = 'C:/work/shop'

// Seed: the folder's main session, as board.overview sends it in active.
const MAIN = {
  title: 'main', last_activity: '', name: 'main', is_main: true, text: '', tags: [], children: [], is_pulled_out: false, is_stacked: false,
  session: { name: 'main', session_file: `${FOLDER}/.sessions/main/session.json`, title: 'main', repo_name: 'shop', branch: 'main', is_repository: true, root: FOLDER, scope: '', parent: '', workpath: '', practices: { every: [] }, handoff: '' },
  progress: [], column: { name: 'Discovery' }, is_closed: false, is_active: true, is_open: true, parent_choices: [], drop_targets: [], is_done: false,
  next: null, agent_context: '', worktree: '', new_chat_link: '', session_path: '', working_chat: null, stage_work: [], next_place: null, previous_place: null,
}
// Seed: board.overview for the folder, a git repository.
const OVERVIEW = { project: 'shop', is_clone: true, folder: FOLDER, practices: [], fidelities: [], columns: [{ name: 'Discovery', tickets: [{ name: 'main' }] }], active: MAIN }

// Seed: the list the bar kept from before the reload, read while the server named the checkout instead of the project.
const KEPT_FROM_WRONG_PROJECT = { ticket: 'main', choices: [{ session_file: 'main', name: 'lern_domain_driven', icon: 'LN', folder: 'cdd_guidance/patterns/lern_domain_driven', applied: false }], isOpen: false }
// Seed: pattern-overlays.show as the cdd server answers it now, naming the project's own pattern.
const PROJECT_PATTERNS = { session_file: 'main', every: [{ session_file: 'main', name: 'pml_lern_domain_driven', icon: 'PN', folder: 'guidelines/pml_lern_domain_driven', applied: false }] }

/** A chat in FOLDER whose bar kept KEPT_FROM_WRONG_PROJECT and whose cdd server now answers PROJECT_PATTERNS. */
function chatWithKeptOverlays(on: TestOn) {
  let overlayReads = 0
  const stored: Record<string, { value: unknown; version: number }> = { 'cdd-board:overlayChoices': { value: KEPT_FROM_WRONG_PROJECT, version: 1 } }
  const keyOf = (e: unknown) => {
    const { plugin, key } = e as { plugin: string; key: string }
    return `${plugin}:${key}`
  }
  const answer = (value: unknown) => ({ value: { content: [{ type: 'text', text: JSON.stringify(value) }], isError: false } })
  on('session.root', () => ({ value: FOLDER }))
  on('session.id', () => ({ value: 'chat-1' }))
  on('session.messages', () => ({ value: [] }))
  on('turn.complete', () => ({ text: 'Done.' }))
  on('mcp.call', (_, e) => {
    const tool = (e as { tool: string }).tool
    if (tool === 'board.overview') return answer(OVERVIEW)
    if (tool === 'pattern-overlays.show') {
      overlayReads += 1
      return answer(PROJECT_PATTERNS)
    }
    return { deny: 'not stubbed' }
  })
  on('process.run', () => ({ value: { exitCode: 0, stdout: '', stderr: '' } }))
  on('tool.list', () => ({ value: [] }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('ui.invalidate', () => ({ value: undefined }))
  on('clock.after', () => new Promise(() => undefined))
  on('clock.every', () => new Promise(() => undefined))
  on('clock.sleep', () => ({ value: undefined }))
  on('state.get', (_, e) => ({ value: stored[keyOf(e)] ?? { value: undefined, version: 0 } }))
  on('state.set', (_, e) => {
    const key = keyOf(e)
    const version = (stored[key]?.version ?? 0) + 1
    stored[key] = { value: (e as { value: unknown }).value, version }
    return { value: { isSet: true, version } }
  })
  const kept = () => (stored['cdd-board:overlayChoices']?.value ?? null) as { ticket: string; choices: { name: string }[] } | null
  return { kept, overlayReads: () => overlayReads }
}

const FINISHED_TURN = { answer: 'Done.', durationMs: 1, isAborted: false, turnId: 't1', reason: 'answer' } as const
const WAIT_MS = 20
const WAITS = 25

// A turn's end reads the board, and then the overlays, without holding the turn up, so the test waits for that read.
async function endTurn($: Parameters<Parameters<typeof test>[1]>[0], overlayReads: () => number) {
  await $.turn.complete(FINISHED_TURN)
  for (let tries = 0; tries < WAITS && overlayReads() === 0; tries += 1) await new Promise(resolve => setTimeout(resolve, WAIT_MS))
  await new Promise(resolve => setTimeout(resolve, WAIT_MS))
}

test('a reloaded mod reads the overlay list again though one is kept for the same session', async ($, on) => {
  const chat = chatWithKeptOverlays(on)

  await endTurn($, chat.overlayReads)

  expect(chat.kept()?.choices.map(choice => choice.name)).toEqual(['pml_lern_domain_driven'])
})
