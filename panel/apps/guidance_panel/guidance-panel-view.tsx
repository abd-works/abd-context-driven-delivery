import { GuidanceSelectionView } from '@session-practices-web/guidance-selection-view';
import { PaneTogglesView } from '@panes-web/pane-toggles-view';
import { FixSendingView } from '@session-web/fix-sending-view';
import { SessionsView } from '@session-web/sessions-view';

import { FailureIconView } from './failure-icon-view';
import type { GuidancePanel } from './guidance-panel';
import type { PageFailureList } from '@cdd/cdd-page-failures';
import type { RightPanel } from './right-panel';
import { LookToggleView } from './look-toggle-view';
import type { PageLook } from './shared/page-look';
import { PatternTogglesView } from './pattern-toggles-view';
import type { FilesPage } from './shared/files/files-page';
import type { SessionComments } from './shared/files/session-comments';
import { SessionCommentsView } from './shared/files/session-comments-view';
import { WordmarkView } from './wordmark-view';

// The guidance panel, across the top of the page: the repository and its open session, the abd.works wordmark titled
// CDD Interface at the top right, the stages, practices and
// formats the session works on, the one theme toggle for every pane, which files every pane shows and each practice's count opening its
// violations in the right panel, a switch for each pane, and on its last line where every window's messages go: Send
// directly and the chat chosen for them, then the comments of every pane, how many are not sent, Send all and Clear
// processed, and the error icon that tells of every window's failures (failures, with the files'). Each part is drawn by its own object's view; the right panel and the comments are null while no session is
// open.
export function GuidancePanelView({ panel, rightPanel, comments, look, failures, files }: { panel: GuidancePanel; rightPanel: RightPanel | null; comments: SessionComments | null; look: PageLook; failures: PageFailureList; files: FilesPage | null }) {
  return (
    <header className="guidance-panel" aria-label="Guidance panel">
      <div className="guidance-panel-head">
        <SessionsView session={panel.session} names={panel.session ? panel.sessionNames : []} opening={panel.opening} onOpen={(name) => void panel.openNamed(name)} />
        <GuidanceSelectionView selection={panel.selection.guidance} onToggle={(part, name) => void panel.selection.toggle(part, name)} onSynch={(format) => void panel.selection.synch(format)} onOpenViolations={(practice) => void rightPanel?.openPractice(practice, panel.selection.fidelitiesCountedOf(practice))} />
        <WordmarkView look={look} />
      </div>
      <div className="guidance-panel-bar">
        <PaneTogglesView panes={panel.panes.shown ?? []} onTurn={(kind, isOn) => void panel.panes.turnOn(kind, isOn)} />
        {panel.patterns.shown?.overlays ? <PatternTogglesView patterns={panel.patterns.shown.overlays} onToggle={(pattern) => void panel.patterns.toggle(pattern)} onAddFolder={() => void panel.patterns.addFolder()} /> : null}
      </div>
      <div className="guidance-panel-sending">
        <LookToggleView look={look} />
        <FixSendingView fixSending={panel.panelFixSending.client} onChoose={(chat) => void panel.panelFixSending.choose(chat)} onTurn={(isOn) => void panel.panelFixSending.sendDirectly(isOn)} />
        {comments ? <SessionCommentsView comments={comments} onShowList={() => rightPanel?.showComments()} /> : null}
        <FailureIconView failures={failures} files={files} />
      </div>
    </header>
  );
}
