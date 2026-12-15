import type { GuidanceSelectionData } from '@cdd/space/session/session'

import { FilesShownView } from './files-shown-view'
import { FormatGroupView } from './format-group-view'
import { PracticeSelectionView } from './practice-selection-view'
import { StageSelectionView } from './stage-selection-view'

// The part of the selection a press toggles, as Session.toggle_guidance names it.
export type SelectionPart = 'stage' | 'practice' | 'format' | 'files'

type GuidanceSelectionViewProps = {
  selection: GuidanceSelectionData | null
  onToggle: (part: SelectionPart, name: string) => void
}

// The session's guidance selection: its stages, then its practices, then the format groups the fidelities they cover
// offer, each group hidden while it has nothing to show, then which files every pane shows.
export function GuidanceSelectionView({ selection, onToggle }: GuidanceSelectionViewProps) {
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
      <FilesShownView selection={selection} onShow={name => onToggle('files', name)} />
    </>
  )
}
