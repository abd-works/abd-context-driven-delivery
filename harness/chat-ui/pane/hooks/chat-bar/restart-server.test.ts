// (S) Person --> Restart Parts From Chat Bar
// Restart on the chat bar starts the cdd server again on the code in its checkout, so a Python edit takes effect. A
// toolset that no longer loads, such as one whose file was left half edited, is left out of the new server; the
// restart answers which one and why, and the bar tells the person rather than reading the restart as a plain success.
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

// Seed: what cdd.restart answered when server_health.py held a line half written, as the cdd server sends it.
const SKIPPED_TOOLSET = 'harness.diagnostics.server_health:ServerHealth'
const SKIPPED_REASON = 'invalid syntax (server_health.py, line 62)'
const RESTART_WITH_SKIPPED = { is_restarted: true, tools: 292, exceptions: [{ tool: SKIPPED_TOOLSET, reason: SKIPPED_REASON }] }
// Seed: what cdd.restart answered when every toolset loaded.
const RESTART_CLEAN = { is_restarted: true, tools: 293, exceptions: [] }

/** A chat in FOLDER whose board shows its main session and whose cdd server answers cdd.restart with restarted.
 * Answers the toasts the bar raised and the failure line it shows. */
function chatRestarting(on: TestOn, restarted: unknown) {
  const toasts: string[] = []
  let boardReads = 0
  const stored: Record<string, { value: unknown; version: number }> = {}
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
    if (tool === 'cdd.restart') return answer(restarted)
    if (tool === 'pattern-overlays.show') return answer({ session_file: 'main', every: [] })
    if (tool === 'board.overview') {
      boardReads += 1
      return answer(OVERVIEW)
    }
    return { deny: 'not stubbed' }
  })
  on('process.run', () => ({ value: { exitCode: 0, stdout: '', stderr: '' } }))
  on('tool.list', () => ({ value: [] }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.toast', (_, e) => {
    toasts.push((e as { text: string }).text)
    return { value: undefined }
  })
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
  const failure = () => (stored['cdd-board:failure']?.value ?? null) as { failure: string; context: string } | null
  return { toasts, failure, boardReads: () => boardReads }
}

const FINISHED_TURN = { answer: 'Done.', durationMs: 1, isAborted: false, turnId: 't1', reason: 'answer' } as const
const WAIT_MS = 20
const WAITS = 25

// A turn's end reads the board without holding the turn up, so the test waits for that read before pressing Restart.
async function pressRestart($: Parameters<Parameters<typeof test>[1]>[0], boardReads: () => number) {
  await $.turn.complete(FINISHED_TURN)
  for (let tries = 0; tries < WAITS && boardReads() === 0; tries += 1) await new Promise(resolve => setTimeout(resolve, WAIT_MS))
  await new Promise(resolve => setTimeout(resolve, WAIT_MS))
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'restart-button' })
  await ui.unmount()
}

test('a restart that left out a toolset names it and its reason on the failure line', async ($, on) => {
  const chat = chatRestarting(on, RESTART_WITH_SKIPPED)

  await pressRestart($, chat.boardReads)

  expect(chat.failure()?.failure).toContain(`${SKIPPED_TOOLSET}: ${SKIPPED_REASON}`)
})

test('a restart that left out a toolset does not toast a plain success', async ($, on) => {
  const chat = chatRestarting(on, RESTART_WITH_SKIPPED)

  await pressRestart($, chat.boardReads)

  expect(chat.toasts).not.toContain('cdd server restarted with 292 tools')
})

test('a restart that loaded every toolset toasts its tools and shows no failure', async ($, on) => {
  const chat = chatRestarting(on, RESTART_CLEAN)

  await pressRestart($, chat.boardReads)

  expect([chat.toasts.at(-1), chat.failure()]).toEqual(['cdd server restarted with 293 tools', null])
})
