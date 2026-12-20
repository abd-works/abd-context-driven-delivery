import { atom, read, update } from 'claude-code'
import type { EngineInterface } from 'claude-code'

import type { PatternOverlayData } from '../../../../graph/web/generated/pattern-overlay'
import type { PatternOverlaysData } from '../../../../graph/web/generated/pattern-overlays'

import type { OverlayChoicesJson } from '../../types'
import { shownAsFailure } from '../error-display/failure-client'
import { callTool } from '../shared/cdd-tool'
import type { ChatBarClient } from './chat-bar-client'

// The pattern overlays beside the fidelity dots: Python's pattern-overlays.show answers every pattern of the session
// with its icon and whether the session lays it on its graph, and pattern-overlay.apply lays one pattern on or takes it
// off. The bar keeps only those answers and whether its + list box is open. Atom overlayChoices, declared in
// pane/types/index.d.ts.
const overlayChoices = atom({ plugin: 'cdd-board', key: 'overlayChoices' } as const, { ticket: '', choices: [], isOpen: false } as OverlayChoicesJson)

export type OverlayChips = { ticket: string; choices: PatternOverlayData[]; chosen: PatternOverlayData[]; isOpen: boolean }

// The overlays as last read for the session the bar shows; drawing only reads.
export async function currentOverlayChips($: EngineInterface, chatBar: ChatBarClient): Promise<OverlayChips> {
  const held = (await read($, overlayChoices)) ?? { ticket: '', choices: [], isOpen: false }
  const choices = held.ticket === chatBar.sessionName ? (held.choices as PatternOverlayData[]) : []
  return { ticket: chatBar.sessionName, choices, chosen: choices.filter(choice => choice.applied), isOpen: held.isOpen && choices.length > 0 }
}

// Whether this load of the mod has read the overlay choices yet. The atom outlives a reload, so a list read while the
// server named the wrong project, as just after a restart, would otherwise be shown for good.
let isReadSinceLoad = false

// Read the overlay choices once after each load of the mod, and again when the bar shows another session; called from
// events, never a draw.
export async function loadOverlayChoices($: EngineInterface, chatBar: ChatBarClient): Promise<void> {
  const held = await read($, overlayChoices)
  if (!chatBar.sessionName || (isReadSinceLoad && held?.ticket === chatBar.sessionName)) return
  const choices = (await callTool<PatternOverlaysData>($, 'pattern-overlays.show', { session: chatBar.sessionName })).every
  await update($, overlayChoices, () => ({ ticket: chatBar.sessionName, choices, isOpen: false }))
  isReadSinceLoad = true
}

// What a command adds for the overlays the session has chosen, so the action runs with them; nothing with none chosen.
export function overlayArgumentOf(chips: OverlayChips): string {
  return chips.chosen.length ? ` overlays=${chips.chosen.map(choice => choice.name).join(',')}` : ''
}

// A press on the + opens or closes the list box of patterns.
export async function toggleOverlayList($: EngineInterface): Promise<void> {
  await update($, overlayChoices, held => ({ ...(held ?? { ticket: '', choices: [] }), isOpen: !held?.isOpen }))
}

export async function isOverlayListOpen($: EngineInterface): Promise<boolean> {
  return Boolean((await read($, overlayChoices))?.isOpen)
}

export async function closeOverlayList($: EngineInterface): Promise<void> {
  await update($, overlayChoices, held => ({ ...(held ?? { ticket: '', choices: [] }), isOpen: false }))
}

// A press on a pattern in the list box lays it on the session's graph or takes it off: pattern-overlay.apply turns that
// pattern alone, so a list older than the session's, as after the guidance panel chose another, never undoes that other
// choice. The list stays open so a person can pick several. A refusal shows on the failure line and leaves the choices
// as they were.
export async function toggleOverlay($: EngineInterface, chips: OverlayChips, pattern: string): Promise<void> {
  const isChosen = chips.chosen.some(choice => choice.name === pattern)
  try {
    await callTool<PatternOverlayData>($, 'pattern-overlay.apply', { session: chips.ticket, name: pattern, is_applied: !isChosen })
    const choices = (await callTool<PatternOverlaysData>($, 'pattern-overlays.show', { session: chips.ticket })).every
    await update($, overlayChoices, held => ({ ...(held ?? { isOpen: true }), ticket: chips.ticket, choices }))
  } catch (failure) {
    await shownAsFailure($, `The overlay ${pattern} was not ${isChosen ? 'removed' : 'added'}`, `Pressing ${pattern} in the overlay list, calling pattern-overlay.apply`)(failure)
  }
}
