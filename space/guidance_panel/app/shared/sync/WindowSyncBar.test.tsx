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

  // The person, 2026-12-16: "doesnt make sense synch is parent, child or off thats it; single 3 way toggle button", then
  // "and its one visible button that changes its facing" and "you knw a toggle nbot a radipo": one button showing this
  // window's sync alone, each press turning it to the next, Parent, Child, Off and round again.
  const toggle = () => screen.getByRole('button', { name: /^Sync this window/ });

  it('should show one button for this window, no radio choices', () => {
    expect([screen.getAllByRole('button').length, screen.queryAllByRole('radio').length]).toEqual([1, 0]);
  });

  it('should show how this window is synchronized', () => {
    expect(toggle().textContent).toBe('Parent');
  });

  it('should hold no Synchronize windows switch and no list of the window that drives', () => {
    expect([screen.queryAllByRole('checkbox').length, screen.queryAllByRole('combobox').length]).toEqual([0, 0]);
  });

  describe('with the toggle pressed once', () => {
    beforeEach(async () => {
      await userEvent.setup().click(toggle());
    });

    it('should synchronize this window as a child', () => {
      expect(hub.chosen).toEqual([{ window: THIS_WINDOW, sync: 'child' }]);
    });

    it('should show this window following the parent', () => {
      expect(toggle().textContent).toBe('Child');
    });

    it('should no longer drive the others', () => {
      expect(sync.drives(THIS_WINDOW)).toBe(false);
    });
  });

  describe('with the toggle pressed twice', () => {
    beforeEach(async () => {
      const user = userEvent.setup();
      await user.click(toggle());
      await user.click(toggle());
    });

    it('should synchronize this window as off', () => {
      expect(hub.chosen.at(-1)).toEqual({ window: THIS_WINDOW, sync: 'off' });
    });

    it('should show this window off', () => {
      expect(toggle().textContent).toBe('Off');
    });

    it('should show this window the parent again once pressed a third time', async () => {
      await userEvent.setup().click(toggle());
      expect(toggle().textContent).toBe('Parent');
    });
  });
});
