import { act, cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type { CddApi } from '@cdd/cdd-shared';

import { WindowSync } from './window-sync';
import { WindowSyncBar } from './WindowSyncBar';

const THIS_WINDOW = 'knowledge-graph-1';

// The cdd server's windows hub: it holds each window's sync, as harness/windows *Windows* does, and records what a
// window chose.
class FakeHub implements CddApi {
  syncs: Record<string, string> = { [THIS_WINDOW]: 'parent', 'file-explorer-1': 'child' };
  chosen: Record<string, unknown>[] = [];

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    if (path === '/windows/since') return [] as Result;
    if (path === '/windows/choose-sync') {
      this.chosen.push(body);
      if (body.sync === 'parent') for (const window of Object.keys(this.syncs)) if (this.syncs[window] === 'parent') this.syncs[window] = 'child';
      this.syncs[body.window as string] = body.sync as string;
    }
    const windows = Object.entries(this.syncs).map(([window, sync]) => ({ window, kind: 'knowledge-graph', title: window, sync }));
    return { version: 0, windows } as Result;
  }
}

describe('the window sync bar', () => {
  let hub: FakeHub;
  let sync: WindowSync;

  beforeEach(async () => {
    hub = new FakeHub();
    sync = new WindowSync(hub, 'knowledge-graph', 'Knowledge Graph', () => undefined, THIS_WINDOW);
    render(<WindowSyncBar sync={sync} />);
    await act(() => sync.followNow());
  });

  afterEach(cleanup);

  // The person, 2026-12-16: "doesnt make sense synch is parent, child or off thats it; single 3 way toggle button".
  it('should offer one toggle of Parent, Child and Off for this window', () => {
    expect(screen.getAllByRole('radio').map((choice) => choice.textContent)).toEqual(['Parent', 'Child', 'Off']);
  });

  it('should show how this window is synchronized', () => {
    expect(screen.getByRole('radio', { checked: true }).textContent).toBe('Parent');
  });

  it('should hold no Synchronize windows switch and no list of the window that drives', () => {
    expect([screen.queryAllByRole('checkbox').length, screen.queryAllByRole('combobox').length]).toEqual([0, 0]);
  });

  describe('with Off pressed', () => {
    beforeEach(async () => {
      await userEvent.setup().click(screen.getByRole('radio', { name: 'Off' }));
    });

    it('should synchronize this window as off', () => {
      expect(hub.chosen).toEqual([{ window: THIS_WINDOW, sync: 'off' }]);
    });

    it('should show this window off', () => {
      expect(screen.getByRole('radio', { checked: true }).textContent).toBe('Off');
    });

    it('should no longer drive the others', () => {
      expect(sync.drives(THIS_WINDOW)).toBe(false);
    });
  });

  describe('with Child pressed', () => {
    beforeEach(async () => {
      await userEvent.setup().click(screen.getByRole('radio', { name: 'Child' }));
    });

    it('should show this window following the parent', () => {
      expect(screen.getByRole('radio', { checked: true }).textContent).toBe('Child');
    });

    it('should no longer drive the others', () => {
      expect(sync.drives(THIS_WINDOW)).toBe(false);
    });
  });
});
