import { ViolationCount } from '@guidance-app/violation-count'

import type { PracticeSelectionData } from '@cdd/space/session/session'

// The count of one practice's violations, inside its chip beside its name: the session's count over every fidelity the
// chosen stages turn on (PracticeSelection.violation_count), so a rule two of them carry counts once. A press opens the
// practice's violations in the right panel. The stages decide which fidelities' rules count, so no fidelity is drawn with
// a chip or a count of its own (the person, 2026-12-17: "aggregate number beside the practice box ... they turn off
// because of the stages").
export function PracticeViolationsView({ practice, onOpen }: { practice: PracticeSelectionData; onOpen: () => void }) {
  return (
    <button type="button" className="practice-violations" aria-label={`${practice.violation_count} violations of ${practice.short_name}: open them in the right panel`} onClick={onOpen}>
      <ViolationCount count={practice.violation_count} />
    </button>
  )
}
