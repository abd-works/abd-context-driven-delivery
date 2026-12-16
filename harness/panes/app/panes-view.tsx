import type { ReactNode } from 'react'

import type { PaneData } from '@cdd/harness/panes/pane'

import { PaneView } from './pane-view'

type PanesViewProps = {
  // Null until the layout is read.
  panes: PaneData[] | null
  // The UI of each pane the application has, by the pane's kind; null until a session is open for them to show.
  uis: Record<string, ReactNode> | null
  onMakeParent: (kind: string, isParent: boolean) => void
  onTurnOff: (kind: string) => void
}

// The panes that are on, below the guidance panel, side by side in the layout's order.
export function PanesView({ panes, uis, onMakeParent, onTurnOff }: PanesViewProps) {
  if (!panes || !uis) return <main className="panes" />
  const on = panes.filter(pane => pane.is_on)
  return (
    <main className="panes">
      {on.length === 0 && <p className="panes-none">Every pane is off. Turn one on in the guidance panel above.</p>}
      {on.map(pane => <PaneView key={pane.kind} pane={pane} onMakeParent={isParent => onMakeParent(pane.kind, isParent)} onTurnOff={() => onTurnOff(pane.kind)}>{uis[pane.kind]}</PaneView>)}
    </main>
  )
}
