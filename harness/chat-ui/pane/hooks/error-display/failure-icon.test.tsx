// A failure the chat bar holds shows as one icon on the line, coloured as it stands: red while nobody sent it to be
// fixed, yellow while the chat reports it fixing, green once the chat reports it fixed. Hovering the icon shows the
// failure's words; pressing it opens the failure's message above the line, with its context, Fix and ✕, and pressing it
// again closes it. The signatures are the scenarios of Show Failure Icon In Status Row and Open Failure From Its Icon.
import { expect, test } from 'claude-code/testing'

const BAND = {
  plugin: 'cdd-board',
  component: 'AbovePrompt',
  requestId: 'above-prompt',
  props: {
    hasSurvey: false,
    isCollapsed: false,
    isWorking: false,
    maxRows: 24,
    bodyColumns: 80,
    scroll: { offset: 0, bodyRows: 24 },
    view: {},
  },
} as const

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]

const RED = '#EF4444'
const YELLOW = '#F59E0B'
const GREEN = '#22C55E'

// Seed: the failure the chat bar holds, as a press whose call failed leaves it.
const STORY_UI_FAILURE = {
  failure: 'The Story UI did not open',
  context: 'Pressing the Story UI on the health panel',
}

type Answer = () => unknown

/** A chat whose chat bar holds failure, or none when failure is null: every stored value in memory, kept under its
 * plugin's name; the cdd server answers nothing. The clock never lets a wait end and every command runs, unless the
 * test answers them itself. */
function chatHolding(on: TestOn, failure: object | null, answers: { clockAfter?: Answer; commandRun?: Answer } = {}) {
  const stored: Record<string, { value: unknown; version: number }> = {
    'cdd-board:failure': { value: failure, version: 1 },
  }
  const keyOf = (e: unknown) => {
    const { plugin, key } = e as { plugin: string; key: string }
    return `${plugin}:${key}`
  }
  on('session.root', () => ({ value: 'C:/work' }))
  on('session.id', () => ({ value: 'chat-1' }))
  on('mcp.call', () => ({ deny: 'no MCP server cdd' }))
  on('process.run', () => ({ value: { exitCode: 128, stdout: '', stderr: 'fatal: not a git repository' } }))
  on('clock.after', answers.clockAfter ?? (() => new Promise(() => undefined)))
  on('clock.every', () => new Promise(() => undefined))
  on('state.get', (_, e) => ({ value: stored[keyOf(e)] ?? { value: undefined, version: 0 } }))
  on('state.set', (_, e) => {
    const key = keyOf(e)
    const version = (stored[key]?.version ?? 0) + 1
    stored[key] = { value: (e as { value: unknown }).value, version }
    return { value: { isSet: true, version } }
  })
  on('command.run', answers.commandRun ?? (() => ({})))
  return { stored }
}

type Ui = { find: (query: object) => Promise<{ children: unknown[] } | undefined> }

async function iconOf(ui: Ui): Promise<string> {
  return JSON.stringify((await ui.find({ type: 'Box', key: 'failure-icon-mark' }))?.children ?? null)
}

async function messageOf(ui: Ui): Promise<string> {
  return JSON.stringify((await ui.find({ type: 'Box', key: 'failure' }))?.children ?? null)
}

test('Show a failure nobody sent to be fixed as a red icon', async ($, on) => {
  chatHolding(on, STORY_UI_FAILURE)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await iconOf(ui)).toContain(RED)
  expect(await ui.find({ type: 'Box', key: 'failure' })).toBeUndefined()
  await ui.unmount()
})

test('Show a failure the chat is fixing as a yellow icon', async ($, on) => {
  chatHolding(on, { ...STORY_UI_FAILURE, fix: { state: 'fixing', root_cause: '', note: '' } })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await iconOf(ui)).toContain(YELLOW)
  await ui.unmount()
})

test('Show a failure the chat fixed as a green icon', async ($, on) => {
  chatHolding(on, { ...STORY_UI_FAILURE, fix: { state: 'reload', root_cause: '', note: '' } })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await iconOf(ui)).toContain(GREEN)
  await ui.unmount()
})

test('Show no failure icon while the chat bar holds no failure', async ($, on) => {
  chatHolding(on, null)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await ui.find({ type: 'Box', key: 'failure-icon-mark' })).toBeUndefined()
  await ui.unmount()
})

test("Show the failure's words when hovering its icon", async ($, on) => {
  chatHolding(on, STORY_UI_FAILURE)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(JSON.stringify((await ui.find({ type: 'Box', key: 'failure-icon-part' }))?.children ?? null)).toContain(STORY_UI_FAILURE.failure)
  await ui.unmount()
})

test("Open the failure's message from its icon", async ($, on) => {
  chatHolding(on, STORY_UI_FAILURE)

  const pressed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await pressed.press({ key: 'failure-icon' })
  await pressed.unmount()
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await messageOf(ui)).toContain(STORY_UI_FAILURE.failure)
  expect(await messageOf(ui)).toContain(STORY_UI_FAILURE.context)
  expect(await ui.find({ type: 'Button', key: 'fix-failure' })).toBeDefined()
  await ui.unmount()
})

test("Close the failure's message from its icon", async ($, on) => {
  chatHolding(on, STORY_UI_FAILURE)

  const opened = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await opened.press({ key: 'failure-icon' })
  await opened.unmount()
  const closed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await closed.press({ key: 'failure-icon' })
  await closed.unmount()
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await ui.find({ type: 'Box', key: 'failure' })).toBeUndefined()
  expect(await iconOf(ui)).toContain(RED)
  await ui.unmount()
})

test("A newer failure shows closed, as its icon alone, after an older one was opened", async ($, on) => {
  const { stored } = chatHolding(on, STORY_UI_FAILURE)

  const opened = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await opened.press({ key: 'failure-icon' })
  await opened.unmount()
  stored['cdd-board:failure'] = { value: { failure: 'The board did not load', context: 'Reading the board' }, version: 2 }
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await ui.find({ type: 'Box', key: 'failure' })).toBeUndefined()
  expect(await iconOf(ui)).toContain(RED)
  await ui.unmount()
})

/** A chat whose chat bar holds failure, opened from its icon, where the prompt the Fix press sends is refused, so the
 * press brings a new failure of its own, and where each wait the mod asks of the clock is held until the test lets
 * the time pass. */
function chatWhereFixIsRefused(on: TestOn, failure: { failure: string; context: string }) {
  const waiting: (() => void)[] = []
  const { stored } = chatHolding(on, failure, {
    clockAfter: () => new Promise(resolve => waiting.push(() => resolve({ value: undefined }))),
    commandRun: () => {
      throw new Error('the chat is closed')
    },
  })
  stored['cdd-board:openedFailure'] = { value: failure.failure, version: 1 }
  // Lets every wait end, and each wait it starts, until the mod asks the clock for no more.
  const timePasses = async () => {
    for (let rounds = 0; rounds < 20 && waiting.length; rounds += 1) {
      waiting.splice(0).forEach(fire => fire())
      await new Promise(resolve => setTimeout(resolve, 20))
    }
  }
  return { stored, timePasses }
}

test('A new failure makes its icon pulse briefly', async ($, on) => {
  chatWhereFixIsRefused(on, STORY_UI_FAILURE)

  const pressed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await pressed.press({ key: 'fix-failure' })
  await pressed.unmount()
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(JSON.stringify((await ui.find({ type: 'Box', key: 'failure-icon-part' }))?.children ?? null)).toContain('The fix did not reach the chat')
  expect(await ui.find({ type: 'Box', key: 'failure-icon-pulse' })).toBeDefined()
  await ui.unmount()
})

test("A new failure's icon stops pulsing after a short time", async ($, on) => {
  const { timePasses } = chatWhereFixIsRefused(on, STORY_UI_FAILURE)

  const pressed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await pressed.press({ key: 'fix-failure' })
  await pressed.unmount()
  await timePasses()
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await ui.find({ type: 'Box', key: 'failure-icon-pulse' })).toBeUndefined()
  expect(await iconOf(ui)).toContain(RED)
  await ui.unmount()
})

test('A failure already held when the chat bar draws shows its icon without a pulse', async ($, on) => {
  chatHolding(on, STORY_UI_FAILURE)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await ui.find({ type: 'Box', key: 'failure-icon-pulse' })).toBeUndefined()
  await ui.unmount()
})

test("Open a new failure's message from its icon while it pulses", async ($, on) => {
  chatWhereFixIsRefused(on, STORY_UI_FAILURE)

  const pressed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await pressed.press({ key: 'fix-failure' })
  await pressed.unmount()
  const pulsing = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await pulsing.press({ key: 'failure-icon' })
  await pulsing.unmount()
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await messageOf(ui)).toContain('The fix did not reach the chat')
  await ui.unmount()
})
