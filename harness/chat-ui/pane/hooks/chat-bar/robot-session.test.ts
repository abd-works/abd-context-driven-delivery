// (S) Person --> Open Session For Robot
// The queue band asks the chat bar for a robot's session: the + on a robot's line opens the chat bar's own session list
// for that robot, and what is picked, named or started there goes through ticket.activate as Open Session does, then
// becomes the robot's session through bot.open_session, with no chat started. Switching session per robot on opens the
// close dialog's own choices for every robot's session, and confirming them switches it on with what was chosen.
// The band's side, its + and its switch writing the ask, is tested in tools/prompt_queue/hooks/register.test.tsx; the
// domain in story_tests/queue-prompts-for-later/share-queue-among-robots/open-session-for-robot.
// Scenarios: story_tests/queue-prompts-for-later/share-queue-among-robots/open-session-for-robot/open_session_for_robot_story.test.md
import { expect, test } from 'claude-code/testing'

const bandOf = () => ({
  plugin: 'cdd-board',
  component: 'AbovePrompt',
  requestId: 'above-prompt',
  props: { hasSurvey: false, isCollapsed: false, isWorking: false, maxRows: 40, bodyColumns: 160, scroll: { offset: 0, bodyRows: 40 }, view: {} },
}) as const

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]
type Engine = Parameters<Parameters<typeof test>[1]>[0]
type Called = { tool: string; args: Record<string, unknown> }

// Seed: the repository's own folder, whose chat leads the robots on main.
const FOLDER = 'C:/work/shop'

// Seed: main, the session the lead chat works on, as board.overview sends it in active.
const MAIN = {
  title: 'main', last_activity: '', name: 'main', is_main: true, text: '', tags: [], children: [], is_pulled_out: false, is_stacked: false,
  session: { name: 'main', session_file: `${FOLDER}/.sessions/main/session.json`, title: 'main', repo_name: 'shop', branch: 'main', is_repository: true, root: FOLDER, scope: '', parent: '', workpath: '', practices: { every: [] }, handoff: '' },
  progress: [], column: { name: 'Discovery' }, is_closed: false, is_active: true, is_open: true, parent_choices: [], drop_targets: [], is_done: false,
  next: null, agent_context: '', worktree: '', new_chat_link: '', session_path: '', working_chat: null, stage_work: [], next_place: null, previous_place: null, dropped_work: [],
}

// Seed: the open ticket Checkout Flow and the Backlog item Payment Retry, as board.overview sends them.
const OVERVIEW = {
  project: 'shop', is_clone: true, folder: FOLDER, practices: [], fidelities: [],
  columns: [
    { name: 'Backlog', kind: 'backlog', items: [{ title: 'Payment retry', children: [] }], tickets: [] },
    { name: 'Discovery', kind: 'stage', items: [], tickets: [{ name: 'main' }, { name: 'checkout-flow', stage: 'Discovery', is_main: false }] },
  ],
  active: MAIN,
}

// Seed: the ticket ticket.activate opens, in its own worktree on its own branch, with its session.json.
function openedTicket(name: string) {
  return { ...MAIN, name, title: name, is_main: false, is_active: false, worktree: `C:/work/shop-${name}`, session_path: `C:/work/shop-${name}/.sessions/${name}/session.json`, new_chat_link: `claude://new?folder=shop-${name}` }
}

// Seed: the close choices the band asks with, as queue.close_choices_of_robots answers them before session per robot
// was ever on: every step, delete worktree alone chosen.
const ROBOT_CLOSE_CHOICES = { choices: ['handoff', 'commit', 'push', 'merge', 'delete_branch', 'delete_worktree'], chosen: ['delete_worktree'] }

/** The lead chat on main; each cdd tool called is kept with its arguments, and each toast shown. */
function leadChat(on: TestOn) {
  const called: Called[] = []
  const toasts: string[] = []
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
    const { tool, args } = e as { tool: string; args: Record<string, unknown> }
    called.push({ tool, args })
    if (tool === 'board.overview') return answer(OVERVIEW)
    if (tool === 'ticket.create') return answer(openedTicket(String(args.title).toLowerCase().replace(/ /g, '-')))
    if (tool === 'backlog-item.start') return answer(openedTicket(String(args.backlog_item).toLowerCase().replace(/ /g, '-')))
    if (tool === 'ticket.activate') return answer(openedTicket(String(args.ticket)))
    if (tool === 'bot.open_session' || tool === 'queue.switch_session_per_robot_on') return answer({ ok: true })
    if (tool === 'chat.every') return answer([])
    return { value: { content: [{ type: 'text', text: 'not stubbed' }], isError: true } }
  })
  on('process.run', () => ({ value: { exitCode: 0, stdout: '', stderr: '' } }))
  on('tool.list', () => ({ value: [] }))
  on('command.list', () => ({ value: [] }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.toast', (_, e) => {
    toasts.push((e as { text: string }).text)
    return { value: undefined }
  })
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
  return { called, toasts, stored }
}

const FINISHED_TURN = { answer: 'Done.', durationMs: 1, isAborted: false, turnId: 't1', reason: 'answer' } as const
const WAIT_MS = 20
const WAITS = 25

const settled = () => new Promise(resolve => setTimeout(resolve, WAIT_MS))

// The board read after a turn, which the bar does without holding the turn up.
async function boardRead($: Engine, called: Called[]): Promise<void> {
  const reads = () => called.filter(call => call.tool === 'board.overview').length
  const before = reads()
  await $.turn.complete(FINISHED_TURN)
  for (let tries = 0; tries < WAITS && reads() === before; tries += 1) await settled()
  await settled()
}

// The band's ask, as the prompt-queue plugin keeps it: kind 'session' for robot from the + on its line, or
// 'close-choices', with the close choices queue.close_choices_of_robots answered, from switching session per robot on.
type Stored = ReturnType<typeof leadChat>['stored']
async function bandAsked($: Engine, stored: Stored, robot: string, kind: 'session' | 'close-choices', id = 1) {
  const closeChoices = kind === 'close-choices' ? ROBOT_CLOSE_CHOICES : { choices: [], chosen: [] }
  stored['prompt-queue:robotSessionAsk'] = { value: { id, robot, kind, ...closeChoices }, version: id }
  return $.ui.mount({ ...bandOf(), surface: 'desktop' })
}

type Mounted = Awaited<ReturnType<typeof bandAsked>>

async function pressedAndDrawn($: Engine, ui: Mounted, key: string): Promise<Mounted> {
  await ui.press({ key })
  await ui.unmount()
  return $.ui.mount({ ...bandOf(), surface: 'desktop' })
}

// What each call named, without the chat's own fields every cdd call carries.
const namedIn = ({ chat_folder: _folder, conversation_id: _chat, ...named }: Record<string, unknown>) => named
// The session and queue tools called, in order, without the bar's own reads of the board, health and version.
const SESSION_TOOLS = /^(ticket\.(create|activate)|backlog-item\.start|bot\.|queue\.)/
const toolsOf = (called: Called[]) => called.map(call => call.tool).filter(tool => SESSION_TOOLS.test(tool))
const callOf = (called: Called[], tool: string) => namedIn(called.find(call => call.tool === tool)?.args ?? {})
const isShown = async (ui: Mounted, type: 'Button' | 'Text' | 'Input', props: Record<string, string>) => Boolean(await ui.find({ type, ...props }))

// The + on a robot's line opens the chat bar's own session list

test("the band's ask for Bolt opens the session list headed by Bolt's name", async ($, on) => {
  const { called, stored } = leadChat(on)
  await boardRead($, called)

  const ui = await bandAsked($, stored, 'Bolt', 'session')

  expect(await isShown(ui, 'Text', { text: 'Session for Bolt' })).toBe(true)
  await ui.unmount()
})

test("Bolt's session list offers the open tickets, the new session's name with its folder button, and the Backlog", async ($, on) => {
  const { called, stored } = leadChat(on)
  await boardRead($, called)

  const ui = await bandAsked($, stored, 'Bolt', 'session')

  expect([
    await isShown(ui, 'Button', { key: 'session-checkout-flow' }),
    await isShown(ui, 'Input', { key: 'new-session' }),
    await isShown(ui, 'Button', { key: 'new-session-folder' }),
    await isShown(ui, 'Button', { key: 'session-backlog-toggle' }),
  ]).toEqual([true, true, true, true])
  await ui.unmount()
})

// What is picked, named or started there becomes Bolt's session

test("picking an open ticket in Bolt's list opens it and makes it Bolt's session, starting no chat", async ($, on) => {
  const { called, stored } = leadChat(on)
  await boardRead($, called)

  await pressedAndDrawn($, await bandAsked($, stored, 'Bolt', 'session'), 'session-checkout-flow')

  expect(toolsOf(called)).toEqual(['ticket.activate', 'bot.open_session'])
})

test("Bolt's session is the opened ticket's session.json", async ($, on) => {
  const { called, stored } = leadChat(on)
  await boardRead($, called)

  await pressedAndDrawn($, await bandAsked($, stored, 'Bolt', 'session'), 'session-checkout-flow')

  expect(callOf(called, 'bot.open_session')).toEqual({ chat: 'chat-1', bot: 'Bolt', session_file: 'C:/work/shop-checkout-flow/.sessions/checkout-flow/session.json' })
})

test("a new session named in Bolt's list is created, opened and made Bolt's session", async ($, on) => {
  const { called, stored } = leadChat(on)
  await boardRead($, called)
  const ui = await bandAsked($, stored, 'Bolt', 'session')

  await $.ui.input({ plugin: 'cdd-board', key: 'new-session', text: 'Refund flow' })

  expect(toolsOf(called)).toEqual(['ticket.create', 'ticket.activate', 'bot.open_session'])
  await ui.unmount()
})

test("the new session named in Bolt's list is opened as created and becomes Bolt's session by its session.json", async ($, on) => {
  const { called, stored } = leadChat(on)
  await boardRead($, called)
  const ui = await bandAsked($, stored, 'Bolt', 'session')

  await $.ui.input({ plugin: 'cdd-board', key: 'new-session', text: 'Refund flow' })

  expect([callOf(called, 'ticket.activate').ticket, callOf(called, 'bot.open_session')]).toEqual(['refund-flow', { chat: 'chat-1', bot: 'Bolt', session_file: 'C:/work/shop-refund-flow/.sessions/refund-flow/session.json' }])
  await ui.unmount()
})

test("a Backlog item started in Bolt's list is started, opened and made Bolt's session", async ($, on) => {
  const { called, stored } = leadChat(on)
  await boardRead($, called)
  const backlog = await pressedAndDrawn($, await bandAsked($, stored, 'Bolt', 'session'), 'session-backlog-toggle')

  await pressedAndDrawn($, backlog, 'session-backlog-start-Payment retry')

  expect(toolsOf(called)).toEqual(['backlog-item.start', 'ticket.activate', 'bot.open_session'])
})

test("the chat's own session list, opened after Bolt's, opens tickets for the chat again", async ($, on) => {
  const { called, stored } = leadChat(on)
  await boardRead($, called)
  const closed = await pressedAndDrawn($, await bandAsked($, stored, 'Bolt', 'session'), 'session-list-button')
  const own = await pressedAndDrawn($, closed, 'session-list-button')

  await pressedAndDrawn($, own, 'session-checkout-flow')

  expect(toolsOf(called)).toEqual(['ticket.activate'])
})

// Switching session per robot on asks for the close dialog's choices

test('switching session per robot on opens the close choices with delete worktree alone chosen', async ($, on) => {
  const { called, stored } = leadChat(on)
  await boardRead($, called)

  const ui = await bandAsked($, stored, '', 'close-choices')

  expect([
    (await ui.find({ type: 'Button', key: 'robot-close-delete_worktree' }))?.props.label,
    (await ui.find({ type: 'Button', key: 'robot-close-commit' }))?.props.label,
  ]).toEqual(['☑ delete worktree', '☐ commit'])
  await ui.unmount()
})

test('confirming the close choices switches session per robot on, closing with what was chosen', async ($, on) => {
  const { called, stored } = leadChat(on)
  await boardRead($, called)
  const withCommit = await pressedAndDrawn($, await bandAsked($, stored, '', 'close-choices'), 'robot-close-commit')

  await pressedAndDrawn($, withCommit, 'robot-close-confirm')

  expect(callOf(called, 'queue.switch_session_per_robot_on')).toEqual({ chat: 'chat-1', close_choices: ['commit', 'delete_worktree'] })
})

test('cancelling the close choices leaves session per robot off', async ($, on) => {
  const { called, stored } = leadChat(on)
  await boardRead($, called)

  const ui = await pressedAndDrawn($, await bandAsked($, stored, '', 'close-choices'), 'robot-close-cancel')

  expect([toolsOf(called), await isShown(ui, 'Button', { key: 'robot-close-confirm' })]).toEqual([[], false])
  await ui.unmount()
})
