import { useMemo, useState, type ReactNode } from 'react'

import type { PaneData } from '@cdd/harness/panes/pane'

import { PaneHeadContext } from './pane-actions'

// One pane, as wide as its share of the row the pane layout answers: its title, then the actions the UI it shows puts beside it (PaneActions), its Parent, Child and Off toggle
// after them (PaneSync), and the button that turns it off, above the UI. The UI marks the pane the parent the others follow, or a
// parent no longer, through onMakeParent, as the windows hub lists its window.
export function PaneView({ pane, onMakeParent, onTurnOff, children }: { pane: PaneData; onMakeParent: (isParent: boolean) => void; onTurnOff: () => void; children: ReactNode }) {
  const [actions, setActions] = useState<HTMLElement | null>(null)
  const [sync, setSync] = useState<HTMLElement | null>(null)
  const head = useMemo(() => ({ actions, sync, isParent: pane.is_parent, makeParent: onMakeParent }), [actions, sync, pane.is_parent, onMakeParent])
  return (
    <section className="pane" aria-label={pane.title} style={{ flexGrow: pane.width }}>
      <header className="pane-head">
        <h2 className="pane-title">{pane.title}</h2>
        <div className="pane-actions" ref={setActions} />
        <div className="pane-sync" ref={setSync} />
        <button type="button" className="pane-off" aria-label={`Turn off ${pane.title}`} title="Turn off" onClick={onTurnOff}>✕</button>
      </header>
      <PaneHeadContext.Provider value={head}>
        <div className="pane-ui">{children}</div>
      </PaneHeadContext.Provider>
    </section>
  )
}
