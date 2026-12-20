// Found 2026-12-02 in the cdd servers' logs: a chat whose session was closed, and moved to .sessions/_complete, kept
// following the guidance selection of the session.json the bar had read, failing with SessionNotFoundError once a second
// until a turn read the board again. A read that says the session is not there reads the board again at once, which
// names the session the chat has open now, main once its own is closed, and follows that one.
import { expect, test } from 'claude-code/testing'

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]

const FOLDER = 'C:/work/shop'
// The wait before the bar follows the guidance selection again after a read failed.
const GUIDANCE_RETRY_MS = 1000
const CLOSED_FILE = `${FOLDER}/.sessions/checkout-flow/session.json`
const MAIN_FILE = `${FOLDER}/.sessions/main/session.json`

// Seed: a ticket of the board, its session at file.
const ticketOf = (name: string, file: string) => ({
  title: name, last_activity: '', name, is_main: name === 'main', text: '', tags: [], children: [], is_pulled_out: false, is_stacked: false,
  session: { name, session_file: file, title: name, repo_name: 'shop', branch: name, is_repository: true, root: FOLDER, scope: '', parent: '', workpath: '', practices: { every: [] }, handoff: '' },
  progress: [], column: { name: 'Discovery' }, is_closed: false, is_active: true, is_open: true, parent_choices: [], drop_targets: [], is_done: false,
  next: null, agent_context: '', worktree: FOLDER, new_chat_link: '', session_path: '', working_chat: null, stage_work: [], next_place: null, previous_place: null, dropped_work: [],
})
// Seed: the board of the chat's folder with ticket as the chat's open one.
const overviewOf = (ticket: ReturnType<typeof ticketOf>) => ({
  project: 'shop', is_clone: true, folder: FOLDER, practices: [], fidelities: [], columns: [{ name: 'Discovery', tickets: [{ name: ticket.name }] }], active: ticket,
})
const SELECTION = { version: 1, is_stage_chosen: false, stages: [], covered_stages: [], practices: [], fidelities: [], commands: {}, formats: { every: [], names: [], enabled: [], master: '', leading: [] } }

/** A chat in FOLDER whose board names checkout-flow as its session until that session is closed, by the first guidance
 * read, after which the board names main. Returns the session each guidance read named. */
function chatWhoseSessionCloses(on: TestOn) {
  const guidanceReads: string[] = []
  let isClosed = false
  const stored: Record<string, { value: unknown; version: number }> = {}
  const keyOf = (e: unknown) => {
    const { plugin, key } = e as { plugin: string; key: string }
    return `${plugin}:${key}`
  }
  const answer = (value: unknown) => ({ value: { content: [{ type: 'text', text: JSON.stringify(value) }], isError: false } })
  const failure = (text: string) => ({ value: { content: [{ type: 'text', text }], isError: true } })
  on('session.root', () => ({ value: FOLDER }))
  on('session.id', () => ({ value: 'chat-1' }))
  on('session.messages', () => ({ value: [] }))
  on('session.start', (_, e) => ({ cwd: (e as { cwd: string }).cwd }))
  on('command.register', () => ({ value: undefined }))
  on('fs.exists', () => ({ value: true }))
  on('fs.read', () => ({ value: '{}' }))
  on('mcp.call', (_, e) => {
    const { tool, args } = e as { tool: string; args: { session?: string } }
    if (tool === 'board.overview') return answer(overviewOf(isClosed ? ticketOf('main', MAIN_FILE) : ticketOf('checkout-flow', CLOSED_FILE)))
    if (tool === 'session.guidance_selection' || tool === 'session.guidance_selection_after') {
      guidanceReads.push(args.session ?? '')
      if (args.session === CLOSED_FILE) {
        isClosed = true
        return failure(`SessionNotFoundError: no session at '${CLOSED_FILE}': name the session.json of the session to work on`)
      }
      if (tool === 'session.guidance_selection') return answer(SELECTION)
      return new Promise(() => undefined)
    }
    return failure('not stubbed')
  })
  on('process.run', () => ({ value: { exitCode: 0, stdout: '', stderr: '' } }))
  on('tool.list', () => ({ value: [] }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('ui.invalidate', () => ({ value: undefined }))
  // Only the guidance selection's retry comes round: no turn and no opening retry reads the board again.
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
  return { guidanceReads }
}

const settled = () => new Promise(resolve => setTimeout(resolve, 20))

async function readsUntil(reads: string[], wanted: (reads: string[]) => boolean) {
  for (let tries = 0; tries < 50 && !wanted(reads); tries += 1) await settled()
}

test('a chat whose session was closed follows the guidance selection of the session it has open now', async ($, on) => {
  const chat = chatWhoseSessionCloses(on)

  await $.session.start({ cwd: FOLDER, surface: 'desktop', isInteractive: true })
  await readsUntil(chat.guidanceReads, reads => reads.includes(MAIN_FILE))

  expect(chat.guidanceReads).toContain(MAIN_FILE)
})

test('a chat whose session was closed asks for the closed session once', async ($, on) => {
  const chat = chatWhoseSessionCloses(on)

  await $.session.start({ cwd: FOLDER, surface: 'desktop', isInteractive: true })
  await readsUntil(chat.guidanceReads, reads => reads.filter(read => read === MAIN_FILE).length > 0)
  for (let tries = 0; tries < 5; tries += 1) await settled()

  expect(chat.guidanceReads.filter(read => read === CLOSED_FILE)).toHaveLength(1)
})
