import { useEffect, useRef, useState } from 'react';
import type { Held } from './held';
import { LOADING_GRAPH } from '../../shared/graph/query-progress';
import type { CddProgress } from '@cdd/cdd-shared';
import { reasonOf } from '@cdd/cdd-page-failures';
import { api, failures } from '../graph/graph-page';

// How often the page reads the cdd server's progress while it shows.
const PROGRESS_READ_MS = 400;

interface LoadStatusState {
  loading: Held<boolean>;
  label: Held<string>;
  log: Held<string[]>;
  error: Held<string>;
  // What the last load said it did.
  said: Held<string>;
  // Whether a load runs now, read by the progress loop, which outlives the render that started it.
  loadingNow: { current: boolean };
  // How many reads of the trees are under way: a load and a read again for a new choice can overlap, and the pane shows
  // it is reading until the last of them ends.
  reads: { current: number };
}

// What the graph pane says about the load in progress: whether one runs, its label, the steps the server reported,
// and the error the last operation failed with.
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

  get error(): string {
    return this.state.error[0];
  }

  // What the last load said it did, such as which files are not read yet; empty until a load ends.
  get said(): string {
    return this.state.said[0];
  }

  // Whether a load runs now, read by code that outlives the render that made this status.
  get loadingNow(): boolean {
    return this.state.loadingNow.current;
  }

  // A load or a read of the trees again starts: the pane shows label, and what the last read said or failed with goes.
  begin(label: string = LOADING_GRAPH): void {
    this.state.reads.current += 1;
    this.state.loadingNow.current = true;
    this.state.loading[1](true);
    this.state.label[1](label);
    this.state.error[1]('');
    this.state.said[1]('');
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

  // A failure of an operation the graph pane shows: kept in the pane, and shown and sent to the opening chat.
  failed(cause: unknown, context: string): void {
    this.state.error[1](reasonOf(cause));
    failures.fail(reasonOf(cause), context);
  }
}

export function useLoadStatus(): LoadStatus {
  const reads = useRef(0);
  const loadingNow = useRef(false);
  const loading = useState(false);
  loadingNow.current = reads.current > 0;
  return new LoadStatus({ loading, label: useState(LOADING_GRAPH), log: useState<string[]>([]), error: useState(''), said: useState(''), loadingNow, reads });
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

  async read(): Promise<void> {
    try {
      const steps = (await api.post<CddProgress[]>('/cdd/progress', {})) ?? [];
      this.failingSince = null;
      const newest = steps[steps.length - 1]?.message;
      if (newest) this.status.logLine(newest, true);
    } catch (cause) {
      this.status.logLine(`error: Progress check failed: ${reasonOf(cause)}`, false);
      this.failingSince ??= this.now();
      if (this.now() - this.failingSince < PROGRESS_FAILING_REPORT_MS) return;
      failures.fail(`The Graph app did not read the cdd server's progress: ${reasonOf(cause)}`, 'Reading the progress of the cdd server while the page shows');
    }
  }
}

// Read the cdd server's progress every PROGRESS_READ_MS while the page shows, into status's log.
export function useServerProgress(status: LoadStatus): void {
  useEffect(() => {
    let stop = false;
    const reads = new ProgressReads(status);
    void (async () => {
      while (!stop) {
        await reads.read();
        await new Promise((resolve) => setTimeout(resolve, PROGRESS_READ_MS));
      }
    })();
    return () => {
      stop = true;
    };
  }, []);
}
