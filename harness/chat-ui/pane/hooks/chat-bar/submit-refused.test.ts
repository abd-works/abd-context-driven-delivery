// (S) Claude Code --> Take A Board Message
// A message the board sends a chat, such as a comment on a ticket, arrives as the person's own prompt. After the person
// stops a turn, Claude Code refuses a prompt a plugin submits until they type something. The message then waits in the
// prompt box for the person to send, as a refused slash command already does, so it is never lost and never shown failed.
import { expect, test } from 'claude-code/testing'

// Seed: the folder the chat works in.
const FOLDER = 'C:/work/shop'
// Seed: a comment the board sent this chat on a ticket (chat bar, 2026-12-02).
const COMMENT = 'Comment on ticket group-members-by-concept-in-the-knowledge-graph: create the fixing session for this'
// Seed: why Claude Code dropped it (chat bar, 2026-12-02).
const STOPPED = 'the session was stopped and nobody has sent input since'
// The check-in's period, in milliseconds.
const CHECK_IN_MS = 1000

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]
type Confirmed = { message: string; is_shown: boolean; reason: string }

/** A chat in FOLDER whose first check-in takes one board message, a submit of COMMENT, which Claude Code drops as
 * STOPPED. Answers what the prompt box was filled with, and what the bar confirmed to the board. */
function stoppedChatSentAComment(on: TestOn) {
  const filled: string[] = []
  const confirmed: Confirmed[] = []
  const stored: Record<string, { value: unknown; version: number }> = {}
  let checkIns = 0
  const keyOf = (e: unknown) => {
    const { plugin, key } = e as { plugin: string; key: string }
    return `${plugin}:${key}`
  }
  const reply = (value: unknown) => ({ value: { content: [{ type: 'text', text: JSON.stringify(value) }], isError: false } })
  on('session.root', () => ({ value: FOLDER }))
  on('session.id', () => ({ value: 'chat-1' }))
  on('session.messages', () => ({ value: [] }))
  on('session.start', (_, e) => ({ cwd: (e as { cwd: string }).cwd }))
  on('command.register', () => ({ value: undefined }))
  on('mcp.call', (_, e) => {
    const { tool, args } = e as { tool: string; args: Record<string, unknown> }
    if (tool === 'chat.check_in') {
      checkIns += 1
      return reply(checkIns === 1 ? [{ message: 'm1', kind: 'submit', text: COMMENT }] : [])
    }
    if (tool === 'chat.confirm') {
      confirmed.push(args as unknown as Confirmed)
      return reply({})
    }
    return { value: { content: [{ type: 'text', text: 'not stubbed' }], isError: true } }
  })
  on('prompt.submit', () => ({ drop: STOPPED }))
  on('prompt.fill', (_, e) => {
    filled.push((e as { text: string }).text)
    return { isFilled: true }
  })
  on('tool.list', () => ({ value: [] }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.invalidate', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('clock.after', () => new Promise(() => undefined))
  on('clock.sleep', () => ({ value: undefined }))
  on('clock.every', (_, e) => {
    if ((e as { ms: number }).ms !== CHECK_IN_MS || checkIns >= 3) return new Promise(() => undefined)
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
  on('process.run', () => ({ value: { exitCode: 128, stdout: '', stderr: 'fatal: not a git repository' } }))
  return { filled, confirmed }
}

const start = ($: { session: { start: (e: object) => Promise<unknown> } }) => $.session.start({ cwd: FOLDER, surface: 'desktop', isInteractive: true })

const WAIT_MS = 20
const WAITS = 100

// The check-in runs on the clock after the chat has started, so a test waits until the bar has confirmed the message.
async function confirmedOnce(confirmed: Confirmed[]): Promise<void> {
  for (let tries = 0; tries < WAITS && confirmed.length === 0; tries += 1) await new Promise(resolve => setTimeout(resolve, WAIT_MS))
}

test('a board message Claude Code drops after a stop waits in the prompt box for the person to send', async ($, on) => {
  const { filled, confirmed } = stoppedChatSentAComment(on)

  await start($)
  await confirmedOnce(confirmed)

  expect(filled).toEqual([COMMENT])
})

test('a board message Claude Code drops after a stop is confirmed to the board as shown, not failed', async ($, on) => {
  const { confirmed } = stoppedChatSentAComment(on)

  await start($)
  await confirmedOnce(confirmed)

  expect(confirmed.map(one => [one.message, one.is_shown])).toEqual([['m1', true]])
})
