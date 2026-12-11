import { atom, read, update } from 'claude-code'
import type { EngineInterface } from 'claude-code'

/**
 * The band's focus ring on the desktop. The desktop scrolls the element holding the ring back into view each time it
 * draws the band, and while robots work it draws it several times a second, so a ring left on a clicked element pulled
 * the band back to it, in steps, whenever the person scrolled away. A click leaves the ring on no element: a focus move
 * and a press name no pointer or key, and a click's move comes before its press, so the person's move is held back, and
 * the band makes it itself only when no press on that element followed within the time a mouse button is held, as after
 * Tab. Enter or Space on an element Tab reached leaves the ring there. The clicked element needs no scrolling: the person
 * clicked it where it was shown.
 */

/** How long after a press a focus move onto the same element is still that click's own. */
export const CLICK_WINDOW_MS = 600
/** How long a mouse button is held from the focus move it makes to its press: a focus move with no press on its element
 * this long after it came from Tab, and the band moves the ring there. */
export const BUTTON_HELD_MS = 250

const ringMoves = atom({ plugin: 'prompt-queue', key: 'ringMoves' } as const, {} as RingMoves)

/** One of the person's moves in the band, or the band's own move of the ring after Tab: the element and when. */
type RingMove = { element: string; at: number }

/** The last focus move the person made in the band, the last press, and the last move of the ring the band made itself. */
export type RingMoves = { focused?: RingMove; pressed?: RingMove; movedTo?: RingMove }

/** Whether the person's focus move onto element comes with a press just made on it: a click's own move. */
export async function isClickFocus($: EngineInterface, element: string): Promise<boolean> {
  const pressed = (await read($, ringMoves)).pressed
  return pressed?.element === element && Date.now() - pressed.at <= CLICK_WINDOW_MS
}

/** The person moved the ring onto element, by Tab or by a click whose press is still to come: the move is kept back, and
 * made by the band once BUTTON_HELD_MS has passed with no press on element, as Tab's. */
export async function noteFocusMoved($: EngineInterface, requestId: string, element: string): Promise<void> {
  const at = Date.now()
  await update($, ringMoves, moves => ({ ...moves, focused: { element, at } }))
  try {
    $.clock.after(BUTTON_HELD_MS, () => void moveRingAfterTab($, requestId, element, at))
  } catch {
    // With no clock the move stays held back, as a click's: the ring is left on no element.
  }
}

/** The person pressed element, noted as the press starts, before its handler waits on anything, so the focus move it
 * came with is known as a click's, and a move after it is refused. */
export async function noteClickPressed($: EngineInterface, element: string): Promise<void> {
  const at = Date.now()
  await update($, ringMoves, moves => ({ ...moves, pressed: { element, at } }))
}

/** Move the ring onto element, where the person's move at movedAt asked for it, unless a press on element came after that
 * move, which made it a click's, or the person has moved the ring on since. */
async function moveRingAfterTab($: EngineInterface, requestId: string, element: string, movedAt: number): Promise<void> {
  const moves = await read($, ringMoves)
  const isClick = moves.pressed?.element === element && moves.pressed.at >= movedAt
  const isMovedOn = moves.focused !== undefined && moves.focused.at > movedAt
  if (isClick || isMovedOn) return
  await update($, ringMoves, now => ({ ...now, movedTo: { element, at: Date.now() } }))
  await $.ui.focus({ requestId, key: element }).catch(() => undefined)
}
