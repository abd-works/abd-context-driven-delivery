import type { FormatsData } from '../../../../harness/guidance/web/generated/formats'

import { type FormatChip, formatChipOf, formatGlyphOf } from './format-chips'

export type FormatState = 'Off' | 'On' | 'Master'

// What a press of a format in each state asks the session: one that is off is chosen, one that is on is made the master
// of the whole session, and the master is set off. Until a person makes one, each fidelity draws from its own default
// (the story map from its diagram, the scenarios from their markdown), so a chip shows Master while every fidelity in
// view offering it draws from it.
const PRESSED: Record<FormatState, { part: 'format' | 'master'; says: string }> = {
  Off: { part: 'format', says: 'press to choose it' },
  On: { part: 'master', says: 'press to make it the master the other formats follow' },
  Master: { part: 'format', says: 'the format the others follow; press to set it off' },
}

const stateOf = (format: FormatChip): FormatState => {
  if (format.is_master) return 'Master'
  return format.is_chosen ? 'On' : 'Off'
}

// How far the group has written, as the session says it: failed with what failed, else the changes it has not written,
// on or off; none once it has written every change.
const standingOf = (format: FormatChip): { mark: string; said: string } | null => {
  if (format.failure) return { mark: 'is-failed', said: `its last write failed: ${format.failure}` }
  if (!format.behind) return null
  return { mark: format.is_chosen ? 'is-behind' : 'is-off', said: `${format.behind} ${format.behind === 1 ? 'change' : 'changes'} the format has not written${format.is_chosen ? '' : ' while it is off'}` }
}

// The count beside a format's toggle (story Switch Format On And Synch It): red while its last write failed, saying why,
// yellow with the changes it has not written while it is on, grey while it is off; pressed, the session writes them.
function FormatStandingView({ format, onSynch }: { format: FormatChip; onSynch: () => void }) {
  const standing = standingOf(format)
  if (!standing) return null
  return (
    <button type="button" className={`format-standing ${standing.mark}`} aria-label={`${format.label} changes not written`} title={`${format.label}: ${standing.said}; press to write them`} onClick={onSynch}>
      {format.failure && !format.behind ? '!' : format.behind}
    </button>
  )
}

// One format the selected fidelities offer, by its name, with the chat bar's glyph: one toggle, Off, On and Master in
// turn (the person, 2026-12-16: "the format buttons need a three way toggle eg off on and master"). Filled orange while
// chosen, ringed while the master; while any is chosen, only files in the formats chosen show. Beside it, how far it
// has written (FormatStandingView).
export function FormatChipView({ formats, name, onToggle, onSynch }: { formats: FormatsData; name: string; onToggle: (part: 'format' | 'master') => void; onSynch: () => void }) {
  const format = formatChipOf(formats, name)
  return (
    <span className="format-chip">
      <FormatToggleView format={format} onToggle={onToggle} />
      <FormatStandingView format={format} onSynch={onSynch} />
    </span>
  )
}

function FormatToggleView({ format, onToggle }: { format: FormatChip; onToggle: (part: 'format' | 'master') => void }) {
  const state = stateOf(format)
  const said = state
  return (
    <button
      type="button"
      className={`format-toggle ${format.is_chosen ? 'is-chosen' : 'is-not-made'}${state === 'Master' ? ' is-master' : ''}`}
      aria-pressed={format.is_chosen}
      aria-label={`${format.label}: ${said}`}
      title={`${format.label}: ${said}, offered by ${format.offered}; ${PRESSED[state].says}`}
      onClick={() => onToggle(PRESSED[state].part)}
    >
      {formatGlyphOf(format.label)}
    </button>
  )
}
