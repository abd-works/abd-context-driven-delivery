import { describe, expect, it, vi } from 'vitest';

import type { ViolationData } from '../../../harness/graph/web/generated/graph';
import type { ViolationsReportData } from '../../../space/session/web/generated/session';

import { RightPanel } from './right-panel';
import type { FilesPage } from './shared/files/files-page';

// A broken rule as the session's report answers it.
const broken = (rule: string, location: string, line: number) => ({ rule, location, line, end_line: line, message: `${rule} at ${line}`, practice: 'stories' }) as ViolationData;

// The Stories story map's report as Session.open_report answers it: two violations in the one file it read, and why a
// second file was not read.
const STORY_MAP_REPORT: ViolationsReportData = {
  practice: 'stories',
  fidelities: ['story_map'],
  title: 'stories story map',
  violations: [broken('verb-noun-format', '.context/story-map.md', 5), broken('verb-noun-format', '.context/story-map.md', 9)],
  files_listed: 2,
  files_read: 1,
  problems: ['.context/old-map.md was not read: it was moved'],
};

// The page as the right panel reads it: its session, which answers each report asked for, or fails with failure, and
// the cdd server's progress, which tells each step in told, one more each time it is read.
function pageOf(answer: () => Promise<ViolationsReportData | null>, told: string[] = []): { page: FilesPage; asked: unknown[][] } {
  const asked: unknown[][] = [];
  let read = 0;
  const page = {
    session: {
      openReport: async (practice: string, fidelities: string[]) => {
        asked.push([practice, fidelities]);
        return answer();
      },
    },
    api: { post: async (path: string) => (path === '/cdd/progress' ? told.slice(0, ++read).map((message) => ({ tool: 'session.open_report', message })) : null) },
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
      expect(asked).toEqual([['stories', ['story_map']]]);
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

    // Open Violations Window, 'The right panel tells each file it reads while the report is read': the session told
    // each file it read, and the panel showed none of it (card 2dc248f02571, item 4).
    it('should list each step the session tells', async () => {
      const told = ['Reading 1 of 2 files: .context/story-map.md', 'Reading 2 of 2 files: harness/.context/stories/story-map.md'];
      const { page } = pageOf(() => new Promise(() => undefined), told);
      const panel = new RightPanel(page);
      void panel.openReport('stories', 'story_map');
      await vi.waitFor(() => expect(panel.log).toEqual(told));
    });
  });

  // A count in the Knowledge Graph opens the practice over every fidelity counted: one report the session answers,
  // headed as the session heads it.
  describe("with a practice's violations opened over several fidelities", () => {
    it('should ask the session for one report of every fidelity', async () => {
      const { page, asked } = pageOf(async () => ({ ...STORY_MAP_REPORT, fidelities: ['', 'story_map'], title: 'stories' }));
      await new RightPanel(page).openPractice('stories', ['', 'story_map']);
      expect(asked).toEqual([['stories', ['', 'story_map']]]);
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
      const answers = [new Promise<ViolationsReportData>((resolve) => (answerFirst = resolve)), Promise.resolve({ ...STORY_MAP_REPORT, fidelities: ['scenarios'] })];
      const { page } = pageOf(() => answers.shift() ?? Promise.resolve(null));
      const panel = new RightPanel(page);
      const first = panel.openReport('stories', 'story_map');
      await panel.openReport('stories', 'scenarios');
      answerFirst(STORY_MAP_REPORT);
      await first;
      expect(panel.report?.fidelities).toEqual(['scenarios']);
    });
  });

  // The judge of card 17d7688e8ff0, F5: the progress was read every 400 ms while the report was read, the server down
  // or not; it reads through the base's ReadInTurn, which waits longer after each read that fails.
  describe('while the session reads the report and the progress read fails', () => {
    it('should read the progress again after waits that grow, never every 400 ms', async () => {
      vi.useFakeTimers();
      try {
        let reads = 0;
        const page = { session: { openReport: () => new Promise(() => undefined) }, api: { post: async () => { reads += 1; throw new Error('the cdd server is restarting'); } } } as unknown as FilesPage;
        void new RightPanel(page).openReport('stories', 'story_map');
        await vi.advanceTimersByTimeAsync(7_000);
        expect(reads).toBe(3);
      } finally {
        vi.useRealTimers();
      }
    });
  });
});
