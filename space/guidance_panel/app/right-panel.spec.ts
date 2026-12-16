import { describe, expect, it } from 'vitest';

import type { ViolationData } from '@cdd/harness/graph/graph';

import { RightPanel } from './right-panel';
import type { FilesPage } from './shared/files/files-page';

// A broken rule as a file's own read answers it.
const broken = (rule: string, location: string, line: number) => ({ rule, location, line, end_line: line, message: `${rule} at ${line}`, practice: 'stories' }) as ViolationData;

// The page as the right panel reads it: the Stories story map's rules, the files the page lists for each fidelity, and
// each file's own read, which finds verb-noun-format twice in the story map and a rule of the scenarios in its file;
// a file listed in failing is not read, its read failing with its reason.
function pageOf(failing: Record<string, string> = {}): { page: FilesPage; read: string[] } {
  const read: string[] = [];
  const found: Record<string, ViolationData[]> = {
    '.context/story-map.md': [broken('verb-noun-format', '.context/story-map.md', 5), broken('verb-noun-format', '.context/story-map.md', 9), broken('use-background-for-shared-setup', '.context/story-map.md', 2)],
    'story_tests/pay.md': [broken('use-background-for-shared-setup', 'story_tests/pay.md', 3)],
  };
  const page = {
    state: {
      guidance: { rules: [{ key: 'stories/story_map', is_on: true, violation_count: 2, rules: [{ slug: 'verb-noun-format', body: '', is_on: true }] }] },
      byFidelity: [
        { slug: 'stories-story-map', entries: [{ path: '.context/story-map.md' }, ...Object.keys(failing).map((path) => ({ path }))] },
        { slug: 'stories-scenarios', entries: [{ path: 'story_tests/pay.md' }] },
      ],
    },
    session: {
      file: async (path: string) => {
        read.push(path);
        if (failing[path]) throw new Error(failing[path]);
        return { violations: (found[path] ?? []).map((violation) => ({ violation })) };
      },
    },
  } as unknown as FilesPage;
  return { page, read };
}

describe('the right panel', () => {
  describe("with the Stories story map's violations opened from its count", () => {
    async function opened() {
      const { page, read } = pageOf();
      const panel = new RightPanel(page);
      await panel.openReport('stories', 'story_map');
      return { panel, read };
    }

    it("should list the violations of the story map's rules its files break", async () => {
      const { panel } = await opened();
      expect(panel.report?.violations.map((violation) => violation.line)).toEqual([5, 9]);
    });

    it('should read only the files the page lists for the story map', async () => {
      const { read } = await opened();
      expect(read).toEqual(['.context/story-map.md']);
    });

    it('should say every file is read', async () => {
      const { panel } = await opened();
      expect([panel.report?.isReading, panel.report?.filesRead, panel.report?.filesListed]).toEqual([false, 1, 1]);
    });

    describe('with two of its files that cannot be read', () => {
      async function openedWithFailures() {
        const { page } = pageOf({ '.context/old-map.md': 'it was moved', '.context/big-map.md': 'it is too long to show' });
        const panel = new RightPanel(page);
        await panel.openReport('stories', 'story_map');
        return panel;
      }

      it('should say why each was not read', async () => {
        const panel = await openedWithFailures();
        expect(panel.report?.problems).toEqual(['.context/old-map.md was not read: it was moved', '.context/big-map.md was not read: it is too long to show']);
      });

      it('should still list the violations of the files it read', async () => {
        const panel = await openedWithFailures();
        expect(panel.report?.violations.map((violation) => violation.line)).toEqual([5, 9]);
      });
    });

    describe('that is closed', () => {
      it('should show nothing', async () => {
        const { panel } = await opened();
        panel.close();
        expect(panel.report).toBeNull();
      });
    });
  });
});
