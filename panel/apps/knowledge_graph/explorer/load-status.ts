import { useEffect, useRef, useState } from 'react';
import type { Held } from './held';
import { LOADING_GRAPH } from '@guidance-panel/shared/graph/query-progress';
import type { CddProgress } from '@cdd/cdd-shared';
import { DOCUMENT_SHOWN, ReadInTurn, type PageShown } from '@cdd/cdd-browser-api';
import { reasonOf } from '@cdd/cdd-page-failures';
import { api } from '../graph/graph-page';
import { failures } from '@guidance-panel/shared/page-failures';

// How long the pane waits after one read of the cdd server's progress answers before the next, while it shows a load.
export const PROGRESS_READ_MS = 400;

interface LoadStatusState {
  loading: Held<boolean>;
  label: Held<string>;
  log: Held<string[]>;
  // What the last load said it did.
  said: Held<string>;
  // Whether a load runs now, read by the progress loop, which outlives the render that started it.
  loadingNow: { current: boolean };
  // How many reads of the trees are under way: a load and a read again for a new choice can overlap, and the pane shows
  // it is reading until the last of them ends.
  reads: { current: number };
}

// What the graph pane says about the load in progress: whether one runs, its label and the steps the server reported.
// A failure is never said in the pane: it goes to the page's failures, which the guidance panel's error icon tells of.
export class LoadStatus {
  constructor(private readonly state: LoadStatusState) {}

  get loading(): boolean {
    return this.state.loading[0];
  }

  get label(): string {
    return this.state.label[0];
  }

  get log(): string[] {
    return this.state.log[0];
  }

  // What the last load said it did, such as which files are not read yet; empty until a load ends.
  get said(): string {
    return this.state.said[0];
  }

  // Whether a load runs now, read by code that outlives the render that made this status.
  get loadingNow(): boolean {
    return this.state.loadingNow.current;
  }

  // A load or a read of the trees again starts: the pane shows label. What the last read said stays until this one says,
  // so the line above the tree keeps its words and its place.
  begin(label: string = LOADING_GRAPH): void {
    this.state.reads.current += 1;
    this.state.loadingNow.current = true;
    this.state.loading[1](true);
    this.state.label[1](label);
  }

  say(message: string): void {
    this.state.said[1](message);
  }

  // A read begun ends; the pane stops showing it is reading once every read begun has ended.
  end(): void {
    this.state.reads.current = Math.max(0, this.state.reads.current - 1);
    if (this.state.reads.current > 0) return;
    this.state.loadingNow.current = false;
    this.state.loading[1](false);
  }

  clearLog(): void {
    this.state.log[1]([]);
  }

  // The newest line of the server's progress, added to the log once, and shown as the label while the graph loads.
  logLine(line: string, labels: boolean): void {
    this.state.log[1]((current) => (current[current.length - 1] === line ? current : [...current, line]));
    if (labels && this.state.loadingNow.current) this.state.label[1](line);
  }

  // A failure of an operation of the graph pane: put on the guidance panel's error icon and sent to the opening chat.
  failed(cause: unknown, context: string): void {
    failures.fail(reasonOf(cause), context);
  }
}

export function useLoadStatus(): LoadStatus {
  const reads = useRef(0);
  const loadingNow = useRef(false);
  const loading = useState(false);
  loadingNow.current = reads.current > 0;
  return new LoadStatus({ loading, label: useState(LOADING_GRAPH), log: useState<string[]>([]), said: useState(''), loadingNow, reads });
}

// How long reads of the cdd server's progress must keep failing before the page reports it: one read that the server
// did not answer in time says nothing, and the next read works.
export const PROGRESS_FAILING_REPORT_MS = 10_000;

// The page's reads of the cdd server's progress. A read that fails goes to the log; failing reads that go on for
// PROGRESS_FAILING_REPORT_MS are reported as one failure of the page, and a read that answers starts the count again.
export class ProgressReads {
  private failingSince: number | null = null;

  constructor(
    private readonly status: LoadStatus,
    private readonly now: () => number = Date.now,
  ) {}

  // Whether the server answered.
  async read(): Promise<boolean> {
    try {
      const steps = (await api.post<CddProgress[]>('/cdd/progress', {})) ?? [];
      this.failingSince = null;
      const newest = steps[steps.length - 1]?.message;
      if (newest) this.status.logLine(newest, true);
      return true;
    } catch (cause) {
      this.status.logLine(`error: Progress check failed: ${reasonOf(cause)}`, false);
      this.failingSince ??= this.now();
      if (this.now() - this.failingSince < PROGRESS_FAILING_REPORT_MS) return false;
      failures.fail(`The Graph app did not read the cdd server's progress: ${reasonOf(cause)}`, 'Reading the progress of the cdd server while the page shows');
      return false;
    }
  }
}

// The pane's following of the cdd server's progress: only while the pane shows a load or a wait, since the log is drawn
// nowhere else, one read out at a time, the next PROGRESS_READ_MS after it answers, longer after each that fails, and
// none on a timer while the page is hidden (ReadInTurn). Before, the pane read it every 400 ms for as long as it was open,
// about 150 calls a minute on a still page (card 17d7688e8ff0).
export class ProgressFollowed {
  private reading: ReadInTurn | null = null;

  constructor(
    private readonly reads: ProgressReads,
    private readonly page: PageShown = DOCUMENT_SHOWN,
  ) {}

  // The pane shows a load or a wait, or shows one no longer.
  shown(isShown: boolean): void {
    if (isShown === (this.reading !== null)) return;
    this.reading?.stop();
    this.reading = isShown ? new ReadInTurn(() => this.reads.read(), PROGRESS_READ_MS, undefined, this.page) : null;
    void this.reading?.asked();
  }
}

// Follow the cdd server's progress into status's log while isShown, the pane showing a load or a wait.
export function useServerProgress(status: LoadStatus, isShown: boolean): void {
  const followed = useRef<ProgressFollowed | null>(null);
  followed.current ??= new ProgressFollowed(new ProgressReads(status));
  useEffect(() => {
    followed.current?.shown(isShown);
  }, [isShown]);
  useEffect(() => () => followed.current?.shown(false), []);
}
