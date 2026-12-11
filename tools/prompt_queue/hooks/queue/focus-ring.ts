import { atom, read, update } from 'claude-code'
import type { EngineInterface } from 'claude-code'

/**
 * The band's focus ring on the desktop. The desktop scrolls the element holding the ring back into view each time the
 * band grows, so a ring left on a clicked title made the band jump after every card it opened, until the window lost the
 * focus. A focus move and a press on the desktop name no pointer or key, so a click is told by the timing of the two: a
 * move onto an element pressed a moment before is the click's own and is refused, and a press on the element the ring
 * moved onto within the time a mouse button is held hands the ring to the band's power button, the first element, which a
 * growing band never moves under the pointer. Tab, with no press, walks the band as anywhere else, and Enter or Space on
 * an element the ring reached by Tab a moment earlier leaves the ring there.
 */

/** How long after a press a focus move onto the same element is still that click's own. */
export const CLICK_WINDOW_MS = 600
/** How long a mouse button is held from the focus move it makes to its press: a press on the element the ring moved onto
 * later than this came from Enter or Space after Tab, which leaves the ring where Tab put it. */
export const BUTTON_HELD_MS = 250
/** The element that takes the ring after a click: the band's power button, drawn first and never moved by the cards. */
export const RING_REST = 'queue-power'

const ringMoves = atom({ plugin: 'prompt-queue', key: 'ringMoves' } as const, {} as RingMoves)

/** One of the person's moves in the band, or the band's own hand-off of the ring: the element and when. */
type RingMove = { element: string; at: number }

/** The last focus move the person made in the band, the last press, and the last time the band handed the ring on. */
export type RingMoves = { focused?: RingMove; pressed?: RingMove; handedTo?: RingMove }

/** Whether the person's focus move onto element comes with a press just made on it: a click's own move. */
export async function isClickFocus($: EngineInterface, element: string): Promise<boolean> {
  const pressed = (await read($, ringMoves)).pressed
  return pressed?.element === element && Date.now() - pressed.at <= CLICK_WINDOW_MS
}

/** The person moved the ring onto element, by Tab or by a click whose press is still to come. */
export async function noteFocusMoved($: EngineInterface, element: string): Promise<void> {
  await update($, ringMoves, moves => ({ ...moves, focused: { element, at: Date.now() } }))
}

/** The person pressed element, noted as the press starts, before its handler waits on anything: when the ring moved onto
 * it within BUTTON_HELD_MS, the move was this click's, so the ring goes to RING_REST, and the hand-off is kept; the press
 * is kept too, so the click's move, when it comes after, is refused. */
export async function noteClickPressed($: EngineInterface, requestId: string, element: string): Promise<void> {
  const at = Date.now()
  const focused = (await read($, ringMoves)).focused
  const isClicksMove = focused?.element === element && at - focused.at <= BUTTON_HELD_MS && element !== RING_REST
  await update($, ringMoves, now => ({ ...now, pressed: { element, at }, ...(isClicksMove ? { handedTo: { element: RING_REST, at } } : {}) }))
  if (!isClicksMove) return
  // Not awaited: the desktop moves the ring once the press is done, and a ring it will not move stays where the click
  // left it, the press itself handled.
  void $.ui.focus({ requestId, key: RING_REST }).catch(() => undefined)
}
