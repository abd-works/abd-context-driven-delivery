import type { ReactNode } from 'react'

import type { PaneData } from '@cdd/harness/panes/pane'

// One pane: its title and the button that turns it off, above the UI it shows.
export function PaneView({ pane, onTurnOff, children }: { pane: PaneData; onTurnOff: () => void; children: ReactNode }) {
  return (
    <section className="pane" aria-label={pane.title}>
      <header className="pane-head">
        <h2 className="pane-title">{pane.title}</h2>
        <button type="button" className="pane-off" aria-label={`Turn off ${pane.title}`} title="Turn off" onClick={onTurnOff}>✕</button>
      </header>
      <div className="pane-ui">{children}</div>
    </section>
  )
}
