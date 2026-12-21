// (S) Claude Code --> Read The Board After A CDD Tool Call
// The agent changes the board through cdd's tools without telling the bar, so the bar reads board.overview after each
// cdd tool call. Every read waits its turn on the cdd server's one interpreter, and a burst of calls, the agent's and its
// robots', asked for one read each and held the server for seconds (issue 208). Reads asked for while one is under way
// fold into one more read after it, and the call's answer never waits on a read.
import { expect, test } from 'claude-code/testing'

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]

// Seed: the folder the chat works in, and its main session, active on the board, as board.overview sends it.
const FOLDER = 'C:/work/shop'
const MAIN = {
  title: 'main', last_activity: '', name: 'main', is_main: true, text: '', tags: [], children: [], is_pulled_out: false, is_stacked: false,
  session: { name: 'main', session_file: `${FOLDER}/.sessions/main/session.json`, title: 'main', repo_name: 'shop', branch: 'main', is_repository: true, root: FOLDER, scope: '', parent: '', workpath: '', practices: { every: [] }, handoff: '' },
  progress: [], column: { name: 'Discovery' }, is_closed: false, is_active: true, is_open: false, parent_choices: [], drop_targets: [], is_done: false,
  next: null, agent_context: '', worktree: '', new_chat_link: '', session_path: '', working_chat: null, stage_work: [], next_place: null, previous_place: null,
}
const OVERVIEW = { project: 'shop', is_clone: true, folder: FOLDER, practices: [], fidelities: [], columns: [{ name: 'Discovery', tickets: [{ name: 'main' }] }], active: MAIN }
// The agent's cdd tool calls in one burst, each made while the bar's first read is still under way.
const BURST = 5
const WAIT_MS = 20
const WAITS = 25

/** A chat in FOLDER whose board.overview answers only once release is called, so a read stays under way while the test
 * makes calls; counts the board reads asked of the server. */
function chatWithASlowBoard(on: TestOn) {
  const answered: (() => void)[] = []
  const stored: Record<string, { value: unknown; version: number }> = {}
  const counted = { reads: 0 }
  const keyOf = (e: unknown) => {
    const { plugin, key } = e as { plugin: string; key: string }
    return `${plugin}:${key}`
  }
  const answer = (value: unknown) => ({ value: { content: [{ type: 'text', text: JSON.stringify(value) }], isError: false } })
  on('session.root', () => ({ value: FOLDER }))
  on('session.id', () => ({ value: 'chat-1' }))
  on('session.messages', () => ({ value: [] }))
  on('mcp.call', (_, e) => {
    const { tool } = e as { tool: string }
    if (tool !== 'board.overview') return { value: { content: [{ type: 'text', text: 'not stubbed' }], isError: true } }
    counted.reads += 1
    return new Promise(resolve => answered.push(() => resolve(answer(OVERVIEW))))
  })
  on('tool.call', () => ({ result: { ok: true }, isError: false }))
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
  // Answers every read asked so far, and the reads they lead to, until none waits.
  const releaseAll = async () => {
    for (let tries = 0; tries < WAITS; tries += 1) {
      answered.splice(0).forEach(release => release())
      await new Promise(resolve => setTimeout(resolve, WAIT_MS))
    }
  }
  return { counted, answered, releaseAll }
}

async function untilAsked(answered: unknown[]): Promise<void> {
  for (let tries = 0; tries < WAITS && answered.length === 0; tries += 1) await new Promise(resolve => setTimeout(resolve, WAIT_MS))
}

test('a cdd tool call answers while the board read it asked for is still under way', async ($, on) => {
  const { answered, releaseAll } = chatWithASlowBoard(on)

  const ran = await $.tool.call({ tool: 'mcp__plugin_cdd_cdd__queue_show', chat: 'chat-1' })

  await untilAsked(answered)
  expect(ran.result).toEqual({ ok: true })
  await releaseAll()
})

test('cdd tool calls made while the board is being read fold into one more read', async ($, on) => {
  const { counted, answered, releaseAll } = chatWithASlowBoard(on)
  await $.tool.call({ tool: 'mcp__plugin_cdd_cdd__queue_show', chat: 'chat-1' })
  await untilAsked(answered)

  for (let call = 0; call < BURST; call += 1) await $.tool.call({ tool: 'mcp__plugin_cdd_cdd__queue_show', chat: 'chat-1' })
  await releaseAll()

  expect(counted.reads).toBe(2)
})

test('a cdd tool call made during the read that folded the others starts one more read', async ($, on) => {
  const { counted, answered, releaseAll } = chatWithASlowBoard(on)
  await $.tool.call({ tool: 'mcp__plugin_cdd_cdd__queue_show', chat: 'chat-1' })
  await untilAsked(answered)
  await $.tool.call({ tool: 'mcp__plugin_cdd_cdd__queue_show', chat: 'chat-1' })
  answered.splice(0).forEach(release => release())
  await untilAsked(answered)

  await $.tool.call({ tool: 'mcp__plugin_cdd_cdd__queue_show', chat: 'chat-1' })
  await releaseAll()

  expect(counted.reads).toBe(3)
})

