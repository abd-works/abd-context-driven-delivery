import { atom, read, update } from 'claude-code'
import type { EngineInterface, Timer, UiFocusInput, UiFocusResult } from 'claude-code'

/**
 * The band's focus ring on the desktop. The desktop scrolls the element holding the ring back into view each time it
 * draws the band, and while robots work it draws it several times a second, so a ring on an element pulls the band back
 * to it, in steps, whenever the person scrolls away. The desktop reports each of the person's focus moves and follows the
 * band's answer: a move the band keeps from landing leaves the ring where the engine recorded it, which is the band's own
 * container, needing no scrolling, until the ring first lands on an element. The engine lands no move on the container
 * once it names an element (a rewrite must name another), so the band can only keep the ring off its elements while it
 * is off them.
 *
 * So while the ring is on no element, the person's move onto one is kept from landing: a click's focus move comes before
 * its press, and nothing else tells it from Tab. The band moves the ring there itself once BUTTON_HELD_MS has passed with
 * no press on that element, as after the first Tab into the band; a press, the person's next move, or the band closing
 * cancels it. Once the ring is on an element, by Tab, the text box open in place or a plugin, every move lands at once,
 * so Tab walks the band without waiting, and a click moves the ring onto the clicked element, where the person is,
 * rather than leaving it where Tab put it. A move off the band's elements, as a click outside the band or Escape makes,
 * leaves the ring on no element again.
 *
 * Nothing in the engine's contract takes the ring off an element once it is on one: a ui.focus rewrite must name another
 * element, $.ui.focus takes only a drawn Button, Input, Select or Client, no call hands the keyboard back to the prompt
 * box, and dropping the band raises nothing a plugin hears. Any one of these from Claude Code would let the band leave
 * the ring on no element after a click: a ui.focus answer that lands the move on the site's container (next with no
 * element), a $.ui.focus that takes the ring off a site's elements, or a desktop that scrolls the ring into view only
 * when the ring moves rather than on every redraw. The timing log (CDD_QUEUE_BAND_PERF=1) names each scroll and focus
 * move the band hears, to show whether that scroll back reaches the band as a ui.scroll it could refuse.
 */

/** How long after a press a focus move onto the same element is still that click's own. */
export const CLICK_WINDOW_MS = 600
/** How long a mouse button is held from the focus move it makes to its press: a move onto an element with the ring on no
 * element, and no press on it this long after, came from Tab, and the band moves the ring there. */
export const BUTTON_HELD_MS = 250

const ringMoves = atom({ plugin: 'prompt-queue', key: 'ringMoves' } as const, {} as RingMoves)

/** One of the person's moves or presses in the band: the element and when. */
type RingMove = { element: string; at: number }

/** Where the band's ring is, as the engine recorded it after the band's last answer (absent: on no element), the
 * person's last press, the first Tab into the band, held back until no press has come, and the element the band last
 * moved the ring onto itself. */
export type RingMoves = { ringOn?: string; pressed?: RingMove; held?: RingMove; movedTo?: string }

/** The rest of a ui.focus chain, which lands the move. */
type LandMove = (e: UiFocusInput) => Promise<UiFocusResult>

/** The timer that moves the ring onto the held first Tab's element, cancelled by a press or the person's next move. */
let heldTimer: Timer | undefined

/** Answer the person's focus move in the band on the desktop: it lands while the ring is on an element, and is kept from
 * landing while the ring is on none, the first Tab held back to be moved by the band once no press came. */
export async function personMovedRing($: EngineInterface, e: UiFocusInput, next: LandMove): Promise<UiFocusResult> {
  stopHeldMove()
  const element = e.element
  if (element === undefined) return landed($, e, next)
  const moves = await read($, ringMoves)
  if (moves.ringOn !== undefined) return landed($, e, next)
  const isPressFirst = moves.pressed?.element === element && Date.now() - moves.pressed.at <= CLICK_WINDOW_MS
  if (!isPressFirst) await holdFirstTab($, e.requestId, element)
  return {}
}

/** A focus move the band lets land as it comes, such as onto the text box open in place, or a plugin's. */
export async function ringMovedTo($: EngineInterface, e: UiFocusInput, next: LandMove): Promise<UiFocusResult> {
  stopHeldMove()
  return landed($, e, next)
}

/** The person pressed element, noted as the press starts, before its handler waits on anything, so a focus move that
 * follows it is known as its click's, and a first Tab held back onto element is a click's after all. */
export async function noteClickPressed($: EngineInterface, element: string): Promise<void> {
  const at = Date.now()
  const moves = await read($, ringMoves)
  if (moves.held?.element === element) stopHeldMove()
  await update($, ringMoves, now => ({ ...now, pressed: { element, at }, held: now.held?.element === element ? undefined : now.held }))
}

/** The element the band's ring is on, as the engine recorded it after the band's last answer; undefined for none. */
export async function ringIsOn($: EngineInterface): Promise<string | undefined> {
  return (await read($, ringMoves)).ringOn
}

/** Let the move land, and record the ring where it landed once the chain answered that it did. */
async function landed($: EngineInterface, e: UiFocusInput, next: LandMove): Promise<UiFocusResult> {
  const result = await next(e)
  if (result.deny === undefined) await update($, ringMoves, moves => ({ ...moves, ringOn: e.element, held: undefined }))
  return result
}

async function holdFirstTab($: EngineInterface, requestId: string, element: string): Promise<void> {
  const at = Date.now()
  await update($, ringMoves, moves => ({ ...moves, held: { element, at } }))
  try {
    heldTimer = $.clock.after(BUTTON_HELD_MS, () => void moveHeldRing($, requestId, element, at).catch(() => undefined))
  } catch {
    // With no clock the first Tab is kept off its element, as a click's is.
  }
}

function stopHeldMove(): void {
  heldTimer?.cancel()
  heldTimer = undefined
}

/** Move the ring onto element, where the first Tab into the band at movedAt asked for it, unless a press on element or
 * another move came since. The move is raised as ui.focus from this plugin, so the band's own hook records where it
 * landed; a band closed since answers that it did not land. */
async function moveHeldRing($: EngineInterface, requestId: string, element: string, movedAt: number): Promise<void> {
  heldTimer = undefined
  const moves = await read($, ringMoves)
  if (moves.held?.element !== element || moves.held.at !== movedAt) return
  await update($, ringMoves, now => ({ ...now, held: undefined, movedTo: element }))
  await $.ui.focus({ requestId, key: element })
}
