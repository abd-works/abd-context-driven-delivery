import type { GuidanceSelectionData } from '@cdd/space/session/session'
import { practiceAndFidelityOf, RulesCollectionView } from '@guidance-app/rules-collection-view'

import { FilesShownView } from './files-shown-view'
import { FormatGroupView } from './format-group-view'
import { PracticeSelectionView } from './practice-selection-view'
import { StageSelectionView } from './stage-selection-view'

// The part of the selection a press toggles, as Session.toggle_guidance names it.
export type SelectionPart = 'stage' | 'practice' | 'format' | 'files' | 'rules' | 'rule' | 'cross_file'

type GuidanceSelectionViewProps = {
  selection: GuidanceSelectionData | null
  onToggle: (part: SelectionPart, name: string) => void
  onOpenViolations: (practice: string, fidelity: string) => void
}

// The session's guidance selection: its stages, then its practices, then the format groups the fidelities they cover
// offer, each group hidden while it has nothing to show, then which files every pane shows, then which rules every pane
// shows: a RulesCollectionView for each practice's shared rules and each fidelity's own, and Cross-file.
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
          {selection.practices.map(practice => <PracticeSelectionView key={practice.key} practice={practice} onToggle={() => onToggle('practice', practice.key)} />)}
        </div>
      )}
      {selection.formats.length > 0 && (
        <div className="format-toggles" role="group" aria-label="Formats">
          {selection.formats.map(format => <FormatGroupView key={format.label} format={format} onToggle={() => onToggle('format', format.label)} />)}
        </div>
      )}
      <FilesShownView selection={selection} onShow={name => onToggle('files', name)} />
      <div className="rules-toggles" role="group" aria-label="Rules">
        {selection.rules.map(collection => {
          const { practice, fidelity } = practiceAndFidelityOf(collection)
          return (
            <RulesCollectionView
              key={collection.key}
              collection={collection}
              onTurn={() => onToggle('rules', collection.key)}
              onTurnRule={rule => onToggle('rule', `${collection.key}/${rule.slug}`)}
              onOpenViolations={() => onOpenViolations(practice, fidelity)}
            />
          )
        })}
        <button type="button" className="files-shown-toggle" aria-pressed={selection.is_cross_file} title="Cross-file: the rules that link files and practices, beside each file's own; the graph reads the whole working copy first, which takes far longer" onClick={() => onToggle('cross_file', '')}>
          Cross-file
        </button>
      </div>
    </>
  )
}
