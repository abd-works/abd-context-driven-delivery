// CDD's one failure line above the chat bar shows the prompt queue's failures too, with the same Fix and ✕: the queue is
// a plugin of its own and only its owner writes a value, so the queue keeps its latest failure and the board reads it.
// Fix and ✕ hide that failure through a value the board owns, the id of the queue failure it last handled.
import { expect, test } from 'claude-code/testing'

import { FIX_READ_MILLISECONDS } from './failure-client'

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

// Seed: the queue's latest failure, as the prompt queue keeps it.
const QUEUE_FAILURE = {
  id: 3,
  failure: 'The queue did not change: no MCP server plugin:cdd:cdd',
  context: 'Calling queue.clear on the cdd server, tried as cdd then plugin:cdd:cdd',
}

/** A chat whose prompt queue holds a failure: every stored value in memory, kept under its plugin's name; the cdd
 * server answers nothing, so the bar draws its problem line and the failure line above it. */
function chatWithQueueFailure(on: TestOn) {
  const stored: Record<string, { value: unknown; version: number }> = {
    'prompt-queue:failure': { value: QUEUE_FAILURE, version: 1 },
    // The person opened the failure's message from its icon, so the line shows it.
    'cdd-board:openedFailure': { value: QUEUE_FAILURE.failure, version: 1 },
  }
  const keyOf = (e: unknown) => {
    const { plugin, key } = e as { plugin: string; key: string }
    return `${plugin}:${key}`
  }
  on('session.root', () => ({ value: 'C:/work' }))
  on('session.id', () => ({ value: 'chat-1' }))
  on('mcp.call', () => ({ deny: 'no MCP server cdd' }))
  on('process.run', () => ({ value: { exitCode: 128, stdout: '', stderr: 'fatal: not a git repository' } }))
  on('clock.after', () => new Promise(() => undefined))
  on('clock.every', () => new Promise(() => undefined))
  on('state.get', (_, e) => ({ value: stored[keyOf(e)] ?? { value: undefined, version: 0 } }))
  on('state.set', (_, e) => {
    const key = keyOf(e)
    const version = (stored[key]?.version ?? 0) + 1
    stored[key] = { value: (e as { value: unknown }).value, version }
    return { value: { isSet: true, version } }
  })
  const ran: { command: string; args: string }[] = []
  on('command.run', (_, e) => {
    ran.push({ command: e.command, args: e.args })
    return {}
  })
  return { stored, ran }
}

async function textOf(ui: { find: (query: object) => Promise<{ children: unknown[] } | undefined> }): Promise<string> {
  return JSON.stringify((await ui.find({ type: 'Box', key: 'failure' }))?.children ?? null)
}

test("the chat bar's failure line shows the prompt queue's failure, with its context and Fix", async ($, on) => {
  chatWithQueueFailure(on)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await textOf(ui)).toContain(QUEUE_FAILURE.failure)
  expect(await textOf(ui)).toContain(QUEUE_FAILURE.context)
  expect(await ui.find({ type: 'Button', key: 'fix-failure' })).toBeDefined()
  await ui.unmount()
})

test("Fix on the queue's failure sends it to the debug command, and the line no longer shows it", async ($, on) => {
  const { ran } = chatWithQueueFailure(on)

  const pressed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await pressed.press({ key: 'fix-failure' })
  await pressed.unmount()
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(ran.map(run => run.command)).toEqual(['space-session-debug-session'])
  expect(ran[0]!.args).toContain(QUEUE_FAILURE.failure)
  expect(await ui.find({ type: 'Button', key: 'fix-failure' })).toBeUndefined()
  await ui.unmount()
})

test("✕ on the queue's failure hides it, leaving the queue's own value as the queue wrote it", async ($, on) => {
  const { stored } = chatWithQueueFailure(on)

  const pressed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await pressed.press({ key: 'dismiss-failure' })
  await pressed.unmount()
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await ui.find({ type: 'Button', key: 'fix-failure' })).toBeUndefined()
  expect(stored['prompt-queue:failure']!.value).toEqual(QUEUE_FAILURE)
  await ui.unmount()
})

test("a newer failure from the queue shows again after an older one was hidden", async ($, on) => {
  const { stored } = chatWithQueueFailure(on)

  const pressed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await pressed.press({ key: 'dismiss-failure' })
  await pressed.unmount()
  stored['prompt-queue:failure'] = { value: { ...QUEUE_FAILURE, id: 4, failure: 'Not sent: the chat is closed' }, version: 2 }
  stored['cdd-board:openedFailure'] = { value: 'Not sent: the chat is closed', version: 2 }
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await textOf(ui)).toContain('Not sent: the chat is closed')
  await ui.unmount()
})

// Seed: a failure the board showed itself, as a button's call that threw leaves it.
const BOARD_FAILURE = {
  failure: 'cdd increment.add_story failed: StoryMapEditRefused',
  context: 'Dropping a story on an increment in the Story UI',
}

/** A chat whose board shows its own failure; failure-fix.of answers each stage of stages in turn, the last for every
 * read after. The clock runs each read at once; with isClockHeld it ends no wait, and waits keeps each wait's length. */
function chatWithBoardFailure(on: TestOn, stages: object[], isClockHeld = false) {
  const stored: Record<string, { value: unknown; version: number }> = {
    'cdd-board:failure': { value: BOARD_FAILURE, version: 1 },
    // The person opened the failure's message from its icon, so the line shows it.
    'cdd-board:openedFailure': { value: BOARD_FAILURE.failure, version: 1 },
  }
  const keyOf = (e: unknown) => {
    const { plugin, key } = e as { plugin: string; key: string }
    return `${plugin}:${key}`
  }
  let reads = 0
  on('session.root', () => ({ value: 'C:/work' }))
  on('session.id', () => ({ value: 'chat-1' }))
  on('mcp.call', (_, e) => {
    if ((e as { tool: string }).tool !== 'failure-fix.of') return { deny: 'no MCP server cdd' }
    const stage = stages[Math.min(reads, stages.length - 1)]
    reads += 1
    return { value: { content: [{ type: 'text', text: JSON.stringify({ failure: BOARD_FAILURE.failure, ...stage }) }], isError: false } }
  })
  on('process.run', () => ({ value: { exitCode: 128, stdout: '', stderr: 'fatal: not a git repository' } }))
  const waits: number[] = []
  on('clock.after', (_, e) => {
    waits.push((e as { ms: number }).ms)
    return new Promise(resolve => {
      if (!isClockHeld) setTimeout(() => resolve({ value: undefined }), 1)
    })
  })
  on('clock.every', () => new Promise(() => undefined))
  on('state.get', (_, e) => ({ value: stored[keyOf(e)] ?? { value: undefined, version: 0 } }))
  on('state.set', (_, e) => {
    const key = keyOf(e)
    const version = (stored[key]?.version ?? 0) + 1
    stored[key] = { value: (e as { value: unknown }).value, version }
    return { value: { isSet: true, version } }
  })
  const ran: string[] = []
  on('command.run', (_, e) => {
    ran.push((e as { command: string }).command)
    return {}
  })
  return { stored, ran, waits, readCount: () => reads }
}

async function readsMade(count: () => number, atLeast: number): Promise<void> {
  for (let tries = 0; tries < 100 && count() < atLeast; tries += 1) await new Promise(resolve => setTimeout(resolve, 20))
  await new Promise(resolve => setTimeout(resolve, 50))
}

const FIXING = { state: 'fixing', root_cause: 'the whiteboard named the stories as the old map did', note: '' }
const RELOAD = { state: 'reload', root_cause: 'the whiteboard named the stories as the old map did', note: '' }

test("Fix on the board's own failure keeps it on the line, yellow, with the root cause the chat reports", async ($, on) => {
  const { readCount } = chatWithBoardFailure(on, [FIXING])

  const pressed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await pressed.press({ key: 'fix-failure' })
  await pressed.unmount()
  await readsMade(readCount, 1)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await textOf(ui)).toContain('The chat is fixing this.')
  expect(await textOf(ui)).toContain(`Root cause: ${FIXING.root_cause}`)
  expect(await textOf(ui)).toContain('#F59E0B')
  expect(await ui.find({ type: 'Button', key: 'fix-failure' })).toBeUndefined()
  await ui.unmount()
})

test("the board's own failure turns green once the chat reports it fixed, saying to reload", async ($, on) => {
  const { readCount } = chatWithBoardFailure(on, [FIXING, RELOAD])

  const pressed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await pressed.press({ key: 'fix-failure' })
  await pressed.unmount()
  await readsMade(readCount, 2)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await textOf(ui)).toContain('Fixed by the chat: reload the page to get the fix.')
  expect(await textOf(ui)).toContain('#22C55E')
  await ui.unmount()
})

test('the line stops reading the fix once the chat reports it fixed', async ($, on) => {
  const { readCount } = chatWithBoardFailure(on, [RELOAD])

  const pressed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await pressed.press({ key: 'fix-failure' })
  await pressed.unmount()
  await readsMade(readCount, 2)
  await new Promise(resolve => setTimeout(resolve, 100))

  // One read as Fix is pressed, whether a chat fixes it already, and one after the fix is sent, then no more.
  expect(readCount()).toBe(2)
})

// Card 43badf4aa4c8: the bar offered Fix on failures failure-fix.of reported fixing, with their cause, and each press
// started a whole debug turn on a failure already being fixed.
test("Fix on a failure a chat already reports fixing sends nothing to the chat, and shows it being fixed, with its cause", async ($, on) => {
  const { ran, readCount } = chatWithBoardFailure(on, [FIXING])

  const pressed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await pressed.press({ key: 'fix-failure' })
  await pressed.unmount()
  await readsMade(readCount, 1)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(ran).toEqual([])
  expect(await textOf(ui)).toContain(`Root cause: ${FIXING.root_cause}`)
  expect(await ui.find({ type: 'Button', key: 'fix-failure' })).toBeUndefined()
  await ui.unmount()
})

test('Fix on a failure whose fix a chat reported done sends it to the chat again, since it failed since', async ($, on) => {
  const { ran, readCount } = chatWithBoardFailure(on, [RELOAD])

  const pressed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await pressed.press({ key: 'fix-failure' })
  await pressed.unmount()
  await readsMade(readCount, 1)

  expect(ran).toEqual(['space-session-debug-session'])
})

test('a failure from the queue a chat reports fixing shows being fixed, with its cause and no Fix', async ($, on) => {
  const { stored, readCount } = chatWithBoardFailure(on, [FIXING])
  stored['cdd-board:failure'] = { value: null, version: 2 }
  stored['prompt-queue:failure'] = { value: { ...QUEUE_FAILURE, failure: BOARD_FAILURE.failure }, version: 1 }

  const first = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await first.unmount()
  await readsMade(readCount, 1)
  // Keeping the stage read draws the bar again, which the stored values held in memory here do not raise.
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await textOf(ui)).toContain(`Root cause: ${FIXING.root_cause}`)
  expect(await ui.find({ type: 'Button', key: 'fix-failure' })).toBeUndefined()
  await ui.unmount()
})

test("a failure from the queue the chat already reported fixed shows green, with no Fix to send it again", async ($, on) => {
  const { stored, readCount } = chatWithBoardFailure(on, [RELOAD])
  stored['cdd-board:failure'] = { value: null, version: 2 }
  stored['prompt-queue:failure'] = { value: { ...QUEUE_FAILURE, failure: BOARD_FAILURE.failure }, version: 1 }

  const first = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await first.unmount()
  await readsMade(readCount, 1)
  // Keeping the stage read draws the bar again, which the stored values held in memory here do not raise.
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await textOf(ui)).toContain('Fixed by the chat: reload the page to get the fix.')
  expect(await ui.find({ type: 'Button', key: 'fix-failure' })).toBeUndefined()
  await ui.unmount()
})

// Reported 2026-12-14: the bar asked failure-fix.of on every draw while the queue's failure showed, about 530 times a
// minute in a chat whose robots kept the bar drawing.
test("drawing the bar again and again asks the server for a queue failure's fix once, not once a draw", async ($, on) => {
  const { stored, readCount } = chatWithBoardFailure(on, [{ state: '', root_cause: '', note: '' }], true)
  stored['cdd-board:failure'] = { value: null, version: 2 }
  stored['prompt-queue:failure'] = { value: { ...QUEUE_FAILURE, failure: 'a failure drawn again and again' }, version: 1 }

  for (let draw = 0; draw < 10; draw += 1) {
    const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
    await ui.unmount()
    await new Promise(resolve => setTimeout(resolve, 10))
  }

  expect(readCount()).toBe(1)
})

test('a queue failure the chat reported fixed is asked about no more, however often the bar is drawn', async ($, on) => {
  const { stored, readCount } = chatWithBoardFailure(on, [RELOAD])
  stored['cdd-board:failure'] = { value: null, version: 2 }
  stored['prompt-queue:failure'] = { value: { ...QUEUE_FAILURE, failure: 'a failure fixed and drawn again' }, version: 1 }

  for (let draw = 0; draw < 10; draw += 1) {
    const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
    await ui.unmount()
    await new Promise(resolve => setTimeout(resolve, 10))
  }

  expect(readCount()).toBe(1)
})

test('a failure shown again while its fix is followed starts no second round of reads', async ($, on) => {
  const { stored, waits } = chatWithBoardFailure(on, [FIXING], true)
  const shownAgain = { value: { ...BOARD_FAILURE, failure: 'a failure shown again' }, version: 5 }

  for (let shown = 0; shown < 3; shown += 1) {
    stored['cdd-board:failure'] = shownAgain
    stored['cdd-board:openedFailure'] = { value: 'a failure shown again', version: 5 }
    const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
    await ui.press({ key: 'fix-failure' })
    await ui.unmount()
    await new Promise(resolve => setTimeout(resolve, 20))
  }

  expect(waits.filter(ms => ms === FIX_READ_MILLISECONDS)).toEqual([FIX_READ_MILLISECONDS])
})
