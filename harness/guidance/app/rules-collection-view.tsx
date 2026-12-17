import type { RuleData, RulesCollectionData } from '@cdd/space/session/session'

import { ViolationCount, violationsSaid } from './violation-count'

// The practice and the fidelity a collection's key names: `stories/story_map` is the Stories story map's own rules, and
// `stories` alone the rules the practice's fidelities share, which belong to no fidelity.
export function practiceAndFidelityOf(collection: RulesCollectionData): { practice: string; fidelity: string } {
  const [practice = '', fidelity = ''] = collection.key.split('/')
  return { practice, fidelity }
}

// What a person reads a collection as: its fidelity in words, or its practice's shared rules.
function labelOf(collection: RulesCollectionData): string {
  const { practice, fidelity } = practiceAndFidelityOf(collection)
  return fidelity ? `${practice.replaceAll('_', ' ')} ${fidelity.replaceAll('_', ' ')}` : `${practice.replaceAll('_', ' ')} shared`
}

type RulesCollectionViewProps = {
  collection: RulesCollectionData
  onTurn: () => void
  onTurnRule: (rule: RuleData) => void
  onOpenViolations: () => void
}

// One collection of rules, a practice's shared rules or one fidelity's, as the RulesCollection holds it: its switch,
// which turns every pane's showing of them on or off, the count of their violations in the session's live graph, which
// opens the violations in the right panel, and one RuleView for each of its rules, opened under it.
export function RulesCollectionView({ collection, onTurn, onTurnRule, onOpenViolations }: RulesCollectionViewProps) {
  const label = labelOf(collection)
  return (
    <details className={`rules-collection ${collection.is_on ? 'is-on' : 'is-off'}`} data-key={collection.key}>
      <summary>
        <button type="button" className="rules-toggle" aria-pressed={collection.is_on} title={`${label} rules: ${collection.is_on ? 'shown in every pane, press to hide them' : 'hidden, press to show them in every pane'}`} onClick={onTurn}>
          {label}
        </button>
        <button type="button" className="rules-count" aria-label={`${violationsSaid(collection.violation_count)} of the ${label} rules: open them in the right panel`} title={`${collection.violation_count} violations of the ${label} rules in the session's live graph: press to open them in the right panel`} onClick={onOpenViolations}>
          <ViolationCount count={collection.violation_count} />
        </button>
      </summary>
      <ul className="rules-list">
        {collection.rules.map(rule => (
          <RuleView key={rule.slug} rule={rule} onTurn={() => onTurnRule(rule)} />
        ))}
      </ul>
    </details>
  )
}

// One rule: its slug with a switch that turns it on or off alone, its body as the switch's title.
export function RuleView({ rule, onTurn }: { rule: RuleData; onTurn: () => void }) {
  return (
    <li className="rule">
      <button type="button" className="rule-toggle" aria-pressed={rule.is_on} title={rule.body} onClick={onTurn}>
        {rule.slug}
      </button>
    </li>
  )
}
