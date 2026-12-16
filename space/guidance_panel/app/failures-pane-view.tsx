import { useEffect, useState, useSyncExternalStore } from 'react';

import type { GraphFailures, ShownPageFailure } from './knowledge-graph/graph/graph-failures';
import { FailureBandView, RepeatCount } from './shared/files/failure-band-view';
import type { FilesPage } from './shared/files/files-page';
import type { FilesState } from './shared/files/files-state';

const NO_FILES = { subscribe: () => () => undefined, state: null };

// The failure pane, the right-most column of the page: every failure the page met, the guidance panel's, a pane's and
// the files', each with ✕ to take it off, and the files' with Fix, which sends the failure with its most common causes to
// the chat. It is the one place the page shows a failure: no line or band at the top of the panel or of a pane says one
// (the person, 2026-12-16: "panels should not display failures on the top panel and right most failure panel does
// that"). It draws nothing while nothing failed.
export function FailuresPaneView({ failures, files }: { failures: GraphFailures; files: FilesPage | null }) {
  const pageFailures = usePageFailures(failures);
  const filesState = useSyncExternalStore((files?.store ?? NO_FILES).subscribe, () => (files?.store.state ?? null) as FilesState | null);
  const hasFiles = Boolean(filesState && (filesState.problem || filesState.failures.length || filesState.serverUpdated));
  if (!pageFailures.length && !hasFiles) return null;
  return (
    <aside className="failures-pane" aria-label="Failures">
      <header className="failures-pane-head">Failures</header>
      {pageFailures.length || filesState?.problem ? (
        <ul className="failure-band">
          {filesState?.problem ? <FailureLineView failure={filesState.problem} onDismiss={() => files?.dismissProblem()} /> : null}
          {pageFailures.map((shown) => (
            <FailureLineView key={shown.failure} failure={shown.failure} count={shown.count} onDismiss={() => failures.dismiss(shown.failure)} />
          ))}
        </ul>
      ) : null}
      {files ? <FailureBandView page={files} /> : null}
    </aside>
  );
}

function usePageFailures(failures: GraphFailures): ShownPageFailure[] {
  const [shown, setShown] = useState(failures.shown);
  useEffect(() => failures.onChange(setShown), [failures]);
  return shown;
}

// One failure, how many times the page met it, and the ✕ that takes it off the pane.
function FailureLineView({ failure, count = 1, onDismiss }: { failure: string; count?: number; onDismiss: () => void }) {
  return (
    <li className="failure-fix" role="alert">
      <div className="failure-fix-line">
        <span className="failure-fix-said">
          <span className="failure-fix-failure">{failure}</span>
          <RepeatCount count={count} />
        </span>
        <button type="button" className="failure-fix-dismiss" aria-label="Dismiss this failure" title="Take this failure off the page" onClick={onDismiss}>
          ✕
        </button>
      </div>
    </li>
  );
}
