// (S) Guidance --> Refuse Hand Edit Of Practice Model File
// Before the agent's Edit or Write runs, the chat bar asks the session whether the file is a practice's model file
// (session.hand_edit_refusal); a model file's edit is denied with the session's reason, naming the node tools to use,
// and any other edit runs.
import { expect, test } from 'claude-code/testing'

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]
type TestEngine = Parameters<Parameters<typeof test>[1]>[0]

// Seed: the folder the chat works in, its story map, and a file no practice declares.
const FOLDER = 'C:/work/shop'
const STORY_MAP = `${FOLDER}/.context/story-map.md`
const README = `${FOLDER}/README.md`
const SESSION_FILE = `${FOLDER}/.sessions/checkout-flow/session.json`
// Seed: what the session answers for the story map, as Stories' hand_edit_refusal words it.
const REFUSAL = '.context/story-map.md is the Stories practice\'s model (story_map), changed only through its node tools. Use: epic.new_story, story.rename.'

// Seed: the checkout-flow session, active on the board, as board.overview sends it.
const CHECKOUT_FLOW = {
  title: 'checkout-flow', last_activity: '', name: 'checkout-flow', is_main: false, text: '', tags: [], children: [], is_pulled_out: false, is_stacked: false,
  session: { name: 'checkout-flow', session_file: SESSION_FILE, title: 'checkout-flow', repo_name: 'shop', branch: 'checkout-flow', is_repository: true, root: FOLDER, scope: '', parent: '', workpath: '', practices: { every: [] }, handoff: '' },
  progress: [], column: { name: 'Discovery' }, is_closed: false, is_active: true, is_open: true, parent_choices: [], drop_targets: [], is_done: false,
  next: null, agent_context: '', worktree: '', new_chat_link: '', session_path: '', working_chat: null, stage_work: [], next_place: null, previous_place: null,
}
const OVERVIEW = { project: 'shop', is_clone: true, folder: FOLDER, practices: [], fidelities: [], columns: [{ name: 'Discovery', tickets: [{ name: 'checkout-flow' }] }], active: CHECKOUT_FLOW }

const FINISHED_TURN = { answer: 'Done.', durationMs: 1, isAborted: false, turnId: 't1', reason: 'answer' } as const
const WAIT_MS = 20
const WAITS = 25

/** A chat in FOLDER whose board shows checkout-flow active; each file the agent's edit tool really ran on is kept. */
function chatOnCheckoutFlow(on: TestOn) {
  const called: { tool: string; args: Record<string, unknown> }[] = []
  const edited: string[] = []
  const stored: Record<string, { value: unknown; version: number }> = {}
  const keyOf = (e: unknown) => {
    const { plugin, key } = e as { plugin: string; key: string }
    return `${plugin}:${key}`
  }
  const answer = (value: unknown) => ({ value: { content: [{ type: 'text', text: JSON.stringify(value) }], isError: false } })
  const text = (value: string) => ({ value: { content: [{ type: 'text', text: value }], isError: false } })
  on('session.root', () => ({ value: FOLDER }))
  on('session.id', () => ({ value: 'chat-1' }))
  on('session.messages', () => ({ value: [] }))
  on('turn.complete', () => ({ text: 'Done.' }))
  on('mcp.call', (_, e) => {
    const { tool, args } = e as { tool: string; args: Record<string, unknown> }
    called.push({ tool, args })
    if (tool === 'board.overview') return answer(OVERVIEW)
    if (tool === 'session.hand_edit_refusal') return text(args.path === STORY_MAP ? REFUSAL : '')
    if (tool === 'session.check_changed_artifact') return answer({ path: args.path, checked: [] })
    return { value: { content: [{ type: 'text', text: 'not stubbed' }], isError: true } }
  })
  on('tool.call', (_, e) => {
    const path = (e as { file_path?: string }).file_path ?? ''
    edited.push(path)
    return { result: { filePath: path }, isError: false }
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
  return { called, edited }
}

// The bar's own reads after a tool call run without holding the call up, so each test waits for them before it ends.
async function settled(): Promise<void> {
  await new Promise(resolve => setTimeout(resolve, WAIT_MS * WAITS))
}

async function boardRead($: TestEngine, called: { tool: string }[]): Promise<void> {
  await $.turn.complete(FINISHED_TURN)
  for (let tries = 0; tries < WAITS && !called.some(call => call.tool === 'board.overview'); tries += 1) await new Promise(resolve => setTimeout(resolve, WAIT_MS))
}

test('an edit of the story map is denied with the session\'s reason', async ($, on) => {
  const { called } = chatOnCheckoutFlow(on)
  await boardRead($, called)

  const ran = await $.tool.call({ tool: 'Edit', file_path: STORY_MAP, old_string: 'Order Placement', new_string: 'Place Order' })

  await settled()
  expect(ran.deny).toBe(REFUSAL)
})

test('a denied edit of the story map never runs', async ($, on) => {
  const { called, edited } = chatOnCheckoutFlow(on)
  await boardRead($, called)

  await $.tool.call({ tool: 'Write', file_path: STORY_MAP, content: '# Story Map\n' })

  await settled()
  expect(edited).toEqual([])
})

test('an edit of a file no practice declares runs', async ($, on) => {
  const { called, edited } = chatOnCheckoutFlow(on)
  await boardRead($, called)

  await $.tool.call({ tool: 'Edit', file_path: README, old_string: 'shop', new_string: 'book shop' })

  await settled()
  expect(edited).toEqual([README])
})

test('a read of the story map asks nothing', async ($, on) => {
  const { called } = chatOnCheckoutFlow(on)
  await boardRead($, called)

  await $.tool.call({ tool: 'Read', file_path: STORY_MAP })

  await settled()
  expect(called.filter(call => call.tool === 'session.hand_edit_refusal')).toEqual([])
})
