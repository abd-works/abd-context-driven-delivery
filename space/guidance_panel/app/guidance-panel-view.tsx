import { GuidanceSelectionView } from '@session-practices/guidance-selection-view';
import { PaneTogglesView } from '@panes-app/pane-toggles-view';
import { SessionsView } from '@session-app/sessions-view';

import type { GuidancePanel } from './guidance-panel';
import { PatternTogglesView } from './pattern-toggles-view';

// The guidance panel, across the top of the page: the repository and its open session, the stages, practices and
// formats the session works on, and a switch for each pane. Each part is drawn by its own object's view.
export function GuidancePanelView({ panel }: { panel: GuidancePanel }) {
  return (
    <header className="guidance-panel" aria-label="Guidance panel">
      <div className="guidance-panel-head">
        <SessionsView session={panel.session} names={panel.session ? panel.sessions.names : []} opening={panel.opening} onOpen={(name) => void panel.openNamed(name)} />
        <GuidanceSelectionView selection={panel.guidance} onToggle={(part, name) => void panel.toggleGuidance(part, name)} onSelectFidelity={(fidelity, isSelected) => void panel.selectFidelity(fidelity, isSelected)} />
      </div>
      <div className="guidance-panel-bar">
        <PaneTogglesView panes={panel.panes ?? []} onTurn={(kind, isOn) => void panel.turnPaneOn(kind, isOn)} />
        {panel.patterns?.choices ? <PatternTogglesView patterns={panel.patterns.choices} onToggle={(pattern) => void panel.togglePattern(pattern)} onAddFolder={() => void panel.addPatternFolder()} /> : null}
      </div>
      {panel.failure ? <p className="guidance-panel-failure" role="alert">{panel.failure}</p> : null}
    </header>
  );
}
