import { expect, test } from 'claude-code/testing'

// Card 464bc569a503: a press on the band took seconds on a long queue, since each press waited on the cdd server, read
// the whole queue again and drew the band three times, and every draw read the whole queue a dozen times.

const BAND = {
  plugin: 'prompt-queue',
  component: 'AbovePrompt',
  requestId: 'above-prompt',
  props: { hasSurvey: false, isCollapsed: false, isWorking: false, maxRows: 24, bodyColumns: 80, scroll: { offset: 0, bodyRows: 24 }, view: {} },
} as const

const CHAT = 'chat-1'

/** A queue the size of a long day's: 19 cards, each with its text and seven steps, the last a review waiting on the
 * person, about 80 KB as the cdd server answers it. */
function longQueue() {
  const words = (count: number) => `${Array.from({ length: count }, (_, at) => `word${at}`).join(' ')}.`
  const prompts = Array.from({ length: 19 }, (_, place) => ({
    id: `c${place}`,
    title: `Card ${place}`,
    text: `Whole text of card ${place}. ${words(70)}`,
    is_open: false,
    robot: '',
    steps: Array.from({ length: 7 }, (_, step) => ({ text: `${step === 6 ? '[human review] ' : ''}${words(60)}`, state: step < 3 ? 'done' : 'pending' })),
    is_waiting: true,
    step_pointer: 3,
    human_steps: [7],
  }))
  const waiting_decisions = prompts.map(prompt => ({ item: prompt.id, step: 7, question: prompt.steps[6]!.text, title: `Look at ${prompt.id}?`, is_open: false }))
  return { chat: CHAT, prompts, is_on: true, is_sub_agent_mode: false, themes: {}, kinds: {}, done_left_out: 0, waiting_decisions, robots_asking: {} }
}

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]

/** The long queue as the band last stored it, its band open; the cdd server's calls are recorded and held unanswered
 * until release is called, as a server that answers slowly. */
function seedLongQueue(on: TestOn) {
  on('session.id', () => ({ value: CHAT }))
  on('session.root', () => ({ value: 'C:/work' }))
  const stored: Record<string, { value: unknown; version: number }> = {
    queue: { value: longQueue(), version: 1 },
    isExpanded: { value: true, version: 1 },
    answeringServer: { value: 'cdd', version: 1 },
  }
  const reads: string[] = []
  on('state.get', (_, e) => {
    const key = (e as { key: string }).key
    reads.push(key)
    return { value: stored[key] ?? { value: undefined, version: 0 } }
  })
  const writes: string[] = []
  on('state.set', (_, e) => {
    const { key, value } = e as { key: string; value: unknown }
    writes.push(key)
    const version = (stored[key]?.version ?? 0) + 1
    stored[key] = { value, version }
    return { value: { isSet: true, version } }
  })
  const calls: string[] = []
  const held: (() => void)[] = []
  on('mcp.call', async (_, e) => {
    const { tool } = e as { tool: string }
    calls.push(tool)
    await new Promise<void>(resolve => held.push(resolve))
    return { value: { content: [{ type: 'text', text: JSON.stringify(tool === 'queue.show_whole' ? stored.queue!.value : { ok: true }) }], isError: false } }
  })
  const release = async () => {
    while (held.length > 0) held.shift()!()
    for (let turn = 0; turn < 1000; turn++) await Promise.resolve()
  }
  return { reads, writes, calls, release, stored }
}

test('a draw of a long queue reads the queue once', async ($, on) => {
  const seeded = seedLongQueue(on)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.unmount()

  expect(seeded.reads.filter(key => key === 'queue').length).toEqual(1)
})

test("a press on a card's title opens it before the cdd server answers, and reads no whole queue after", async ($, on) => {
  const seeded = seedLongQueue(on)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'card-title-c3' })
  await ui.unmount()
  const drawn = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const isOpenBeforeAnswer = Boolean(await drawn.find({ type: 'Text', text: 'Whole text of card 3' }))
  await drawn.unmount()
  await seeded.release()
  await seeded.release()

  expect([isOpenBeforeAnswer, seeded.calls]).toEqual([true, ['item.set_open']])
})

test("presses on a card's title while its save is under way send only the last, once the first answers", async ($, on) => {
  const seeded = seedLongQueue(on)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  for (let press = 0; press < 3; press++) await ui.press({ key: 'card-title-c3' })
  await seeded.release()
  await seeded.release()
  await ui.unmount()

  expect(seeded.calls).toEqual(['item.set_open', 'item.set_open'])
})

test("a press on a decision's title opens it before the cdd server answers, and reads no whole queue after", async ($, on) => {
  const seeded = seedLongQueue(on)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'card-decision-c3-7-fold' })
  await ui.unmount()
  const drawn = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const isOpenBeforeAnswer = Boolean(await drawn.find({ type: 'Text', text: 'Type your answer' }))
  await drawn.unmount()
  await seeded.release()
  await seeded.release()

  expect([isOpenBeforeAnswer, seeded.calls]).toEqual([true, ['item.set_decision_open']])
})

// Review of 464bc569a503, problem 5: the band was drawn again 5 to 11 times a second on the desktop, each draw a full
// layout there, while each press took milliseconds in the test kit. The engine draws the band again for each write of a
// value the draw read, so the writes are what to count: about one for a press, and none for a robot check that changed
// nothing.

/** The values a draw of the long queue reads, each of whose writes draws the band again. */
async function drawnValues($: Parameters<Parameters<typeof test>[1]>[0], seeded: ReturnType<typeof seedLongQueue>) {
  seeded.reads.length = 0
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const drawn = new Set(seeded.reads)
  return { ui, drawn }
}

for (const key of ['card-title-c3', 'steps-c3', 'card-decision-c3-7-fold', 'outstanding-decisions-fold'] as const) {
  test(`a press on ${key} draws the band again once, before the cdd server answers`, async ($, on) => {
    const seeded = seedLongQueue(on)
    const { ui, drawn } = await drawnValues($, seeded)
    seeded.writes.length = 0
    await ui.press({ key })
    const redraws = seeded.writes.filter(written => drawn.has(written)).length
    await ui.unmount()
    await seeded.release()

    expect(redraws).toBe(1)
  })
}

// Review of 36afeab51f4f, problem 4: the press was noted only once its handler returned, so a press waiting on the cdd
// server longer than a click was not matched with its click's focus move, and the ring stayed on the title.
test('a click whose press waits on the cdd server leaves the focus ring on no element', async ($, on) => {
  const seeded = seedLongQueue(on)
  const waits: (() => void)[] = []
  on('clock.after', () => new Promise<{ value: undefined }>(resolve => waits.push(() => resolve({ value: undefined }))))
  const moved: string[] = []
  on('ui.focus', (_, e) => {
    moved.push((e as { element?: string }).element ?? '')
    return {}
  })
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await $.ui.focus({ component: 'AbovePrompt', requestId: BAND.requestId, element: 'card-title-c3', origin: { kind: 'person' } } as never)
  const pressing = ui.press({ key: 'card-title-c3' })
  for (let turn = 0; turn < 1000; turn++) await Promise.resolve()
  while (waits.length > 0) waits.shift()!()
  for (let turn = 0; turn < 1000; turn++) await Promise.resolve()
  const ringOn = (seeded.stored.ringMoves?.value as { ringOn?: string } | undefined)?.ringOn
  await seeded.release()
  await pressing
  await ui.unmount()

  expect({ moved, ringOn }).toEqual({ moved: [], ringOn: undefined })
})

test('a check of the robots at work that finds them as they were draws nothing again', async ($, on) => {
  const seeded = seedLongQueue(on)
  seeded.stored.agentsAtWork = { value: [{ id: 's1', description: 'Bolt: card c3' }], version: 1 }
  const asked: string[] = []
  on('agent.list', () => {
    asked.push('agent.list')
    return { value: [{ id: 's1', status: 'running', description: 'Bolt: card c3', type: 'strategic-robot', cwd: 'C:/work' }] } as never
  })
  const waits: (() => void)[] = []
  on('clock.after', () => new Promise<{ value: undefined }>(resolve => waits.push(() => resolve({ value: undefined }))))
  on('command.register', () => ({ value: undefined }) as never)
  on('session.start', (_, e) => ({ cwd: (e as { cwd: string }).cwd }))
  on('fs.exists', () => ({ value: false }))
  on('process.run', (() => ({ value: { exitCode: 0, stdout: '', stderr: '' } })) as never)
  const { ui, drawn } = await drawnValues($, seeded)
  seeded.writes.length = 0
  let isStarted = false
  const starting = $.session.start({ cwd: 'C:/work', surface: 'desktop', isInteractive: true }).then(() => {
    isStarted = true
  })
  // The cdd server's answers are held until released: the chat's start asks it several things in turn.
  for (let answer = 0; answer < 50 && !isStarted; answer++) await seeded.release()
  await starting
  const redraws = seeded.writes.filter(written => drawn.has(written) && written !== 'queue')
  await ui.unmount()

  // The check did run: it asked the engine once, and found the robots as they were.
  expect([asked, redraws]).toEqual([['agent.list'], []])
})
