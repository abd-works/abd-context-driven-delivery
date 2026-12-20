import { ViolationCount } from '@guidance-web/violation-count'

import type { PracticeData } from '../../../../harness/guidance/web/generated/practice'

// The count of one practice's violations, inside its chip beside its name: the session's count over every fidelity the
// chosen stages turn on (Practice.violation_count, sent as the selection's violation_counts), so a rule two of them carry counts once. A press opens the
// practice's violations in the right panel. The stages decide which fidelities' rules count, so no fidelity is drawn with
// a chip or a count of its own (the person, 2026-12-17: "aggregate number beside the practice box ... they turn off
// because of the stages").
export function PracticeViolationsView({ practice, count, onOpen }: { practice: PracticeData; count: number; onOpen: () => void }) {
  return (
    <button type="button" className="practice-violations" aria-label={`${count} violations of ${practice.short_name}: open them in the right panel`} onClick={onOpen}>
      <ViolationCount count={count} />
    </button>
  )
}
