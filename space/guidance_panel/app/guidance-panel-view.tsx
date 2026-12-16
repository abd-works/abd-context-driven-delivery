import { GuidanceSelectionView } from '@session-practices/guidance-selection-view';
import { PaneTogglesView } from '@panes-app/pane-toggles-view';
import { SessionsView } from '@session-app/sessions-view';

import { FixSendingView } from './files-choices-view';
import type { GuidancePanel } from './guidance-panel';
import type { RightPanel } from './right-panel';
import { PatternTogglesView } from './pattern-toggles-view';
import type { FilesPage } from './shared/files/files-page';

// The guidance panel, across the top of the page: the repository and its open session, the stages, practices and
// formats the session works on, which files every pane shows and which rules, each collection's count opening its
// violations in the right panel, a switch for each pane, and on its last line where fixes go. Each part is drawn by its
// own object's view; files and the right panel are null while no session is open.
export function GuidancePanelView({ panel, files, rightPanel }: { panel: GuidancePanel; files: FilesPage | null; rightPanel: RightPanel | null }) {
  return (
    <header className="guidance-panel" aria-label="Guidance panel">
      <div className="guidance-panel-head">
        <SessionsView session={panel.session} names={panel.session ? panel.sessions.names : []} opening={panel.opening} onOpen={(name) => void panel.openNamed(name)} />
        <GuidanceSelectionView selection={panel.guidance} onToggle={(part, name) => void panel.toggleGuidance(part, name)} onOpenViolations={(practice, fidelity) => void rightPanel?.openReport(practice, fidelity)} />
      </div>
      <div className="guidance-panel-bar">
        <PaneTogglesView panes={panel.panes ?? []} onTurn={(kind, isOn) => void panel.turnPaneOn(kind, isOn)} />
        {panel.patterns?.choices ? <PatternTogglesView patterns={panel.patterns.choices} onToggle={(pattern) => void panel.togglePattern(pattern)} onAddFolder={() => void panel.addPatternFolder()} /> : null}
      </div>
      {files ? (
        <div className="guidance-panel-sending">
          <FixSendingView page={files} />
        </div>
      ) : null}
      {panel.failure ? <p className="guidance-panel-failure" role="alert">{panel.failure}</p> : null}
    </header>
  );
}
