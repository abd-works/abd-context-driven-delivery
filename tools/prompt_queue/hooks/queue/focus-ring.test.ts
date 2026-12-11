import { expect, test } from 'claude-code/testing'
import type { EngineInterface, UiFocusInput, UiFocusResult } from 'claude-code'
import { BAND_RINGS, BUTTON_HELD_MS, drawsKey, personMovedRing, ringDrawn, ringMovedTo } from './focus-ring'

/**
 * The band's own move of the focus ring after the first Tab, which the test kit cannot show: it has no implementation for
 * a plugin's own $.ui.focus, and its clocks give no way to see a wait cancelled. So the ring is driven here through its
 * hooks' functions, with the engine faked at its edge: a clock whose cancel takes the wait off, a $.ui.invalidate that
 * records each draw the band asks for, and a $.ui.focus that records each move the band asks for, or refuses it.
 */

/** A wait the band asked of the clock, until it is cancelled or comes due. */
type Wait = { dueAt: number; run: () => void; isCancelled: boolean }

/** The engine at the band's edge: its clock and its focus moves. */
function fakeEngine(refusesFocus = false) {
  let now = 0
  const waits: Wait[] = []
  const focused: string[] = []
  const invalidated: string[] = []
  // Each refusal the fake engine answered, and whether the band took it, by catching it, so none goes unhandled.
  const refusals: { key: string; isHandled: boolean }[] = []
  const engine = {
    clock: {
      after: (ms: number, run: () => void) => {
        const wait: Wait = { dueAt: now + ms, run, isCancelled: false }
        waits.push(wait)
        return { cancel: () => void (wait.isCancelled = true) }
      },
    },
    ui: {
      invalidate: (event: string) => void invalidated.push(event),
      focus: ({ key }: { requestId: string; key: string }) => {
        if (refusesFocus) return refusalOf(key)
        focused.push(key)
        return Promise.resolve({})
      },
    },
  }
  /** A move refused, as the engine refuses one under a key the band no longer draws: a rejected promise that notes
   * whether the band attached a handler for the rejection. */
  function refusalOf(key: string): Promise<never> {
    const refusal = { key, isHandled: false }
    refusals.push(refusal)
    const rejected = Promise.reject(new Error(`no element drawn under ${key}`))
    // Kept handled underneath, so a band that drops it fails this test by its record, not the runner by an unhandled
    // rejection.
    rejected.catch(() => undefined)
    const handledWith = (failed: ((reason: unknown) => unknown) | undefined) => {
      if (failed !== undefined) refusal.isHandled = true
      return failed
    }
    return {
      then: (ok?: (value: never) => unknown, failed?: (reason: unknown) => unknown) => rejected.then(ok, handledWith(failed)),
      catch: (failed: (reason: unknown) => unknown) => rejected.then(undefined, handledWith(failed)),
      finally: (done: () => void) => rejected.finally(done),
      [Symbol.toStringTag]: 'Promise',
    } as unknown as Promise<never>
  }

  return {
    engine: engine as unknown as EngineInterface,
    focused,
    invalidated,
    refusals,
    /** The waits still to come due. */
    waiting: () => waits.filter(wait => !wait.isCancelled && wait.dueAt > now).length,
    /** Move the clock on by ms, running each wait that comes due and was not cancelled. */
    async advance(ms: number) {
      now += ms
      for (const wait of waits.filter(wait => !wait.isCancelled && wait.dueAt <= now)) {
        wait.isCancelled = true
        wait.run()
      }
      for (let turn = 0; turn < 20; turn++) await Promise.resolve()
    },
  }
}

/** Every element a test's band draws. */
const DRAWN = ['card-marker-a', 'card-marker-b', 'card-title-a', 'queue-power', 'steps-a']

/** The band drawn again, open, its elements those keyed in keys. */
function bandDraws(engine: EngineInterface, band: string, keys = DRAWN): void {
  ringDrawn(engine, band, false, { type: 'Box', props: { children: keys.map(key => ({ type: 'Button', props: { key, label: key } })) } })
}

let bands = 0

/** A band of its own for each test, so no test sees another's ring. */
function newBand(): string {
  bands += 1
  return `band-${bands}`
}

/** The person's move onto element in band; the moves the engine was asked to land go into landed. */
function personMoves(engine: EngineInterface, band: string, element: string | undefined, landed: string[]): Promise<UiFocusResult> {
  const move = { component: 'AbovePrompt', requestId: band, element, origin: { kind: 'person' } } as UiFocusInput
  return personMovedRing(engine, move, async e => (landed.push(e.element ?? ''), {}))
}

// The first Tab into the band comes from no element, so nothing tells it from a click but the press a click makes: it is
// kept from landing, and the band moves the ring onto its element itself once BUTTON_HELD_MS has passed with no press.
test('the first Tab into a band moves the focus ring onto its element once no press has come', async () => {
  const { engine, focused, advance } = fakeEngine()
  const band = newBand()
  await personMoves(engine, band, 'card-marker-a', [])
  await advance(BUTTON_HELD_MS)
  bandDraws(engine, band)

  expect(focused).toEqual(['card-marker-a'])
})

test('the first Tab into a band is kept from landing until the band moves the ring itself', async () => {
  const { engine } = fakeEngine()
  const landed: string[] = []
  await personMoves(engine, newBand(), 'card-marker-a', landed)

  expect(landed).toEqual([])
})

// Review of 0e1f63a4a6d0, problems 4 and 5: no test pressed after the timer was armed.
test('a press on the held element before BUTTON_HELD_MS stops the band moving the ring', async () => {
  const { engine, focused, advance } = fakeEngine()
  const band = newBand()
  await personMoves(engine, band, 'card-title-a', [])
  BAND_RINGS.of(band).pressedOn('card-title-a')
  await advance(BUTTON_HELD_MS)
  bandDraws(engine, band)

  expect(focused).toEqual([])
})

test('a press on the held element cancels the wait the band asked of the clock', async () => {
  const { engine, waiting } = fakeEngine()
  const band = newBand()
  await personMoves(engine, band, 'card-title-a', [])
  BAND_RINGS.of(band).pressedOn('card-title-a')

  expect(waiting()).toBe(0)
})

test('a press on another element leaves the held move to come', async () => {
  const { engine, focused, advance } = fakeEngine()
  const band = newBand()
  await personMoves(engine, band, 'card-title-a', [])
  BAND_RINGS.of(band).pressedOn('queue-power')
  await advance(BUTTON_HELD_MS)
  bandDraws(engine, band)

  expect(focused).toEqual(['card-title-a'])
})

// Review of 0e1f63a4a6d0, problem 2: Tab, Tab within BUTTON_HELD_MS from no ring cancelled the first and moved once.
// The engine's ring is still on the container after a held Tab, so the second Tab names the same element; neither is
// lost, and with no press the band moves the ring there.
test('two quick Tabs from no ring have the band move the ring onto their element once no press has come', async () => {
  const { engine, focused, advance } = fakeEngine()
  const band = newBand()
  await personMoves(engine, band, 'card-marker-a', [])
  await personMoves(engine, band, 'card-marker-a', [])
  await advance(BUTTON_HELD_MS)
  bandDraws(engine, band)

  expect(focused).toEqual(['card-marker-a'])
})

test('a Tab after two quick Tabs, once the band moved the ring, lands at once', async () => {
  const { engine, focused, advance } = fakeEngine()
  const band = newBand()
  const landed: string[] = []
  await personMoves(engine, band, 'card-marker-a', landed)
  await personMoves(engine, band, 'card-marker-a', landed)
  await advance(BUTTON_HELD_MS)
  bandDraws(engine, band)
  await ringMovedTo({ component: 'AbovePrompt', requestId: band, element: focused[0], origin: { kind: 'plugin', name: 'prompt-queue' } } as UiFocusInput, async () => ({}))
  await personMoves(engine, band, 'steps-a', landed)

  expect(landed).toEqual(['steps-a'])
})

// Review of f8f11684f, problem 1: a second move onto the held element landed at once, so Tab and then a click on the
// element it reached, within BUTTON_HELD_MS, left the ring where the person clicked.
test('Tab and then a click on the element it reached, within BUTTON_HELD_MS, leaves the ring on no element', async () => {
  const { engine, focused, advance } = fakeEngine()
  const band = newBand()
  const landed: string[] = []
  await personMoves(engine, band, 'card-marker-a', landed)
  await personMoves(engine, band, 'card-marker-a', landed)
  BAND_RINGS.of(band).pressedOn('card-marker-a')
  await advance(BUTTON_HELD_MS)
  bandDraws(engine, band)

  expect({ landed, focused }).toEqual({ landed: [], focused: [] })
})

// Review of 85154588e11a, problem 3: a Tab and then a click within BUTTON_HELD_MS pulled the ring back to where Tab sent it.
test('a move onto another element while the first Tab is held cancels the held move', async () => {
  const { engine, focused, advance } = fakeEngine()
  const band = newBand()
  await personMoves(engine, band, 'card-marker-a', [])
  await personMoves(engine, band, 'queue-power', [])
  BAND_RINGS.of(band).pressedOn('queue-power')
  await advance(BUTTON_HELD_MS)
  bandDraws(engine, band)

  expect(focused).toEqual([])
})

test('a move onto another element while the first Tab is held leaves no earlier wait running', async () => {
  const { engine, waiting } = fakeEngine()
  const band = newBand()
  await personMoves(engine, band, 'card-marker-a', [])
  await personMoves(engine, band, 'queue-power', [])

  expect(waiting()).toBe(1)
})

// Review of 0e1f63a4a6d0, problem 4: the held timer outlived the band.
test('a band collapsed while the first Tab is held makes no move', async () => {
  const { engine, focused, advance } = fakeEngine()
  const band = newBand()
  await personMoves(engine, band, 'card-marker-a', [])
  ringDrawn(engine, band, true, {})
  await advance(BUTTON_HELD_MS)
  bandDraws(engine, band)

  expect(focused).toEqual([])
})

test('a band drawn without the held element makes no move', async () => {
  const { engine, focused, advance } = fakeEngine()
  const band = newBand()
  await personMoves(engine, band, 'card-marker-a', [])
  bandDraws(engine, band, DRAWN.filter(key => key !== 'card-marker-a'))
  await advance(BUTTON_HELD_MS)
  bandDraws(engine, band)

  expect(focused).toEqual([])
})

test('a new session cancels every band\'s held move', async () => {
  const { engine, focused, advance } = fakeEngine()
  const band = newBand()
  await personMoves(engine, band, 'card-marker-a', [])
  BAND_RINGS.forgetAll()
  await advance(BUTTON_HELD_MS)
  bandDraws(engine, band)

  expect(focused).toEqual([])
})

// Review of f8f11684f, problem 2: every band ever drawn kept its ring.
test('a new session forgets every band\'s ring', async () => {
  const band = newBand()
  await ringMovedTo({ component: 'AbovePrompt', requestId: band, element: 'steps-a', origin: { kind: 'plugin', name: 'other' } } as UiFocusInput, async () => ({}))
  BAND_RINGS.forgetAll()

  expect(BAND_RINGS.has(band)).toBe(false)
})

// Review of f8f11684f, problem 3: the held move's timer fired after the band stopped being drawn. A plugin hears nothing as
// the band goes, so the move is made by the band's next draw, which a band that is gone never makes.
test('a held move whose time came waits for the band to draw again', async () => {
  const { engine, focused, invalidated, advance } = fakeEngine()
  await personMoves(engine, newBand(), 'card-marker-a', [])
  await advance(BUTTON_HELD_MS)

  expect({ focused, invalidated }).toEqual({ focused: [], invalidated: ['ui.render'] })
})

test('a band that is gone, drawing no more, never makes its held move', async () => {
  const { engine, focused, advance } = fakeEngine()
  await personMoves(engine, newBand(), 'card-marker-a', [])
  await advance(BUTTON_HELD_MS)
  await advance(60_000)

  expect(focused).toEqual([])
})

// Review of 0e1f63a4a6d0, problem 4: one timer was shared by every band, so a Tab in one cancelled another's held move.
test('two bands each move the ring after their own first Tab', async () => {
  const { engine, focused, advance } = fakeEngine()
  const [first, second] = [newBand(), newBand()]
  await personMoves(engine, first, 'card-marker-a', [])
  await personMoves(engine, second, 'card-marker-b', [])
  await advance(BUTTON_HELD_MS)
  bandDraws(engine, first)
  bandDraws(engine, second)

  expect(focused).toEqual(['card-marker-a', 'card-marker-b'])
})

// Review of 0e1f63a4a6d0, problem 5, and of f8f11684f, problem 4: no test showed a refused move was handled.
test('a held move the engine refuses is caught, so no refusal goes unhandled', async () => {
  const { engine, refusals, advance } = fakeEngine(true)
  const band = newBand()
  await personMoves(engine, band, 'card-marker-a', [])
  await advance(BUTTON_HELD_MS)
  bandDraws(engine, band)

  expect(refusals).toEqual([{ key: 'card-marker-a', isHandled: true }])
})

// The band's own move comes back to its hook as a plugin's, which records the ring where it landed.
test('the band\'s own move, landing, puts the ring on its element', async () => {
  const band = newBand()
  await ringMovedTo({ component: 'AbovePrompt', requestId: band, element: 'card-marker-a', origin: { kind: 'plugin', name: 'prompt-queue' } } as UiFocusInput, async () => ({}))

  expect(BAND_RINGS.of(band).element).toBe('card-marker-a')
})

// Review of 0e1f63a4a6d0, problem 3: the ring stayed recorded on an element after the band closed and opened again.
test('a band collapsed and opened again keeps its ring on no element', async () => {
  const band = newBand()
  await ringMovedTo({ component: 'AbovePrompt', requestId: band, element: 'steps-a', origin: { kind: 'plugin', name: 'other' } } as UiFocusInput, async () => ({}))
  const { engine } = fakeEngine()
  ringDrawn(engine, band, true, {})
  bandDraws(engine, band)

  expect(BAND_RINGS.of(band).element).toBeUndefined()
})

// Review of f8f11684f, problem 5: a draw that threw showed none of the band's elements, and left the ring on one.
test('a draw that fails leaves the ring on no element', async () => {
  const band = newBand()
  const { engine } = fakeEngine()
  await ringMovedTo({ component: 'AbovePrompt', requestId: band, element: 'steps-a', origin: { kind: 'plugin', name: 'other' } } as UiFocusInput, async () => ({}))
  ringDrawn(engine, band, false, undefined)

  expect(BAND_RINGS.of(band).element).toBeUndefined()
})

test('a draw that fails cancels the held move', async () => {
  const { engine, focused, advance } = fakeEngine()
  const band = newBand()
  await personMoves(engine, band, 'card-marker-a', [])
  ringDrawn(engine, band, false, undefined)
  await advance(BUTTON_HELD_MS)
  bandDraws(engine, band)

  expect(focused).toEqual([])
})

// Review of f8f11684f, problem 6: drawsKey looked only through key, props.key and children.
test('a key drawn in an element held by a prop other than children is found', () => {
  const tree = { type: 'Box', props: { key: 'outer', tip: { type: 'Box', props: { children: [{ type: 'Button', props: { key: 'tip-button' } }] } } } }

  expect(drawsKey(tree, 'tip-button')).toBe(true)
})

test('a key the tree does not draw is not found', () => {
  const tree = { type: 'Box', props: { key: 'outer' }, children: [{ type: 'Text', props: { children: 'card-title-a' } }] }

  expect(drawsKey(tree, 'card-title-a')).toBe(false)
})
