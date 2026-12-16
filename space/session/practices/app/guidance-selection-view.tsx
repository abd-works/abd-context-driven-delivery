import type { GuidanceSelectionData } from '@cdd/space/session/session'
import { practiceAndFidelityOf } from '@guidance-app/rules-collection-view'

import { FilesShownView } from './files-shown-view'
import { FormatGroupView } from './format-group-view'
import { PracticeRulesView } from './practice-rules-view'
import { PracticeSelectionView } from './practice-selection-view'
import { StageSelectionView } from './stage-selection-view'

// The part of the selection a press toggles, as Session.toggle_guidance names it.
export type SelectionPart = 'stage' | 'practice' | 'format' | 'master' | 'files' | 'rules' | 'rule' | 'cross_file'

type GuidanceSelectionViewProps = {
  selection: GuidanceSelectionData | null
  onToggle: (part: SelectionPart, name: string) => void
  onOpenViolations: (practice: string, fidelity: string) => void
}

// The session's guidance selection: its stages, then its practices, each chip with the count of its rules' violations,
// which lists the rules every pane shows of it (PracticeRulesView), then the format groups the fidelities they cover
// offer, each group hidden while it has nothing to show, then which files every pane shows, then Cross-file.
export function GuidanceSelectionView({ selection, onToggle, onOpenViolations }: GuidanceSelectionViewProps) {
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
          {selection.practices.map(practice => (
            <span key={practice.key} className="practice-chip">
              <PracticeSelectionView practice={practice} onToggle={() => onToggle('practice', practice.key)} />
              <PracticeRulesView practice={practice} collections={selection.rules.filter(collection => practiceAndFidelityOf(collection).practice === practice.key)} onToggle={onToggle} onOpenViolations={onOpenViolations} />
            </span>
          ))}
        </div>
      )}
      {selection.formats.length > 0 && (
        <div className="format-toggles" role="group" aria-label="Formats">
          {selection.formats.map(format => <FormatGroupView key={format.label} format={format} onToggle={part => onToggle(part, format.label)} />)}
        </div>
      )}
      <FilesShownView selection={selection} onShow={name => onToggle('files', name)} />
      <button type="button" className="files-shown-toggle" aria-pressed={selection.is_cross_file} title="Cross-file: the rules that link files and practices, beside each file's own; the graph reads the whole working copy first, which takes far longer" onClick={() => onToggle('cross_file', '')}>
        Cross-file
      </button>
    </>
  )
}
