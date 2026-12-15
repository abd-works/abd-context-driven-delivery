import type { CSSProperties } from 'react'

import type { FidelitySessionOutputData } from '@cdd/space/session/practices/fidelity-session-output'
import type { PracticeSelectionData } from '@cdd/space/session/session'

type FidelitySessionOutputViewProps = {
  fidelity: FidelitySessionOutputData
  practice: PracticeSelectionData
  // Its stage's title, and whether the selection shows that stage.
  stage: string
  isStageShown: boolean
  onSelect: (isSelected: boolean) => void
}

// One fidelity as a button in its practice's colour, its stage in its hover words: filled while selected, dimmed while its
// stage does not show. A press selects it beside those selected, or no longer, in every open UI; selecting one whose stage does not
// show chooses the stage too.
export function FidelitySessionOutputView({ fidelity, practice, stage, isStageShown, onSelect }: FidelitySessionOutputViewProps) {
  const name = `${practice.short_name} ${fidelity.title}`
  const offer = isStageShown ? 'press to work on the fidelities selected alone' : 'press to select it and its stage'
  return (
    <button
      type="button"
      className={`fidelity-toggle ${fidelity.is_selected ? 'is-selected' : ''} ${isStageShown ? '' : 'is-stage-off'}`}
      style={{ '--practice-colour': practice.colour } as CSSProperties}
      aria-label={name}
      aria-pressed={fidelity.is_selected}
      title={`${name}, ${stage}: ${fidelity.is_selected ? 'selected, press to take it out' : offer}`}
      onClick={() => onSelect(!fidelity.is_selected)}
    >
      {fidelity.title}
    </button>
  )
}
