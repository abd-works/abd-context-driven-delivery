import type { PracticeSelectionData, RulesCollectionData } from '@cdd/space/session/session'
import { practiceAndFidelityOf, RulesCollectionView } from '@guidance-app/rules-collection-view'

import type { SelectionPart } from './guidance-selection-view'

type PracticeRulesViewProps = {
  practice: PracticeSelectionData
  collections: RulesCollectionData[]
  onToggle: (part: SelectionPart, name: string) => void
  onOpenViolations: (practice: string, fidelity: string) => void
}

// The rules of one practice, on its chip in the practice list: a RulesCollectionView for the practice's shared rules and
// one for each fidelity the Person chose, each shown on the chip at once with its switch and its count, which opens its
// violations in the right panel (the person, 2026-12-17: "we dont need a list box for the stages at top ... just total
// number per fidelity toggled on!"). Each count is the session's (RulesCollection.violation_count).
export function PracticeRulesView({ practice, collections, onToggle, onOpenViolations }: PracticeRulesViewProps) {
  if (collections.length === 0) return null
  return (
    <span className="practice-rules" role="group" aria-label={`${practice.short_name} rules`}>
      {collections.map(collection => (
        <RulesCollectionView
          key={collection.key}
          collection={collection}
          onTurn={() => onToggle('rules', collection.key)}
          onTurnRule={rule => onToggle('rule', `${collection.key}/${rule.slug}`)}
          onOpenViolations={() => onOpenViolations(practice.key, practiceAndFidelityOf(collection).fidelity)}
        />
      ))}
    </span>
  )
}
