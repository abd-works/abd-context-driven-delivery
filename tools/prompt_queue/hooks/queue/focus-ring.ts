import { atom, read, update } from 'claude-code'
import type { EngineInterface } from 'claude-code'

/**
 * The band's focus ring on the desktop. The desktop scrolls the element holding the ring back into view each time the
 * band grows, so a ring left on a clicked title made the band jump after every card it opened, until the window lost the
 * focus. A focus move names no pointer or key, so a click is told from Tab by the press that comes with it: a move onto an
 * element pressed a moment before is the click's own and is refused, and a press on the element the ring just moved onto
 * hands the ring to the band's power button, the first element, which a growing band never moves under the pointer. Tab,
 * with no press, walks the band as anywhere else.
 */

/** How close a press and a focus move on one element come together when one click made both. */
export const CLICK_WINDOW_MS = 600
/** The element that takes the ring after a click: the band's power button, drawn first and never moved by the cards. */
export const RING_REST = 'queue-power'

const ringMoves = atom({ plugin: 'prompt-queue', key: 'ringMoves' } as const, {} as RingMoves)

/** The last focus move the person made in the band and the last press, each with its element and when. */
export type RingMoves = { focused?: { element: string; at: number }; pressed?: { element: string; at: number } }

/** Whether the person's focus move onto element comes with a press just made on it: a click's own move. */
export async function isClickFocus($: EngineInterface, element: string): Promise<boolean> {
  const pressed = (await read($, ringMoves)).pressed
  return pressed?.element === element && Date.now() - pressed.at <= CLICK_WINDOW_MS
}

/** The person moved the ring onto element, by Tab or by a click whose press is still to come. */
export async function noteFocusMoved($: EngineInterface, element: string): Promise<void> {
  await update($, ringMoves, moves => ({ ...moves, focused: { element, at: Date.now() } }))
}

/** The person pressed element: when the ring has just moved onto it, the move was this click's, so the ring goes to
 * RING_REST; the press is kept, so the click's move, when it comes after, is refused. */
export async function noteClickPressed($: EngineInterface, requestId: string, element: string): Promise<void> {
  const moves = await read($, ringMoves)
  await update($, ringMoves, now => ({ ...now, pressed: { element, at: Date.now() } }))
  const focused = moves.focused
  if (focused?.element !== element || Date.now() - focused.at > CLICK_WINDOW_MS || element === RING_REST) return
  // Not awaited: the desktop moves the ring once the press is done, and a ring it will not move stays where the click
  // left it, the press itself handled.
  void $.ui.focus({ requestId, key: RING_REST }).catch(() => undefined)
}
