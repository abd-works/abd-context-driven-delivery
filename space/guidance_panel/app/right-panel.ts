import { useSyncExternalStore } from 'react';
import type { RulesCollectionData } from '@cdd/space/session/session';
import type { ViolationData } from '@cdd/harness/graph/graph';
import { reasonOf } from '@cdd/cdd-page-failures';

import type { FilesPage } from './shared/files/files-page';

// The violations report of one practice and fidelity, as the right panel shows it: the rules of that collection the
// session's files break, read from each file's own read of the session's live graph, which is what the count that opened
// it counts, so the two agree; how many of the fidelity's files are read so far, since each is read in turn; and why
// each file that could not be read was not.
export type ViolationsReport = {
  practice: string;
  fidelity: string;
  title: string;
  violations: ViolationData[];
  filesRead: number;
  filesListed: number;
  isReading: boolean;
  problems: string[];
};

// The one column at the right of the guidance page, the whole height under the panel, where a report opens: here the
// violations report of the practice and fidelity whose count was pressed. It shows one at a time, and closing it gives
// the panes the whole width again. An application class: no Python object stands behind it.
export class RightPanel {
  private shownReport: ViolationsReport | null = null;
  private readonly listeners = new Set<() => void>();
  // Which open the report read last, so a report a later press replaced stops reading.
  private opened = 0;

  constructor(private readonly files: FilesPage) {}

  // What it shows: the violations report, or nothing.
  get report(): ViolationsReport | null {
    return this.shownReport;
  }

  // The violations of practice and fidelity's rules in the files the page lists for that fidelity, every fidelity of the
  // practice for its shared rules, each file read in turn, the report drawn as they come.
  async openReport(practice: string, fidelity: string): Promise<void> {
    const opening = ++this.opened;
    const collection = this.collectionOf(practice, fidelity);
    const paths = this.pathsOf(practice, fidelity);
    const title = `${practice.replaceAll('_', ' ')} ${fidelity ? fidelity.replaceAll('_', ' ') : 'shared rules'}`;
    this.show({ practice, fidelity, title, violations: [], filesRead: 0, filesListed: paths.length, isReading: paths.length > 0, problems: [] });
    const slugs = new Set(this.slugsOf(collection));
    for (const path of paths) {
      const found = await this.violationsIn(path, slugs);
      if (opening !== this.opened || !this.shownReport) return;
      const shown = this.shownReport;
      this.show({ ...shown, violations: [...shown.violations, ...found.violations], filesRead: shown.filesRead + 1, problems: found.problem ? [...shown.problems, found.problem] : shown.problems });
    }
    if (opening === this.opened && this.shownReport) this.show({ ...this.shownReport, isReading: false });
  }

  close(): void {
    this.opened += 1;
    this.show(null);
  }

  onChanged(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  private show(report: ViolationsReport | null): void {
    this.shownReport = report;
    this.listeners.forEach((listener) => listener());
  }

  private collectionOf(practice: string, fidelity: string): RulesCollectionData | null {
    const key = fidelity ? `${practice}/${fidelity}` : practice;
    return this.files.state.guidance?.rules.find((collection) => collection.key === key) ?? null;
  }

  // The rules the count counts: those on, while the collection is on; every rule of it while it is off.
  private slugsOf(collection: RulesCollectionData | null): string[] {
    if (!collection) return [];
    return collection.rules.filter((rule) => rule.is_on || !collection.is_on).map((rule) => rule.slug);
  }

  // The files the page lists for the fidelity, slugged as the session names it (stories-story-map), each once.
  private pathsOf(practice: string, fidelity: string): string[] {
    const prefix = practice.replaceAll('_', '-');
    const slug = fidelity ? `${prefix}-${fidelity.replaceAll('_', '-')}` : '';
    const listed = this.files.state.byFidelity.filter((each) => (slug ? each.slug === slug : each.slug.startsWith(`${prefix}-`)));
    return [...new Set(listed.flatMap((each) => each.entries.map((entry) => entry.path)))];
  }

  // The violations of the rules slugs in the file at path, as its own read finds them; a read that fails is said.
  private async violationsIn(path: string, slugs: Set<string>): Promise<{ violations: ViolationData[]; problem: string }> {
    try {
      const file = await this.files.session.file(path, true, false, false, false);
      return { violations: (file?.violations ?? []).map((shown) => shown.violation).filter((violation) => slugs.has(violation.rule)), problem: '' };
    } catch (failure) {
      return { violations: [], problem: `${path} was not read: ${reasonOf(failure)}` };
    }
  }
}

// The right panel's report as a view reads it, drawn again whenever it changes.
export function useRightPanel(panel: RightPanel | null): ViolationsReport | null {
  return useSyncExternalStore(
    (listener) => panel?.onChanged(listener) ?? (() => undefined),
    () => panel?.report ?? null,
  );
}
