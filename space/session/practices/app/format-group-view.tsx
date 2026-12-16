import type { FormatGroupData } from '@cdd/space/session/session'

import { formatGlyphOf } from './format-chips'

export type FormatState = 'Off' | 'On' | 'Master'

// What a press of a format in each state asks the session: one that is off is chosen, one that is on is made the
// master, and the master is set off. The session keeps exactly one master among the formats chosen.
const PRESSED: Record<FormatState, { part: 'format' | 'master'; says: string }> = {
  Off: { part: 'format', says: 'press to choose it' },
  On: { part: 'master', says: 'press to make it the master the other formats follow' },
  Master: { part: 'format', says: 'the format the others follow; press to set it off' },
}

const stateOf = (format: FormatGroupData): FormatState => (format.is_master ? 'Master' : format.is_chosen ? 'On' : 'Off')

// One format group the selected fidelities offer, with the chat bar's glyph: one toggle, Off, On and Master in turn
// (the person, 2026-12-16: "the format buttons need a three way toggle eg off on and master"). Filled orange while
// chosen, ringed while the master; while any is chosen, only files in the formats chosen show.
export function FormatGroupView({ format, onToggle }: { format: FormatGroupData; onToggle: (part: 'format' | 'master') => void }) {
  const state = stateOf(format)
  return (
    <button
      type="button"
      className={`format-toggle ${format.is_chosen ? 'is-chosen' : 'is-not-made'}${state === 'Master' ? ' is-master' : ''}`}
      aria-pressed={format.is_chosen}
      aria-label={`${format.label}: ${state}`}
      title={`${format.label}: ${state}, offered by ${format.offered}; ${PRESSED[state].says}`}
      onClick={() => onToggle(PRESSED[state].part)}
    >
      {formatGlyphOf(format.label)}
    </button>
  )
}
