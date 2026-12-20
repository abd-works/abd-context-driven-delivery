import type { GuidanceSelectionData } from '@cdd/space/session/session'

import { FilesShownView } from './files-shown-view'
import { FormatChipView } from './format-chip-view'
import { PracticeSelectionView } from './practice-selection-view'
import { PracticeViolationsView } from './practice-violations-view'
import { StageSelectionView } from './stage-selection-view'

// The part of the selection a press toggles, as Session.toggle_guidance names it.
export type SelectionPart = 'stage' | 'practice' | 'format' | 'master' | 'files' | 'rules' | 'rule' | 'cross_file' | 'rules_counted'

type GuidanceSelectionViewProps = {
  selection: GuidanceSelectionData | null
  onToggle: (part: SelectionPart, name: string) => void
  onSynch: (format: string) => void
  onOpenViolations: (practice: string) => void
}

// The session's guidance selection: its stages, then its practices, each chip with the one count of its violations over
// the fidelities the stages turn on (PracticeViolationsView), then the formats the fidelities they cover
// offer, each group hidden while it has nothing to show, then which files every pane shows, then Rules, which turns
// every count and show of a broken rule off for the session, then Cross-file.
export function GuidanceSelectionView({ selection, onToggle, onSynch, onOpenViolations }: GuidanceSelectionViewProps) {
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
            <span key={practice.name} className="practice-chip">
              <PracticeSelectionView practice={practice} onToggle={() => onToggle('practice', practice.name)} />
              <PracticeViolationsView practice={practice} count={selection.violation_counts[practice.name] ?? 0} onOpen={() => onOpenViolations(practice.name)} />
            </span>
          ))}
        </div>
      )}
      {selection.formats.names.length > 0 && (
        <div className="format-toggles" role="group" aria-label="Formats">
          {selection.formats.names.map(name => <FormatChipView key={name} formats={selection.formats} name={name} onToggle={part => onToggle(part, name)} onSynch={() => onSynch(name)} />)}
        </div>
      )}
      <FilesShownView selection={selection} onShow={name => onToggle('files', name)} />
      <button type="button" className="cross-file-toggle rules-counted-toggle" aria-pressed={selection.are_rules_counted} title="Rules: count and show broken rules in every pane; off, no rule is read or counted, so the panes show the graph alone" onClick={() => onToggle('rules_counted', '')}>
        Rules
      </button>
      <button type="button" className="cross-file-toggle" aria-pressed={selection.is_cross_file} title="Cross-file: the rules that link files and practices, beside each file's own; the graph reads the whole working copy first, which takes far longer" onClick={() => onToggle('cross_file', '')}>
        Cross-file
      </button>
    </>
  )
}
