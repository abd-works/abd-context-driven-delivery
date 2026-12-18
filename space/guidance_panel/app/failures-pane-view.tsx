import { useEffect, useReducer, useSyncExternalStore } from 'react';

import type { GraphFailures, ShownPageFailure } from './knowledge-graph/graph/graph-failures';
import { CopyForAiButton, FailureBandView, FixStageGlyph, RepeatCount, stageLookOf, type FailureTone } from './shared/files/failure-band-view';
import type { ShownFailure } from './shared/files/failure-fixes';
import type { FilesPage } from './shared/files/files-page';
import type { FilesState } from './shared/files/files-state';

const NO_FILES = { subscribe: () => () => undefined, state: null };

// What the page holds of its failures for the error icon and its list: the words of each, newest last, the tone of the
// newest, whether the person opened the list, and the files' state the list draws its own failures from.
export type ShownFailures = { words: string[]; tone: FailureTone; isListOpen: boolean; filesState: FilesState | null };

// The colour of the newest failure the page met, its own or its files', at the stage the chat reported of its fix.
export function newestTone(pageFailures: ShownPageFailure[], filesFailures: ShownFailure[]): FailureTone {
  const looks = [...pageFailures.map((shown) => ({ met: shown.met, look: stageLookOf(shown.fixStage) })), ...filesFailures.map((shown) => ({ met: shown.met, look: stageLookOf(shown.reported?.state ?? '', shown.fix === 'sent') }))];
  const newest = looks.reduce<(typeof looks)[number] | null>((latest, each) => (!latest || each.met > latest.met ? each : latest), null);
  return newest?.look.tone ?? 'red';
}

// Every failure the page met, the guidance panel's, a pane's and the files', read again each time one changes. Once the
// last of them goes the list is closed, so the next failure shows on the icon alone until the person presses it.
export function useShownFailures(failures: GraphFailures, files: FilesPage | null): ShownFailures {
  const [, changed] = useReducer((count: number) => count + 1, 0);
  useEffect(() => failures.onChange(changed), [failures]);
  const filesState = useSyncExternalStore((files?.store ?? NO_FILES).subscribe, () => (files?.store.state ?? null) as FilesState | null);
  const filesFailures = filesState?.failures ?? [];
  const words = [...(filesState?.problem ? [filesState.problem] : []), ...(filesState?.serverUpdated ? [filesState.serverUpdated] : []), ...filesFailures.map((shown) => shown.failure), ...failures.shown.map((shown) => shown.failure)];
  useEffect(() => {
    if (!words.length) failures.closeList();
  }, [failures, words.length]);
  return { words, tone: newestTone(failures.shown, filesFailures), isListOpen: failures.isListOpen, filesState };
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
          {filesState?.problem ? <FailureLineView failure={filesState.problem} failures={failures} onDismiss={() => files?.dismissProblem()} /> : null}
          {/* The newest failure on top, as FailureDashboardView.dc.html lists them; failures.shown keeps the order met. */}
          {[...failures.shown].reverse().map((pageFailure) => (
            <FailureLineView key={pageFailure.failure} failure={pageFailure.failure} count={pageFailure.count} fixStage={pageFailure.fixStage} failures={failures} onDismiss={() => failures.dismiss(pageFailure.failure)} />
          ))}
        </ul>
      ) : null}
      {files ? <FailureBandView page={files} /> : null}
    </aside>
  );
}

// One failure in the colour of how far its fix has come, with its glyph, how many times the page met it, Copy for AI,
// and the ✕ that takes it off the pane.
function FailureLineView({ failure, count = 1, fixStage = '', failures, onDismiss }: { failure: string; count?: number; fixStage?: string; failures: GraphFailures; onDismiss: () => void }) {
  const look = stageLookOf(fixStage);
  return (
    <li className={`failure-fix is-tone-${look.tone}`} role="alert" data-tone={look.tone}>
      <div className="failure-fix-line">
        <FixStageGlyph look={look} />
        <span className="failure-fix-said">
          <span className="failure-fix-failure">{failure}</span>
          <RepeatCount count={count} />
        </span>
        <CopyForAiButton failure={failure} failed={failures.fail} />
        <button type="button" className="failure-fix-dismiss" aria-label="Dismiss this failure" title="Take this failure off the page" onClick={onDismiss}>
          ✕
        </button>
      </div>
    </li>
  );
}
