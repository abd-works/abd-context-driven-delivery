import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { CddApi } from '@cdd/cdd-shared';

import { FOLLOW_EVERY_MILLISECONDS, WindowSync } from './window-sync';

const NO_WINDOWS = { is_on: true, parent: '', version: 0, windows: [] };

// The cdd server's windows hub as the page's server answers it: each call is recorded, join fails while the server
// restarts, and since answers what the test puts there.
class FakeHub implements CddApi {
  calls: { path: string; body: Record<string, unknown> }[] = [];
  isRestarting = false;
  waiting: { version: number; window: string; kind: string; topic: string; payload: string }[] = [];

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    this.calls.push({ path, body });
    if (path === '/windows/join' && this.isRestarting) throw new Error('The cdd server is not connected');
    if (path === '/windows/since') return this.waiting.splice(0) as Result;
    return { ...NO_WINDOWS, version: 4 } as Result;
  }

  said(topic: string): number {
    return this.calls.filter((call) => call.path === '/windows/publish' && call.body.topic === topic).length;
  }

  joins(): number {
    return this.calls.filter((call) => call.path === '/windows/join').length;
  }
}

describe('a window joining its project', () => {
  let hub: FakeHub;
  let failures: string[];
  let sync: WindowSync;
  let leave: () => void;

  beforeEach(() => {
    vi.useFakeTimers();
    hub = new FakeHub();
    failures = [];
    sync = new WindowSync(hub, 'content-viewer', 'Content Viewer', (reason) => failures.push(reason), 'content-viewer-1');
  });

  afterEach(() => {
    leave?.();
    vi.useRealTimers();
  });

  describe('that the cdd server answers', () => {
    beforeEach(async () => {
      leave = sync.start();
      await vi.advanceTimersByTimeAsync(0);
    });

    it('should show the hub as it answered', () => {
      expect(sync.state?.version).toBe(4);
    });

    it('should follow a selection another window made', async () => {
      const followed: string[] = [];
      sync.onSelection((selection) => {
        followed.push(selection.files[0].path);
      });
      hub.waiting.push({ version: 5, window: 'file-explorer-1', kind: 'file-explorer', topic: 'selection', payload: JSON.stringify({ nodeIds: [], files: [{ path: 'src/order.py' }] }) });
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS);
      expect(followed).toEqual(['src/order.py']);
    });

    it('should not say back what it did while following another window', async () => {
      sync.onSelection((selection) => sync.selected(selection));
      hub.waiting.push({ version: 5, window: 'file-explorer-1', kind: 'file-explorer', topic: 'selection', payload: '{"nodeIds":[],"files":[]}' });
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS);
      expect(hub.said('selection')).toBe(0);
    });

    it('should say a selection a person made', () => {
      sync.selected({ nodeIds: ['stories:Story:order'], files: [] });
      expect(hub.said('selection')).toBe(1);
    });
  });

  describe('that the cdd server is restarting', () => {
    beforeEach(async () => {
      hub.isRestarting = true;
      leave = sync.start();
      await vi.advanceTimersByTimeAsync(0);
    });

    it('should say the join failed', () => {
      expect(failures[0]).toContain('Joining the other windows failed');
    });

    it('should join once the server answers again', async () => {
      hub.isRestarting = false;
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS);
      expect(sync.state?.version).toBe(4);
    });

    it('should keep asking to join while the server does not answer', async () => {
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS * 2);
      expect(hub.joins()).toBe(3);
    });
  });
});
