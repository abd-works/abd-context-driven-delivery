// The open session's guidance selection as the guidance panel follows it (SelectionFollowed), on a fake page api the
// generated clients post through. The page tests of Toggle Stages prove the chips drawn; these prove that a press goes to
// the resource it changes and the session's answer is drawn with the graph filter it narrows to, and that an answer
// older than the one drawn is dropped.
import { describe, expect, it, vi } from 'vitest';

import type { GuidanceSelectionData } from '../../../../../../space/session/web/generated/session';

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

const selection = (version: number) => ({ version, practices: [], stages: [], rules: [{ key: 'stories', violation_count: version }] }) as unknown as GuidanceSelectionData;

// Discovery as the session has it, the stage a press enables.
const DISCOVERY = { session_file: 'graph-fixes', name: 'discovery', title: 'Discovery', enabled: false };

// The session's server as Python answers a press: the selection drawn at version 1 with Discovery off, a press of
// Discovery answered by the stage as it left it, and the waiting read answering the selection at the version the press
// raised once the press is sent; the graph filter is Stories alone.
function sessionServer() {
  let raised: (() => void) | null = null;
  const posts: { path: string; body: unknown }[] = [];
  const raisedSelection = { ...selection(2), stages: [{ ...DISCOVERY, enabled: true }] };
  const post = vi.fn(async (path: string, body: unknown) => {
    posts.push({ path, body });
    if (path.endsWith('/graph-filter')) return { practices: ['stories'] };
    if (path.endsWith('/guidance-selection')) return { ...selection(1), stages: [DISCOVERY] };
    if (path.endsWith('/enable')) {
      raised?.();
      return { ...DISCOVERY, enabled: (body as { is_enabled: boolean }).is_enabled };
    }
    return new Promise((answer) => (raised = () => answer(raisedSelection)));
  });
  return { api: { post } as unknown as CddApi, posts };
}

describe("The guidance panel's selection", () => {
  describe('with a stage pressed', () => {
    it('should send the press to the stage, turned the other way from the selection drawn', async () => {
      const server = sessionServer();
      const followed = new SelectionFollowed(server.api, new PanelCalls(() => undefined));
      followed.follow({ name: 'graph-fixes', session_file: 'graph-fixes' } as never);
      await vi.waitFor(() => expect(followed.guidance?.version).toBe(1));
      await followed.toggle('stage', 'discovery');
      expect(server.posts.find(({ path }) => path.endsWith('/enable'))).toEqual({ path: '/session-stage/graph-fixes/discovery/enable', body: { is_enabled: true } });
    });

    it("should draw the session's answer at the version the press raised, with the graph filter and counts it narrows to", async () => {
      const followed = new SelectionFollowed(sessionServer().api, new PanelCalls(() => undefined));
      followed.follow({ name: 'graph-fixes', session_file: 'graph-fixes' } as never);
      await vi.waitFor(() => expect(followed.guidance?.version).toBe(1));
      await followed.toggle('stage', 'discovery');
      await vi.waitFor(() => expect(followed.guidance?.version).toBe(2));
      await followed.readMissing();
      expect([followed.guidance?.stages[0]?.enabled, followed.graphFilter, followed.graphCounted]).toEqual([true, '{"practices":["stories"]}', 'stories:2']);
    });
  });

  describe('with an answer older than the selection drawn', () => {
    it('should keep the selection drawn', async () => {
      const reads = [selection(3), selection(2)];
      const post = vi.fn(async (path: string) => (path.endsWith('/graph-filter') ? { practices: ['stories'] } : reads.shift() ?? new Promise(() => undefined)));
      const followed = new SelectionFollowed({ post } as unknown as CddApi, new PanelCalls(() => undefined));
      followed.follow({ name: 'graph-fixes' } as never);
      await vi.waitFor(() => expect(reads).toHaveLength(0));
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
