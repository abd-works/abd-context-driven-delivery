import { useEffect, useRef, useState } from 'react';
import type { Held } from './held';
import { LOADING_GRAPH } from '@guidance-panel/shared/graph/query-progress';
import { ServerProgress, type ProgressTold } from '@cdd/cdd-browser-api';
import type { TreeReadStatus } from '@cdd/harness/graph/tree-read-shown';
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

// How the pane shows its whole reads of the trees (TreeReadsShown): reading, with the progress log begun again; what each
// said; a failure on the page's failures, one a later read overtook told as such; and the read's end.
export function readStatusOf(status: () => LoadStatus): TreeReadStatus {
  return {
    begin: (label) => {
      status().begin(label);
      status().clearLog();
    },
    say: (said) => status().say(said),
    failed: (cause, isOvertaken) => (isOvertaken ? failures.fail(reasonOf(cause), `Loading the graph of ${api.project}, a load the page has since started again`) : status().failed(cause, `Loading the graph of ${api.project}`)),
    end: () => status().end(),
  };
}

// What the pane does with the cdd server's progress while it shows a load or a wait: the newest step in its log and as
// its label, a read that failed in its log, and reads that kept failing told on the page's failures.
export function progressToldTo(status: Pick<LoadStatus, 'logLine'>): ProgressTold {
  return {
    newest: (log) => status.logLine(log[log.length - 1]!, true),
    failed: (cause) => status.logLine(`error: Progress check failed: ${reasonOf(cause)}`, false),
    failingLong: (cause) => failures.fail(`The Graph app did not read the cdd server's progress: ${reasonOf(cause)}`, 'Reading the progress of the cdd server while the page shows'),
  };
}

// Follow the cdd server's progress into status's log while isShown, the pane showing a load or a wait, since the log is
// drawn nowhere else (ServerProgress, the one place a page reads it): none while the pane shows no load, and none on a
// timer while the page is hidden. Before, the pane read it every 400 ms for as long as it was open, about 150 calls a
// minute on a still page (card 17d7688e8ff0).
export function useServerProgress(status: LoadStatus, isShown: boolean): void {
  const statusNow = useRef(status);
  statusNow.current = status;
  useEffect(() => {
    if (!isShown) return;
    const told = progressToldTo({ logLine: (line, labels) => statusNow.current.logLine(line, labels) });
    const progress = new ServerProgress(api, told, PROGRESS_READ_MS);
    progress.start();
    return () => progress.stop();
  }, [isShown]);
}
