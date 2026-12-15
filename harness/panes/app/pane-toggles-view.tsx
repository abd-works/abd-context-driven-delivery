import type { PaneData } from '@cdd/harness/panes/pane'

// A switch for each pane of the page, in the panes' own order: pressed while the pane shows below the panel. A pane whose
// UI this application does not have yet is dimmed and turns nothing on.
export function PaneTogglesView({ panes, onTurn }: { panes: PaneData[]; onTurn: (kind: string, isOn: boolean) => void }) {
  return (
    <div className="pane-toggles" role="group" aria-label="Panes">
      {panes.map(pane => (
        <button
          key={pane.kind}
          type="button"
          className={`pane-toggle ${pane.is_on ? 'is-on' : 'is-off'}`}
          aria-pressed={pane.is_on}
          disabled={!pane.is_in_app}
          title={pane.is_in_app ? `${pane.title}: ${pane.is_on ? 'on, press to hide it' : 'off, press to show it'}` : `${pane.title}: not in this application yet`}
          onClick={() => onTurn(pane.kind, !pane.is_on)}
        >
          {pane.title}
        </button>
      ))}
    </div>
  )
}
