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
