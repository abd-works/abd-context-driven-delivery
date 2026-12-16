import { GuidanceSelectionView } from '@session-practices/guidance-selection-view';
import { PaneTogglesView } from '@panes-app/pane-toggles-view';
import { FixSendingView } from '@session-app/fix-sending-view';
import { SessionsView } from '@session-app/sessions-view';

import type { GuidancePanel } from './guidance-panel';
import type { RightPanel } from './right-panel';
import { LookToggleView } from './look-toggle-view';
import type { PageLook } from './shared/page-look';
import { PatternTogglesView } from './pattern-toggles-view';
import { WordmarkView } from './wordmark-view';

// The guidance panel, across the top of the page: the repository and its open session, the abd.works wordmark titled
// CDD Interface at the top right, the stages, practices and
// formats the session works on, the one theme toggle for every pane, which files every pane shows and which rules, each collection's count opening its
// violations in the right panel, a switch for each pane, and on its last line where every window's messages go: Send
// directly and the chat chosen for them. Each part is drawn by its own object's view; the right panel is null while no
// session is open.
export function GuidancePanelView({ panel, rightPanel, look }: { panel: GuidancePanel; rightPanel: RightPanel | null; look: PageLook }) {
  return (
    <header className="guidance-panel" aria-label="Guidance panel">
      <div className="guidance-panel-head">
        <SessionsView session={panel.session} names={panel.session ? panel.sessionNames : []} opening={panel.opening} onOpen={(name) => void panel.openNamed(name)} />
        <GuidanceSelectionView selection={panel.guidance} onToggle={(part, name) => void panel.toggleGuidance(part, name)} onOpenViolations={(practice, fidelity) => void rightPanel?.openReport(practice, fidelity)} />
        <WordmarkView look={look} />
      </div>
      <div className="guidance-panel-bar">
        <PaneTogglesView panes={panel.panes ?? []} onTurn={(kind, isOn) => void panel.turnPaneOn(kind, isOn)} />
        {panel.patterns?.choices ? <PatternTogglesView patterns={panel.patterns.choices} onToggle={(pattern) => void panel.togglePattern(pattern)} onAddFolder={() => void panel.addPatternFolder()} /> : null}
      </div>
      <div className="guidance-panel-sending">
        <LookToggleView look={look} />
        <FixSendingView fixSending={panel.fixSending} onChoose={(chat) => void panel.chooseChat(chat)} onTurn={(isOn) => void panel.sendDirectly(isOn)} />
      </div>
      {panel.failure ? <p className="guidance-panel-failure" role="alert">{panel.failure}</p> : null}
    </header>
  );
}
