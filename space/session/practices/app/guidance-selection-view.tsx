import type { FidelitySessionOutputData } from '@cdd/space/session/practices/fidelity-session-output'
import type { GuidanceSelectionData } from '@cdd/space/session/session'

import { FidelitySessionOutputView } from './fidelity-session-output-view'
import { FormatGroupView } from './format-group-view'
import { PracticeSelectionView } from './practice-selection-view'
import { StageSelectionView } from './stage-selection-view'

// The part of the selection a press toggles, as Session.toggle_guidance names it.
export type SelectionPart = 'stage' | 'practice' | 'format'

type GuidanceSelectionViewProps = {
  selection: GuidanceSelectionData | null
  onToggle: (part: SelectionPart, name: string) => void
  // Left out by a page with no room for the fidelities, which then draws none.
  onSelectFidelity?: (fidelity: FidelitySessionOutputData, isSelected: boolean) => void
}

// The session's guidance selection: its stages, then its practices, then the format groups the selected fidelities
// offer, then the fidelities of the practices on. Each group is hidden while it has nothing to show.
export function GuidanceSelectionView({ selection, onToggle, onSelectFidelity }: GuidanceSelectionViewProps) {
  if (!selection) return null
  return (
    <>
      {selection.stages.length > 0 && (
        <div className="stage-toggles" role="group" aria-label="Stages">
          {selection.stages.map(stage => <StageSelectionView key={stage.name} stage={stage} onToggle={() => onToggle('stage', stage.name)} />)}
        </div>
      )}
      {selection.practices.length > 0 && (
        <div className="practice-toggles" role="group" aria-label="Practices">
          {selection.practices.map(practice => <PracticeSelectionView key={practice.key} practice={practice} onToggle={() => onToggle('practice', practice.key)} />)}
        </div>
      )}
      {selection.formats.length > 0 && (
        <div className="format-toggles" role="group" aria-label="Formats">
          {selection.formats.map(format => <FormatGroupView key={format.label} format={format} onToggle={() => onToggle('format', format.label)} />)}
        </div>
      )}
      {onSelectFidelity && <FidelitiesView selection={selection} onSelect={onSelectFidelity} />}
    </>
  )
}

// The fidelities of every stage on one line, in stage order, those of a stage not chosen too, since selecting one chooses
// its stage. With no practice on, every practice's show, as the selection then covers every practice.
function FidelitiesView({ selection, onSelect }: { selection: GuidanceSelectionData; onSelect: NonNullable<GuidanceSelectionViewProps['onSelectFidelity']> }) {
  const on = selection.practices.filter(practice => practice.is_selected)
  const offered = (on.length > 0 ? on : selection.practices).flatMap(practice => practice.fidelity_outputs.map(fidelity => ({ practice, fidelity })))
  const inStageOrder = selection.stages.flatMap(stage => offered.filter(({ fidelity }) => fidelity.stage === stage.name).map(each => ({ ...each, stage })))
  if (inStageOrder.length === 0) return null
  return (
    <div className="fidelity-toggles" role="group" aria-label="Fidelities">
      <span className="fidelity-toggles-name">Fidelities</span>
      {inStageOrder.map(({ practice, fidelity, stage }) => (
        <FidelitySessionOutputView
          key={`${practice.key} ${fidelity.name}`}
          fidelity={fidelity}
          practice={practice}
          stage={stage.title}
          isStageShown={selection.covered_stages.includes(stage.title)}
          onSelect={isSelected => onSelect(fidelity, isSelected)}
        />
      ))}
    </div>
  )
}
