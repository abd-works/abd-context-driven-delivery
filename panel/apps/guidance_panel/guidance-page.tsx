import { useEffect, useMemo, useReducer, type ReactNode } from 'react';
import { PanesView } from '@panes-app/panes-view';
import { RefusedEntriesKeptBy } from '@cdd/harness/graph/node-view';
import { reasonOf } from '@cdd/cdd-page-failures';
import { isBrowserNotice } from './browser-notices';

import { ContentViewerPane } from '../content_viewer/content-viewer-pane';
import { FileExplorerPane } from '../file_explorer/file-explorer-pane';
import { GuidancePanelView } from './guidance-panel-view';
import { FailuresPaneView } from './failures-pane-view';
import { KnowledgeGraphPane } from '../knowledge_graph/KnowledgeGraphPane';
import { failures, panel } from './page';
import { NodeEditorPane } from '../node_editor/node-editor-pane';
import { look } from './page-look';
import { PaneErrorBoundary } from './pane-error-boundary';
import { StoryUiPane } from './story-ui/story-ui-pane';
import { RightPanel } from './right-panel';
import { RightPanelView } from './right-panel-view';
import { useSessionFiles } from './session-files';
import { SessionCommentsContext } from './shared/files/node-comment-view';
import { ToastsView } from './shared/files/toasts-view';
import type { FilesPage } from './shared/files/files-page';
import { useFilesState } from './shared/files/use-files-state';
import './guidance-page.css';

// The first lines of where a failure was thrown, so the chat that fixes it finds the call that did not catch it.
const stackOf = (reason: unknown): string => (reason instanceof Error ? (reason.stack ?? '').split('\n').slice(0, 4).join(' | ') : 'an unknown place');

const UNCAUGHT = 'An uncaught failure in the guidance page';

// The page of the master app: the guidance panel across the top, the panes that are on below it, each UI drawn from
// its own folder here, and the right panel beside them while it shows a report. Every pane is handed the session's one
// comments (SessionCommentsContext), so a node any pane draws takes a comment, and the panel sends and clears them all. It lives in a component module, not in main.tsx, so a change to the panel or the api is swapped
// in here while the page runs; main.tsx run a second time would make a second React root on the same element, and the two
// remove each other's nodes.
export function GuidancePage() {
  const [, redraw] = useReducer((count: number) => count + 1, 0);
  useEffect(() => panel.onChanged(redraw), []);
  useEffect(() => {
    // A return to the window reads nothing, the same in every pane: only an edit moving the change log or a choice moving
    // the guidance version changes what the page shows, and the page already waits on both (card b4ff53a63098).
    void panel.open();
    return panel.panelFixSending.watch();
  }, []);
  // A failure the page met while no chat was chosen for messages goes to the chat a person then chooses.
  useEffect(() => failures.followChosenChat(panel.panelFixSending.client), []);
  useUncaughtFailures();
  // While another session opens no UI is drawn, so each leaves the session before on the checkout it worked in.
  const session = panel.opening ? null : panel.session;
  const files = useSessionFiles(panel);
  const shownFiles = session ? files : null;
  const rightPanel = useMemo(() => (shownFiles ? new RightPanel(shownFiles) : null), [shownFiles]);
  return (
    <div className="guidance-page">
      <GuidancePanelView panel={panel} rightPanel={rightPanel} comments={shownFiles?.sessionComments ?? null} look={look} failures={failures} files={shownFiles} />
      <div className="guidance-page-body">
        <SessionCommentsContext.Provider value={shownFiles?.sessionComments ?? null}>
          <PanesOfFiles files={shownFiles}>
            <PanesView panes={panel.panes.shown} uis={session && files ? paneUis(`${session.root}:${session.name}`, panel.selection.practicesOn, panel.patterns.shown?.on ?? null, panel.selection.graphFilter, panel.selection.graphCounted, panel.selection.guidance?.shows_scenarios ?? true, files, (practice) => void rightPanel?.openPractice(practice, panel.selection.fidelitiesCountedOf(practice))) : null} onMakeParent={(kind, isParent) => void panel.panes.makeParent(kind, isParent)} onTurnOff={(kind) => void panel.panes.turnOn(kind, false)} />
          </PanesOfFiles>
        </SessionCommentsContext.Provider>
        <RightPanelView panel={rightPanel} files={shownFiles} />
        <FailuresPaneView failures={failures} files={shownFiles} />
      </div>
      {shownFiles ? <ToastsView page={shownFiles} /> : null}
    </div>
  );
}

// The panes, every node view in them keeping a refused entry by the page's files (FilesPage.refusedEntries), once for
// the page; the Story UI keeps its own inside, since its map sends through a sending of its own.
function PanesOfFiles({ files, children }: { files: FilesPage | null; children: ReactNode }) {
  return files ? <RefusedEntriesKeptBy entries={files.refusedEntries}>{children}</RefusedEntriesKeptBy> : <>{children}</>;
}

// The UI of each pane the app has, by the pane's kind, on the session open in the page. A UI is made anew for another
// session, so nothing of the session before stays in it.
function paneUis(session: string, practicesOn: string | null, patternsOn: string | null, graphFilter: string | null, graphCounted: string | null, scenariosShown: boolean, files: FilesPage, openViolations: (practice: string) => void): Record<string, ReactNode> {
  const bounded = (title: string, ui: ReactNode) => (
    <PaneErrorBoundary key={session} title={title} failed={failures.fail}>
      {ui}
    </PaneErrorBoundary>
  );
  return {
    'story-ui': bounded('Story UI', <StoryUiPane failures={failures} scenariosShown={scenariosShown} changes={files.changes} look={look} sync={files.storyUiSync} nodes={files.nodes} />),
    'knowledge-graph': bounded('Knowledge Graph', <KnowledgeGraphOfPage practicesOn={practicesOn} patternsOn={patternsOn} graphFilter={graphFilter} graphCounted={graphCounted} files={files} openViolations={openViolations} />),
    'file-explorer': bounded('File Explorer', <FileExplorerPane page={files} />),
    'content-viewer': bounded('Content Viewer', <ContentViewerPane page={files} />),
    'node-editor': bounded('Node Editor', <NodeEditorPane nodes={files.nodes} sync={files.editorSync} />),
  };
}

// The Knowledge Graph on the page's files: it reads the page's session for the files the page lists, the nodes chosen
// are the page's, and it shows the rules the guidance panel has on, as the File Explorer's graph list does, and reads
// its trees again when what the panel counts changes (graphCounted), so its counts stand beside the chips. Its Retry reads
// again only what the panel has not answered (readMissingChoice); why it did not answer shows on the error icon. A press on a
// count in its tree opens that practice's violations over every fidelity the panel counts in the right panel.
function KnowledgeGraphOfPage({ practicesOn, patternsOn, graphFilter, graphCounted, files, openViolations }: { practicesOn: string | null; patternsOn: string | null; graphFilter: string | null; graphCounted: string | null; files: FilesPage; openViolations: (practice: string) => void }) {
  useFilesState(files);
  return <KnowledgeGraphPane practicesOn={practicesOn} patternsOn={patternsOn} nodeFilter={graphFilter} rulesCounted={graphCounted} rulesShownOf={(entry) => files.graph.rules.shownOn(entry)} nodes={files.nodes} tree={files.tree} session={files.session} paths={files.graph.paths} isListingFiles={files.graph.isListingFiles} onAskPanelAgain={() => void panel.readMissingChoice()} onOpenViolations={openViolations} />;
}

// A failure nothing caught is shown on the page and sent to the chat that opened it.
function useUncaughtFailures(): void {
  useEffect(() => {
    const onError = (event: ErrorEvent) => isBrowserNotice(event) || failures.fail(`The guidance page failed: ${reasonOf(event.error ?? event.message)}`, UNCAUGHT);
    const onRejection = (event: PromiseRejectionEvent) => failures.fail(`The guidance page failed: ${reasonOf(event.reason)}`, `${UNCAUGHT}; it was thrown at ${stackOf(event.reason)}`);
    window.addEventListener('error', onError);
    window.addEventListener('unhandledrejection', onRejection);
    return () => {
      window.removeEventListener('error', onError);
      window.removeEventListener('unhandledrejection', onRejection);
    };
  }, []);
}
