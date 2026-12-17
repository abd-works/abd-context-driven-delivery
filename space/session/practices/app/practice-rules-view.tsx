import type { PracticeSelectionData, RulesCollectionData } from '@cdd/space/session/session'
import { practiceAndFidelityOf, RulesCollectionView } from '@guidance-app/rules-collection-view'
import { ViolationCount } from '@guidance-app/violation-count'

import type { SelectionPart } from './guidance-selection-view'

type PracticeRulesViewProps = {
  practice: PracticeSelectionData
  collections: RulesCollectionData[]
  onToggle: (part: SelectionPart, name: string) => void
  onOpenViolations: (practice: string, fidelity: string) => void
}

// The rules of one practice, on its chip in the practice list (the person, 2026-12-16: "violation counts don't need
// practice based boxes, stick them on the practice list already there"): the count of their violations in the session's
// live graph as the session counts them (PracticeSelection.violation_count: a violation of a rule two of its fidelities
// carry counts once), which lists them under the chip, a RulesCollectionView for the practice's shared rules and one for
// each fidelity's, each with its switch, its count that opens its violations in the right panel, and its rules' switches.
export function PracticeRulesView({ practice, collections, onToggle, onOpenViolations }: PracticeRulesViewProps) {
  if (collections.length === 0) return null
  const count = practice.violation_count
  return (
    <details className="practice-rules">
      <summary className="practice-count" title={`${count} violations of the ${practice.short_name} rules: press to list them, each fidelity's with its switch and count`}>
        <ViolationCount count={count} />
      </summary>
      <div className="practice-rules-list" role="group" aria-label={`${practice.short_name} rules`}>
        {collections.map(collection => (
          <RulesCollectionView
            key={collection.key}
            collection={collection}
            onTurn={() => onToggle('rules', collection.key)}
            onTurnRule={rule => onToggle('rule', `${collection.key}/${rule.slug}`)}
            onOpenViolations={() => onOpenViolations(practice.key, practiceAndFidelityOf(collection).fidelity)}
          />
        ))}
      </div>
    </details>
  )
}
