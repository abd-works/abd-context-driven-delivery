import type { CSSProperties } from 'react'

import type { PracticeSelectionData } from '@cdd/space/session/session'

// One practice, in its practice colour: filled while selected, which is the session working on it, an outline while it
// is off. A press turns it on or off for the session, in every open UI.
export function PracticeSelectionView({ practice, onToggle }: { practice: PracticeSelectionData; onToggle: () => void }) {
  return (
    <button
      type="button"
      className={`practice-toggle ${practice.is_selected ? 'is-on' : 'is-off'}`}
      style={{ '--practice-colour': practice.colour } as CSSProperties}
      aria-pressed={practice.is_selected}
      title={`${practice.short_name}: ${practice.is_selected ? 'on, press to turn it off here and on the chat bar' : 'off, press to turn it on here and on the chat bar'}`}
      onClick={onToggle}
    >
      {practice.short_name}
    </button>
  )
}
