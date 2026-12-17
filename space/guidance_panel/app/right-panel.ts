import { useSyncExternalStore } from 'react';
import type { ViolationsReportData } from '@cdd/space/session/session';
import { reasonOf } from '@cdd/cdd-page-failures';

import type { FilesPage } from './shared/files/files-page';

// The violations report of one practice and fidelity as the right panel shows it: what the session answered for it
// (Session.open_report: its title, the violations of the rules its count counts in the files the page lists for it,
// how many files it read and why any was not), or, while the session reads, none yet; and why the report itself was
// not read, when it was not.
export type ShownReport = {
  practice: string;
  fidelity: string;
  answered: ViolationsReportData | null;
  failure: string;
};

// The one column at the right of the guidance page, the whole height under the panel, where a report opens: here the
// violations report of the practice and fidelity whose count was pressed, which the session works out. It shows one at
// a time, and closing it gives the panes the whole width again.
export class RightPanel {
  private shownReport: ShownReport | null = null;
  private readonly listeners = new Set<() => void>();
  // Which open the report read last, so the answer to a press a later press replaced is not drawn.
  private opened = 0;

  constructor(private readonly files: FilesPage) {}

  // What it shows: the violations report, or nothing.
  get report(): ShownReport | null {
    return this.shownReport;
  }

  // Whether the session is still reading the report shown.
  get isReading(): boolean {
    return Boolean(this.shownReport && !this.shownReport.answered && !this.shownReport.failure);
  }

  // Opens the violations report of practice and fidelity, empty for a practice's shared rules, as the session answers it.
  async openReport(practice: string, fidelity: string): Promise<void> {
    const opening = ++this.opened;
    this.show({ practice, fidelity, answered: null, failure: '' });
    let answered: ViolationsReportData | null = null;
    let failure = '';
    try {
      answered = await this.files.session.openReport(practice, fidelity);
      if (!answered) failure = 'the session answered no report';
    } catch (cause) {
      failure = reasonOf(cause);
    }
    if (opening === this.opened) this.show({ practice, fidelity, answered, failure });
  }

  close(): void {
    this.opened += 1;
    this.show(null);
  }

  onChanged(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  private show(report: ShownReport | null): void {
    this.shownReport = report;
    this.listeners.forEach((listener) => listener());
  }
}

// The right panel's report as a view reads it, drawn again whenever it changes.
export function useRightPanel(panel: RightPanel | null): ShownReport | null {
  return useSyncExternalStore(
    (listener) => panel?.onChanged(listener) ?? (() => undefined),
    () => panel?.report ?? null,
  );
}
