import { describe, expect, it } from 'vitest';

import type { ViolationData } from '@cdd/harness/graph/graph';
import type { ViolationsReportData } from '@cdd/space/session/session';

import { RightPanel } from './right-panel';
import type { FilesPage } from './shared/files/files-page';

// A broken rule as the session's report answers it.
const broken = (rule: string, location: string, line: number) => ({ rule, location, line, end_line: line, message: `${rule} at ${line}`, practice: 'stories' }) as ViolationData;

// The Stories story map's report as Session.open_report answers it: two violations in the one file it read, and why a
// second file was not read.
const STORY_MAP_REPORT: ViolationsReportData = {
  practice: 'stories',
  fidelity: 'story_map',
  title: 'stories story map',
  violations: [broken('verb-noun-format', '.context/story-map.md', 5), broken('verb-noun-format', '.context/story-map.md', 9)],
  files_listed: 2,
  files_read: 1,
  problems: ['.context/old-map.md was not read: it was moved'],
};

// The page as the right panel reads it: its session, which answers each report asked for, or fails with failure.
function pageOf(answer: () => Promise<ViolationsReportData | null>): { page: FilesPage; asked: string[][] } {
  const asked: string[][] = [];
  const page = {
    session: {
      openReport: async (practice: string, fidelity: string) => {
        asked.push([practice, fidelity]);
        return answer();
      },
    },
  } as unknown as FilesPage;
  return { page, asked };
}

describe('the right panel', () => {
  describe("with the Stories story map's violations opened from its count", () => {
    async function opened() {
      const { page, asked } = pageOf(async () => STORY_MAP_REPORT);
      const panel = new RightPanel(page);
      await panel.openReport('stories', 'story_map');
      return { panel, asked };
    }

    it('should ask the session for the report of that practice and fidelity', async () => {
      const { asked } = await opened();
      expect(asked).toEqual([['stories', 'story_map']]);
    });

    it('should show the violations the session answered', async () => {
      const { panel } = await opened();
      expect(panel.report?.answered?.violations.map((violation) => violation.line)).toEqual([5, 9]);
    });

    it('should show why a file was not read, as the session answered', async () => {
      const { panel } = await opened();
      expect(panel.report?.answered?.problems).toEqual(['.context/old-map.md was not read: it was moved']);
    });

    it('should be reading no more', async () => {
      const { panel } = await opened();
      expect(panel.isReading).toBe(false);
    });

    describe('that is closed', () => {
      it('should show nothing', async () => {
        const { panel } = await opened();
        panel.close();
        expect(panel.report).toBeNull();
      });
    });
  });

  describe('while the session reads the report', () => {
    it('should be reading', () => {
      const { page } = pageOf(() => new Promise(() => undefined));
      const panel = new RightPanel(page);
      void panel.openReport('stories', 'story_map');
      expect(panel.isReading).toBe(true);
    });
  });

  describe('when the session does not answer the report', () => {
    it('should say why', async () => {
      const { page } = pageOf(async () => {
        throw new Error('the cdd server is not connected');
      });
      const panel = new RightPanel(page);
      await panel.openReport('stories', 'story_map');
      expect(panel.report?.failure).toBe('the cdd server is not connected');
    });
  });

  describe('when a later press opens another report before the first is answered', () => {
    it('should show the later one', async () => {
      let answerFirst: (report: ViolationsReportData) => void = () => undefined;
      const answers = [new Promise<ViolationsReportData>((resolve) => (answerFirst = resolve)), Promise.resolve({ ...STORY_MAP_REPORT, fidelity: 'scenarios' })];
      const { page } = pageOf(() => answers.shift() ?? Promise.resolve(null));
      const panel = new RightPanel(page);
      const first = panel.openReport('stories', 'story_map');
      await panel.openReport('stories', 'scenarios');
      answerFirst(STORY_MAP_REPORT);
      await first;
      expect(panel.report?.fidelities).toEqual(['scenarios']);
    });
  });
});
