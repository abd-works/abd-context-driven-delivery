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
  on('state.set', (_, e) => {
    const { key, value } = e as { key: string; value: unknown }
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
  return { reads, calls, release }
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

/** How long a press on the band may take, from the press to the band drawn again, as the person asked: "the UI needs to be
 * right away". The desktop's own share is in ~/.cdd/queue-band-perf.log; this holds the band's share to it. */
const PRESS_BUDGET_MS = 100

for (const key of ['card-title-c3', 'steps-c3', 'card-decision-c3-7-fold', 'outstanding-decisions-fold'] as const) {
  test(`a press on ${key} draws the long queue again within ${PRESS_BUDGET_MS} ms`, async ($, on) => {
    const seeded = seedLongQueue(on)
    const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
    const startedAt = Date.now()
    await ui.press({ key })
    await ui.find({ type: 'Box', key: 'prompt-queue' })
    const took = Date.now() - startedAt
    await ui.unmount()
    await seeded.release()

    expect(took).toBeLessThan(PRESS_BUDGET_MS)
  })
}
