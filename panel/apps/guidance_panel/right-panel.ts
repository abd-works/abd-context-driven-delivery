import { useSyncExternalStore } from 'react';
import type { ViolationData } from '@cdd/harness/graph/graph';
import type { ViolationsReportData } from '@cdd/space/session/session';
import { reasonOf } from '@cdd/cdd-page-failures';
import type { CddProgress } from '@cdd/cdd-shared';
import { ReadInTurn } from '@cdd/cdd-browser-api';

import type { FilesPage } from './shared/files/files-page';
import { NOT_SENT, SENT_TO_CHAT, type FixOutcome } from './shared/source/violation-prompt';

// The violations report of one practice over its fidelities as the right panel shows it: what the session answered for
// it (Session.open_report: its title, the violations of the rules each count counts in the files the page lists for its
// fidelity, how many files it read and why any was not), or, while the session reads, none yet; and why the report
// itself was not read, when it was not. A count in the guidance panel opens one fidelity, its shared rules as '', and a
// count in the Knowledge Graph every fidelity the guidance panel counts for the practice.
export type ShownReport = {
  practice: string;
  fidelities: string[];
  answered: ViolationsReportData | null;
  failure: string;
};

// What the right panel shows: a violations report, the session's comments, or nothing.
export type RightPanelShown = ShownReport | 'comments' | null;

// The one column at the right of the guidance page, the whole height under the panel, where a report opens: the
// violations report of the practice and fidelity whose count was pressed, which the session works out, or the list of
// the session's comments, opened from the guidance panel's comment count. It shows one at a time, and closing it gives
// the panes the whole width again.
// How often the panel reads the cdd server's progress while the session reads a report.
const PROGRESS_EVERY_MS = 400;

export class RightPanel {
  private shownNow: RightPanelShown = null;
  private readonly listeners = new Set<() => void>();
  // Which open the report read last, so the answer to a press a later press replaced is not drawn.
  private opened = 0;
  // Each step the cdd server told while the report shown was read, such as the file it reads.
  private logNow: string[] = [];

  constructor(private readonly files: FilesPage) {}

  // What it shows: a violations report, the session's comments, or nothing.
  get shown(): RightPanelShown {
    return this.shownNow;
  }

  // The violations report it shows; none while it shows the comments or nothing.
  get report(): ShownReport | null {
    return this.shownNow === 'comments' ? null : this.shownNow;
  }

  // Each step the cdd server told while the session read the report shown, oldest first.
  get log(): string[] {
    return this.logNow;
  }

  // Whether the session is still reading the report shown.
  get isReading(): boolean {
    const report = this.report;
    return Boolean(report && !report.answered && !report.failure);
  }

  // Shows the session's comments, every one made in any pane, in place of what it showed, as FileComments holds them.
  showComments(): void {
    this.opened += 1;
    this.show('comments');
  }

  // Opens the violations report of practice and fidelity, empty for a practice's shared rules, as the session answers it.
  openReport(practice: string, fidelity: string): Promise<void> {
    return this.openPractice(practice, [fidelity]);
  }

  // Opens the violations of practice over each of fidelities, as a count in the Knowledge Graph opens them: the one
  // report the session answers for them, so the panel lists what the practice's count counts (the person, 2026-12-17:
  // "click from kg should open violation panel!"), and each step the session tells while it reads.
  async openPractice(practice: string, fidelities: string[]): Promise<void> {
    const opening = ++this.opened;
    this.logNow = [];
    this.show({ practice, fidelities, answered: null, failure: '' });
    this.followProgress(opening);
    let answered: ViolationsReportData | null = null;
    let failure = '';
    try {
      answered = await this.files.session.openReport(practice, fidelities);
      if (!answered) failure = 'the session answered no report';
    } catch (cause) {
      failure = reasonOf(cause);
    }
    if (opening === this.opened) this.show({ practice, fidelities, answered, failure });
  }

  // Adds each new step the cdd server tells to the log while the report opening started is read, one read in turn
  // (ReadInTurn): the next PROGRESS_EVERY_MS after one that answered, longer after each that failed, none on a hidden
  // page. A read of the progress that fails is left out: the report itself still answers or fails.
  private followProgress(opening: number): void {
    const isUnderWay = () => opening === this.opened && this.isReading;
    const reads: ReadInTurn = new ReadInTurn(async () => {
      const steps = isUnderWay() ? await this.files.api.post<CddProgress[]>('/cdd/progress', {}).catch(() => null) : [];
      const newest = steps?.at(-1)?.message;
      if (newest && isUnderWay() && this.logNow.at(-1) !== newest) {
        this.logNow = [...this.logNow, newest];
        this.show({ ...(this.shownNow as ShownReport) });
      }
      if (!isUnderWay()) reads.stop();
      return steps !== null;
    }, PROGRESS_EVERY_MS);
    void reads.asked();
  }

  // Fix on violations the panel lists: the session's comments comment on the lines each rule breaks in each file and send
  // them to the chat chosen for messages (SessionComments.fix, FileComments.fix), as the Content Viewer's Fix rule does
  // and the Kanban board's violations report sends its fixes; Sent to chat once every one reached the chat.
  async fix(violations: ViolationData[]): Promise<FixOutcome> {
    const places = [...new Map(violations.map((violation) => [`${violation.location}\n${violation.rule}`, violation])).values()];
    let isSent = places.length > 0;
    for (const place of places) isSent = (await this.files.sessionComments.fix(place.location, place.rule)) && isSent;
    return isSent ? SENT_TO_CHAT : NOT_SENT;
  }

  close(): void {
    this.opened += 1;
    this.show(null);
  }

  onChanged(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  private show(shown: RightPanelShown): void {
    this.shownNow = shown;
    this.listeners.forEach((listener) => listener());
  }
}

// What the right panel shows, as a view reads it, drawn again whenever it changes.
export function useRightPanel(panel: RightPanel | null): RightPanelShown {
  return useSyncExternalStore(
    (listener) => panel?.onChanged(listener) ?? (() => undefined),
    () => panel?.shown ?? null,
  );
}
