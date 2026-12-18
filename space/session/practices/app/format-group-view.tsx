import type { FormatGroupData } from '@cdd/space/session/session'

import { formatGlyphOf } from './format-chips'

export type FormatState = 'Off' | 'On' | 'Master' | 'Master at stages'

// What a press of a format in each state asks the session: one that is off is chosen, one that is on, or the master of
// only some stages in view, is made the master of every stage, and the master is set off. The session keeps exactly one
// master among the formats chosen; with several stages in view, each stage the person made no master for follows its
// own (Discovery the diagram, Specification the markdown), so a format can be the master of some stages alone.
const PRESSED: Record<FormatState, { part: 'format' | 'master'; says: string }> = {
  Off: { part: 'format', says: 'press to choose it' },
  On: { part: 'master', says: 'press to make it the master the other formats follow' },
  'Master at stages': { part: 'master', says: 'press to make it the master of every stage' },
  Master: { part: 'format', says: 'the format the others follow; press to set it off' },
}

const stateOf = (format: FormatGroupData): FormatState => {
  if (format.is_master) return 'Master'
  if (format.master_at.length) return 'Master at stages'
  return format.is_chosen ? 'On' : 'Off'
}

// The state as the button says it: a format that is the master of some stages alone names them.
const saidOf = (format: FormatGroupData, state: FormatState): string => (state === 'Master at stages' ? `Master at ${format.master_at.join(' and ')}` : state)

// How far the group has written, as the session says it: failed with what failed, else the changes it has not written,
// on or off; none once it has written every change.
const standingOf = (format: FormatGroupData): { mark: string; said: string } | null => {
  if (format.failure) return { mark: 'is-failed', said: `its last write failed: ${format.failure}` }
  if (!format.behind) return null
  return { mark: format.is_chosen ? 'is-behind' : 'is-off', said: `${format.behind} ${format.behind === 1 ? 'change' : 'changes'} the format has not written${format.is_chosen ? '' : ' while it is off'}` }
}

// The count beside a format's toggle (story Switch Format On And Synch It): red while its last write failed, saying why,
// yellow with the changes it has not written while it is on, grey while it is off; pressed, the session writes them.
function FormatStandingView({ format, onSynch }: { format: FormatGroupData; onSynch: () => void }) {
  const standing = standingOf(format)
  if (!standing) return null
  return (
    <button type="button" className={`format-standing ${standing.mark}`} aria-label={`${format.label} changes not written`} title={`${format.label}: ${standing.said}; press to write them`} onClick={onSynch}>
      {format.failure && !format.behind ? '!' : format.behind}
    </button>
  )
}

// One format group the selected fidelities offer, with the chat bar's glyph: one toggle, Off, On and Master in turn
// (the person, 2026-12-16: "the format buttons need a three way toggle eg off on and master"). Filled orange while
// chosen, ringed while the master; while any is chosen, only files in the formats chosen show. Beside it, how far it
// has written (FormatStandingView).
export function FormatGroupView({ format, onToggle, onSynch }: { format: FormatGroupData; onToggle: (part: 'format' | 'master') => void; onSynch: () => void }) {
  return (
    <span className="format-chip">
      <FormatToggleView format={format} onToggle={onToggle} />
      <FormatStandingView format={format} onSynch={onSynch} />
    </span>
  )
}

function FormatToggleView({ format, onToggle }: { format: FormatGroupData; onToggle: (part: 'format' | 'master') => void }) {
  const state = stateOf(format)
  const said = saidOf(format, state)
  return (
    <button
      type="button"
      className={`format-toggle ${format.is_chosen ? 'is-chosen' : 'is-not-made'}${state === 'On' || state === 'Off' ? '' : ' is-master'}`}
      aria-pressed={format.is_chosen}
      aria-label={`${format.label}: ${said}`}
      title={`${format.label}: ${said}, offered by ${format.offered}; ${PRESSED[state].says}`}
      onClick={() => onToggle(PRESSED[state].part)}
    >
      {formatGlyphOf(format.label)}
    </button>
  )
}
