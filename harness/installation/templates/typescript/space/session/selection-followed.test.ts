// The open session's guidance selection as the guidance panel follows it (SelectionFollowed), on a fake page api the
// generated session client posts through. The page tests of Toggle Stages prove the chips drawn; these prove that a press
// draws the session's answer with the graph filter it narrows to, and that an answer older than the one drawn is dropped.
import { describe, expect, it, vi } from 'vitest';

import type { GuidanceSelectionData } from '@cdd/space/session/session';

import type { CddApi } from '@cdd/cdd-shared';
import { SelectionFollowed, type SelectionCalls } from '@cdd/space/session/selection-followed';

// The page's calls: each made at once, a failure answered as not done, and nothing drawn.
class PanelCalls implements SelectionCalls {
  constructor(private readonly told: (failure: string) => void = () => undefined) {}
  async attempt(_doing: string, call: () => Promise<void>): Promise<boolean> {
    try {
      await call();
      return true;
    } catch (failure) {
      this.told(String(failure));
      return false;
    }
  }
  changed(): void {}
}

const selection = (version: number) => ({ version, practices: [], rules: [{ key: 'stories', violation_count: version }] }) as unknown as GuidanceSelectionData;

// The session's server: each press answered by the next selection of answers, and the graph filter as Stories alone.
function sessionServer(...answers: GuidanceSelectionData[]) {
  const post = vi.fn(async (path: string) => (path.endsWith('/graph-filter') ? { practices: ['stories'] } : answers.shift() ?? null));
  return { post } as unknown as CddApi;
}

describe("The guidance panel's selection", () => {
  describe('with a stage pressed', () => {
    it("should draw the session's answer with the graph filter and counts it narrows to", async () => {
      const followed = new SelectionFollowed(sessionServer(selection(2)), new PanelCalls(() => undefined));
      await followed.toggle('stage', 'Specification');
      await followed.readMissing();
      expect([followed.guidance?.version, followed.graphFilter, followed.graphCounted]).toEqual([2, '{"practices":["stories"]}', 'stories:2']);
    });
  });

  describe('with an answer older than the selection drawn', () => {
    it('should keep the selection drawn', async () => {
      const followed = new SelectionFollowed(sessionServer(selection(3), selection(2)), new PanelCalls(() => undefined));
      await followed.toggle('stage', 'Specification');
      await followed.toggle('stage', 'Discovery');
      expect(followed.guidance?.version).toBe(3);
    });
  });

  // View Changes In Panel, "The count follows each new change": a file written since the last commit leaves the
  // selection's version as it was, so the wait names the changes drawn (changes_mark) and an answer whose changes differ
  // is drawn, its count with it (card 693e8979e4f3, walked on the live page: the count stayed until a reload).
  describe('with a file changed since the last commit and the selection as it was', () => {
    it('should draw the count of changed files the session answers', async () => {
      const drawn = { ...selection(2), change_count: 13, changes_mark: 'before', changes_at: 5 } as GuidanceSelectionData;
      const changed = { ...selection(2), change_count: 14, changes_mark: 'after', changes_at: 5 } as GuidanceSelectionData;
      const waits: unknown[] = [];
      const post = vi.fn(async (path: string, body: unknown) => {
        if (path.endsWith('/graph-filter')) return { practices: ['stories'] };
        if (path.endsWith('/guidance-selection')) return drawn;
        waits.push(body);
        return waits.length === 1 ? changed : new Promise(() => undefined);
      });
      const followed = new SelectionFollowed({ post } as unknown as CddApi, new PanelCalls(() => undefined));
      followed.follow({ name: 'graph-fixes' } as never);
      await vi.waitFor(() => expect(waits.length).toBe(2));
      expect([followed.guidance?.change_count, (waits[0] as { changes_mark?: string }).changes_mark]).toEqual([14, 'before']);
    });
  });

  // Edit Node In Practice Explorer: a scenario added in the Knowledge Graph to a story that had none is written in a new
  // scenarios file, which the graph filter names among the session's files only once it is read again; read as it was, the
  // trees kept the new scenario out until a reload (card e7d17b341253, walked on the live page).
  describe('with a file made since the filter was read and Session files shown', () => {
    it('should read the graph filter again, so the new file is among the files shown', async () => {
      const drawn = { ...selection(2), files_shown: 'session', change_count: 13, changes_mark: 'before', changes_at: 5 } as GuidanceSelectionData;
      const made = { ...selection(2), files_shown: 'session', change_count: 14, changes_mark: 'after', changes_at: 5 } as GuidanceSelectionData;
      const filters = [{ written_in: ['.context/story-map.md'] }, { written_in: ['.context/story-map.md', 'story_tests/sell-books/gift-a-book/gift_a_book_story.test.md'] }];
      const waits: unknown[] = [];
      const post = vi.fn(async (path: string, body: unknown) => {
        if (path.endsWith('/graph-filter')) return filters.shift() ?? null;
        if (path.endsWith('/guidance-selection')) return drawn;
        waits.push(body);
        return waits.length === 1 ? made : new Promise(() => undefined);
      });
      const followed = new SelectionFollowed({ post } as unknown as CddApi, new PanelCalls(() => undefined));
      followed.follow({ name: 'graph-fixes' } as never);
      await vi.waitFor(() => expect(followed.graphFilter).toContain('gift_a_book_story.test.md'));
    });

    it('should leave the graph filter as it was while an edit changes no file of the count', async () => {
      const drawn = { ...selection(2), files_shown: 'session', change_count: 13, changes_mark: 'before', changes_at: 5 } as GuidanceSelectionData;
      const edited = { ...selection(2), files_shown: 'session', change_count: 13, changes_mark: 'after', changes_at: 5 } as GuidanceSelectionData;
      const waits: unknown[] = [];
      const post = vi.fn(async (path: string, body: unknown) => {
        if (path.endsWith('/graph-filter')) return { written_in: ['.context/story-map.md'] };
        if (path.endsWith('/guidance-selection')) return drawn;
        waits.push(body);
        return waits.length === 1 ? edited : new Promise(() => undefined);
      });
      const followed = new SelectionFollowed({ post } as unknown as CddApi, new PanelCalls(() => undefined));
      followed.follow({ name: 'graph-fixes' } as never);
      await vi.waitFor(() => expect(waits.length).toBe(2));
      expect(post.mock.calls.filter(([path]) => String(path).endsWith('/graph-filter')).length).toBe(1);
    });
  });

  // The judge of card 17d7688e8ff0, F5: a failed read was made again every second while the server was down; the
  // selection is followed through the base's ReadInTurn, which waits longer after each read that fails.
  describe('with the session not answering', () => {
    it('should read the selection again after waits that grow, never every second', async () => {
      vi.useFakeTimers();
      try {
        let reads = 0;
        const api = { post: vi.fn(async () => { reads += 1; throw new Error('the cdd server is restarting'); }) } as unknown as CddApi;
        new SelectionFollowed(api, new PanelCalls(() => undefined)).follow({ name: 'graph-fixes' } as never);
        await vi.advanceTimersByTimeAsync(7_000);
        expect(reads).toBe(3);
      } finally {
        vi.useRealTimers();
      }
    });
  });
});
