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
 * So while the ring is on no element, the person's move onto one is kept from landing: a click's focus move usually comes
 * before its press, and nothing else tells it from Tab, though the desktop can also raise the press first, which marks
 * the move after it as that click's at once. The band moves the ring there itself once BUTTON_HELD_MS has passed with
 * no press on that element, as after the first Tab into the band; a press, the person's move onto another element, or the
 * band closing cancels it. A second move onto the same element is held back the same way, since it may be a click on
 * the element the first Tab reached as well as a second Tab: a press then cancels both, and with no press the band moves
 * the ring there. The engine's ring is still on the container after a held Tab, so a second Tab names the same element,
 * and two quick Tabs from no ring end on the first element: nothing tells the band which element the second would have
 * reached. Once the ring is on an element, by Tab, the text
 * box open in place or a plugin, every move lands at once, so Tab walks the band without waiting, and a click moves the
 * ring onto the clicked element, where the person is, rather than leaving it where Tab put it. A move off the band's
 * elements, as a click outside the band or Escape makes, leaves the ring on no element again, and so does the band
 * closing: collapsed, the element holding the ring no longer drawn, or a new session.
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

/** The rest of a ui.focus chain, which lands the move. */
type LandMove = (e: UiFocusInput) => Promise<UiFocusResult>

/** The person's last press in the band: the element and when. */
type Press = { element: string; at: number }

/** The first Tab into the band, held back until no press has come, and the timer that moves the ring there; the held
 * move is known by its object, so a timer that fires after another move replaced it finds it gone. */
type HeldMove = { element: string; timer?: Timer }

/** What the band answers the person's focus move with: let it land, keep it from landing, or keep it from landing and
 * hold it, to move the ring there itself once no press has come. */
type RingAnswer = 'land' | 'keep' | 'hold'

/** One band's focus ring: where the engine recorded it after the band's last answer, the person's last press, and the
 * first Tab held back. Kept in memory, as the ring itself is the desktop's and goes with the band: a reload of the plugin
 * draws the band again with the ring on no element. Each change is made at once, with nothing awaited between deciding
 * and changing, so a press and the held move's timer never act on what the other has already changed. */
export class BandRing {
  private ringOn: string | undefined
  private pressed: Press | undefined
  private held: HeldMove | undefined
  /** The held move whose time came, waiting for the band's next draw to make it, so a band that is gone, and draws no
   * more, makes no move. */
  private due: HeldMove | undefined

  constructor(readonly requestId: string) {}

  /** The element the ring is on, as the engine recorded it after the band's last answer; undefined for none. */
  get element(): string | undefined {
    return this.ringOn
  }

  /** How to answer the person's move onto element (undefined: off the band's elements): it lands while the ring is on
   * an element; while it is on none, a move onto an element pressed just before is a click's whose press came first, and
   * is kept from landing, and any other is held back until no press on its element shows it was not a click's. */
  personMoved(element: string | undefined): RingAnswer {
    this.stopHeldMove()
    if (element === undefined || this.ringOn !== undefined) return 'land'
    return this.isPressedJustNow(element) ? 'keep' : 'hold'
  }

  /** A move the band lets land as it comes, such as onto the text box open in place, or a plugin's: nothing is held. */
  moved(): void {
    this.stopHeldMove()
  }

  /** The move onto element landed, so the engine records the ring there. */
  landedOn(element: string | undefined): void {
    this.ringOn = element
  }

  /** The person pressed element, noted as the press starts, before its handler waits on anything: a move held back onto
   * element came before this press and was its click's, so it is cancelled, and a move onto element that follows the
   * press, as the desktop can raise them, is known as its click's too. */
  pressedOn(element: string): void {
    this.pressed = { element, at: Date.now() }
    if (this.held?.element === element || this.due?.element === element) this.stopHeldMove()
  }

  /** Hold the person's move onto element back, the timer moving the ring there; replaces any held before. */
  hold(element: string, timer: (held: HeldMove) => Timer | undefined): void {
    this.stopHeldMove()
    const held: HeldMove = { element }
    this.held = held
    held.timer = timer(held)
    if (held.timer === undefined) this.held = undefined
  }

  /** The held move's time came: answers whether it is still the one held, nothing having cancelled it, and keeps it for
   * the band's next draw to make. */
  heldMoveCame(held: HeldMove): boolean {
    if (this.held !== held) return false
    this.held = undefined
    this.due = held
    return true
  }

  /** The element the band moves the ring onto as it draws: the held move whose time came, if its element is drawn. */
  takeDueMove(isDrawn: (key: string) => boolean): string | undefined {
    const due = this.due
    this.due = undefined
    return due !== undefined && isDrawn(due.element) ? due.element : undefined
  }

  /** The band was drawn: collapsed, nothing of it is on screen, and an element no longer drawn holds no ring, so either
   * leaves the ring on no element, as the desktop does. */
  drawn(isCollapsed: boolean, isDrawn: (key: string) => boolean): void {
    if (isCollapsed) return this.leave()
    if (this.ringOn !== undefined && !isDrawn(this.ringOn)) this.ringOn = undefined
    if (this.held !== undefined && !isDrawn(this.held.element)) this.stopHeldMove()
  }

  /** The band is gone, its ring with it: nothing is held, and the ring is on no element. */
  leave(): void {
    this.stopHeldMove()
    this.ringOn = undefined
    this.pressed = undefined
  }

  private isPressedJustNow(element: string): boolean {
    return this.pressed?.element === element && Date.now() - this.pressed.at <= CLICK_WINDOW_MS
  }

  private stopHeldMove(): void {
    this.held?.timer?.cancel()
    this.held = undefined
    this.due = undefined
  }
}

/** The ring of each band, by the requestId the engine draws it under; one for the process, as every band's hooks come
 * from one module. */
export class BandRings {
  private readonly rings = new Map<string, BandRing>()

  /** The ring of the band drawn under requestId. */
  of(requestId: string): BandRing {
    let ring = this.rings.get(requestId)
    if (ring === undefined) {
      ring = new BandRing(requestId)
      this.rings.set(requestId, ring)
    }
    return ring
  }

  /** Whether the band drawn under requestId has a ring kept. */
  has(requestId: string): boolean {
    return this.rings.has(requestId)
  }

  /** A new session draws every band again: each band's ring is left, its held move cancelled, and forgotten, so a band
   * that is gone keeps nothing. */
  forgetAll(): void {
    for (const ring of this.rings.values()) ring.leave()
    this.rings.clear()
  }
}

/** The rings of the bands this plugin draws. */
export const BAND_RINGS = new BandRings()

/** Answer the person's focus move in the band on the desktop: it lands while the ring is on an element, and is kept from
 * landing while the ring is on none, the first Tab held back to be moved by the band once no press came. */
export async function personMovedRing($: EngineInterface, e: UiFocusInput, next: LandMove): Promise<UiFocusResult> {
  const ring = BAND_RINGS.of(e.requestId)
  const answer = ring.personMoved(e.element)
  if (answer === 'land') return landed(ring, e, next)
  if (answer === 'hold' && e.element !== undefined) holdFirstTab($, ring, e.element)
  return {}
}

/** A focus move the band lets land as it comes, such as onto the text box open in place, or a plugin's. */
export async function ringMovedTo(e: UiFocusInput, next: LandMove): Promise<UiFocusResult> {
  const ring = BAND_RINGS.of(e.requestId)
  ring.moved()
  return landed(ring, e, next)
}

/** Let the move land, and record the ring where it landed once the chain answered that it did. */
async function landed(ring: BandRing, e: UiFocusInput, next: LandMove): Promise<UiFocusResult> {
  const result = await next(e)
  if (result.deny === undefined) ring.landedOn(e.element)
  return result
}

function holdFirstTab($: EngineInterface, ring: BandRing, element: string): void {
  ring.hold(element, held => {
    try {
      return $.clock.after(BUTTON_HELD_MS, () => void moveHeldRing($, ring, held).catch(() => undefined))
    } catch {
      // With no clock the first Tab is kept off its element, as a click's is.
      return undefined
    }
  })
}

/** The time of the first Tab held back came with no press on its element, another move or the band closing: the band
 * is asked to draw again, and its draw moves the ring, so a band that is gone, drawing no more, makes no move. */
async function moveHeldRing($: EngineInterface, ring: BandRing, held: HeldMove): Promise<void> {
  if (!ring.heldMoveCame(held)) return
  $.ui.invalidate('ui.render')
}

/** The band drawn under requestId drew tree (undefined: a draw that failed, showing none of its elements): the ring is
 * left where the desktop leaves it, and a held move whose time came is made, raised as ui.focus from this plugin, so the
 * band's own hook records where it landed. The move is not awaited, as the draw cannot wait on itself; a refusal leaves
 * the ring on no element. */
export function ringDrawn($: EngineInterface, requestId: string, isCollapsed: boolean, tree: unknown): void {
  const ring = BAND_RINGS.of(requestId)
  if (tree === undefined) return ring.leave()
  ring.drawn(isCollapsed, key => drawsKey(tree, key))
  const element = ring.takeDueMove(key => drawsKey(tree, key))
  if (element !== undefined) void $.ui.focus({ requestId, key: element }).catch(() => undefined)
}

/** Whether tree, as a ui.render hook returns it, draws an element under key: an element's key is its props' key (or
 * its own, as some trees carry it), and its children, and any other prop holding elements, are searched too. The band's
 * tree holds only the engine's elements (Box, Text, Button, Input, Link), plain data with nothing left to expand. */
export function drawsKey(tree: unknown, key: string): boolean {
  if (tree === null || typeof tree !== 'object') return false
  if (Array.isArray(tree)) return tree.some(child => drawsKey(child, key))
  const element = tree as { key?: unknown; props?: Record<string, unknown> }
  if (element.key === key || element.props?.key === key) return true
  return Object.values(tree).some(value => drawsKey(value, key))
}
