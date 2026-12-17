import { useEffect, useReducer, useSyncExternalStore } from 'react';

import type { GraphFailures } from './knowledge-graph/graph/graph-failures';
import { FailureBandView, RepeatCount } from './shared/files/failure-band-view';
import type { FilesPage } from './shared/files/files-page';
import type { FilesState } from './shared/files/files-state';

const NO_FILES = { subscribe: () => () => undefined, state: null };

// The colour of how far the newest failure's fix has come: red until the chat reports fixing it, then yellow, then green.
export type FailureTone = 'red' | 'yellow' | 'green';

// What the page holds of its failures for the error icon and its list: the words of each, newest last, the tone of the
// newest, whether the person opened the list, and the files' state the list draws its own failures from.
export type ShownFailures = { words: string[]; tone: FailureTone; isListOpen: boolean; filesState: FilesState | null };

// Every failure the page met, the guidance panel's, a pane's and the files', read again each time one changes.
export function useShownFailures(failures: GraphFailures, files: FilesPage | null): ShownFailures {
  const [, changed] = useReducer((count: number) => count + 1, 0);
  useEffect(() => failures.onChange(changed), [failures]);
  const filesState = useSyncExternalStore((files?.store ?? NO_FILES).subscribe, () => (files?.store.state ?? null) as FilesState | null);
  const filesFailures = filesState?.failures ?? [];
  const words = [...(filesState?.problem ? [filesState.problem] : []), ...(filesState?.serverUpdated ? [filesState.serverUpdated] : []), ...filesFailures.map((shown) => shown.failure), ...failures.shown.map((shown) => shown.failure)];
  const newestFix = failures.shown.length ? '' : (filesFailures[filesFailures.length - 1]?.reported?.state ?? '');
  const tone: FailureTone = newestFix === 'fixing' ? 'yellow' : newestFix ? 'green' : 'red';
  return { words, tone, isListOpen: failures.isListOpen, filesState };
}

// The failure list, the right-most column of the page, opened from the guidance panel's error icon and closed with ✕:
// every failure the page met, the guidance panel's, a pane's and the files', each with ✕ to take it off, and the files'
// with Fix, which sends the failure with its most common causes to the chat. No window draws a failure itself; the icon
// tells of it and this list shows it (the person, 2026-12-17: "you need to notify the icon on the panel and hover to see
// details, and click to see error list"). It draws nothing until the icon opens it, nor while nothing failed.
export function FailuresPaneView({ failures, files }: { failures: GraphFailures; files: FilesPage | null }) {
  const shown = useShownFailures(failures, files);
  const { filesState } = shown;
  if (!shown.isListOpen || !shown.words.length) return null;
  return (
    <aside className="failures-pane" aria-label="Failures">
      <header className="failures-pane-head">
        Failures
        <button type="button" className="failures-pane-close" aria-label="Close" title="Close the failure list" onClick={() => failures.closeList()}>
          ✕
        </button>
      </header>
      {failures.shown.length || filesState?.problem ? (
        <ul className="failure-band">
          {filesState?.problem ? <FailureLineView failure={filesState.problem} onDismiss={() => files?.dismissProblem()} /> : null}
          {failures.shown.map((pageFailure) => (
            <FailureLineView key={pageFailure.failure} failure={pageFailure.failure} count={pageFailure.count} onDismiss={() => failures.dismiss(pageFailure.failure)} />
          ))}
        </ul>
      ) : null}
      {files ? <FailureBandView page={files} /> : null}
    </aside>
  );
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
