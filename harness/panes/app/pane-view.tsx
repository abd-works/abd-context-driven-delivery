import type { ReactNode } from 'react'

import type { PaneData } from '@cdd/harness/panes/pane'

// One pane: its title, ◆ Parent, pressed while the pane is the parent the others follow, which makes it the parent or a
// parent no longer, and the button that turns it off, above the UI it shows.
export function PaneView({ pane, onMakeParent, onTurnOff, children }: { pane: PaneData; onMakeParent: (isParent: boolean) => void; onTurnOff: () => void; children: ReactNode }) {
  return (
    <section className="pane" aria-label={pane.title}>
      <header className="pane-head">
        <h2 className="pane-title">{pane.title}</h2>
        <button
          type="button"
          className={pane.is_parent ? 'pane-parent is-parent' : 'pane-parent'}
          aria-label={`Make ${pane.title} the parent`}
          aria-pressed={pane.is_parent}
          title={pane.is_parent ? 'The parent the other panes follow: press to make it a parent no longer' : 'Make it the parent the other panes follow'}
          onClick={() => onMakeParent(!pane.is_parent)}
        >
          ◆ Parent
        </button>
        <button type="button" className="pane-off" aria-label={`Turn off ${pane.title}`} title="Turn off" onClick={onTurnOff}>✕</button>
      </header>
      <div className="pane-ui">{children}</div>
    </section>
  )
}
