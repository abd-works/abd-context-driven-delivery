import { useEffect, useReducer, type ReactNode } from 'react';
import { PanesView } from '@panes-app/panes-view';
import { reasonOf } from '@cdd/cdd-page-failures';

import { GuidancePanelView } from './guidance-panel-view';
import { FailureToasts } from './knowledge-graph/graph/FailureToasts';
import { KnowledgeGraphPane } from './knowledge-graph/KnowledgeGraphPane';
import { failures, panel } from './page';
import { PaneErrorBoundary } from './pane-error-boundary';
import './guidance-page.css';

const UNCAUGHT = 'An uncaught failure in the guidance page';

// The page of the master app: the guidance panel across the top and the panes that are on below it, each UI drawn from
// its own folder here. It lives in a component module, not in main.tsx, so a change to the panel or the api is swapped
// in here while the page runs; main.tsx run a second time would make a second React root on the same element, and the two
// remove each other's nodes.
export function GuidancePage() {
  const [, redraw] = useReducer((count: number) => count + 1, 0);
  useEffect(() => panel.onChanged(redraw), []);
  useEffect(() => {
    void panel.open();
    const comeBack = () => void panel.refresh();
    window.addEventListener('focus', comeBack);
    return () => window.removeEventListener('focus', comeBack);
  }, []);
  useUncaughtFailures();
  // While another session opens no UI is drawn, so each leaves the session before on the checkout it worked in.
  const session = panel.opening ? null : panel.session;
  return (
    <div className="guidance-page">
      <GuidancePanelView panel={panel} />
      <PanesView panes={panel.panes} uis={session ? paneUis(session.root, session.name, panel.practicesOn) : null} onTurnOff={(kind) => void panel.turnPaneOn(kind, false)} />
      <FailureToasts failures={failures} />
    </div>
  );
}

// The UI of each pane the app has, by the pane's kind, on the session open in the page. A UI is made anew for another
// session, so nothing of the session before stays in it.
function paneUis(root: string, session: string, practicesOn: string | null): Record<string, ReactNode> {
  return {
    'knowledge-graph': (
      <PaneErrorBoundary key={`${root}:${session}`} title="Knowledge Graph" failed={failures.fail}>
        <KnowledgeGraphPane practicesOn={practicesOn} />
      </PaneErrorBoundary>
    ),
  };
}

// A failure nothing caught is shown on the page and sent to the chat that opened it.
function useUncaughtFailures(): void {
  useEffect(() => {
    const onError = (event: ErrorEvent) => failures.fail(`The guidance page failed: ${reasonOf(event.error ?? event.message)}`, UNCAUGHT);
    const onRejection = (event: PromiseRejectionEvent) => failures.fail(`The guidance page failed: ${reasonOf(event.reason)}`, UNCAUGHT);
    window.addEventListener('error', onError);
    window.addEventListener('unhandledrejection', onRejection);
    return () => {
      window.removeEventListener('error', onError);
      window.removeEventListener('unhandledrejection', onRejection);
    };
  }, []);
}
