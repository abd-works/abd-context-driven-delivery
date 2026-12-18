import { act, cleanup, render, screen } from '@testing-library/react';
import { useState, type ReactNode } from 'react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import type { CddApi } from '@cdd/cdd-shared';
import { PaneHeadContext } from '@panes-app/pane-actions';

import { WindowSync } from '@cdd/harness/windows/window-sync';
import { WindowSyncBar } from './WindowSyncBar';

const THIS_WINDOW = 'knowledge-graph-1';

// The cdd server's windows hub: it holds each window's sync, as harness/windows *Windows* does, records what a window
// chose, and tells a window that asks once the windows changed (WindowMessage.tells_windows_changed), so it joins again to read them.
class FakeHub implements CddApi {
  syncs: Record<string, string> = { [THIS_WINDOW]: 'parent', 'file-explorer-1': 'child' };
  chosen: Record<string, unknown>[] = [];
  isDown = false;
  isListChanged = false;
  // The sync the hub says each sync turns to next (OpenWindow.next_sync): Parent, Child, Off and round again.
  nextOf: Record<string, string> = { parent: 'child', child: 'off', off: 'parent' };

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    if (this.isDown) throw new Error('The cdd server is not connected');
    if (path === '/windows/since-each') {
      const told = this.isListChanged ? [{ version: 0, window: '', kind: '', topic: 'windows', payload: '', tells_windows_changed: true }] : [];
      this.isListChanged = false;
      return Object.fromEntries(Object.keys(body.versions as Record<string, number>).map((window) => [window, told])) as Result;
    }
    if (path === '/windows/choose-sync') {
      this.chosen.push(body);
      if (body.sync === 'parent') for (const window of Object.keys(this.syncs)) if (this.syncs[window] === 'parent') this.syncs[window] = 'child';
      this.syncs[body.window as string] = body.sync as string;
    }
    const windows = Object.entries(this.syncs).map(([window, sync]) => ({ window, kind: 'knowledge-graph', title: window, sync, next_sync: this.nextOf[sync] }));
    return { version: 0, windows } as Result;
  }
}

// The pane the bar sits in, as PaneView gives it: whether the page's layout marks it the parent, and each time the bar
// made it the parent or a parent no longer (pane.make_parent).
function InPane({ made, children }: { made: boolean[]; children: ReactNode }) {
  const [isParent, setIsParent] = useState(false);
  const makeParent = (parent: boolean) => {
    made.push(parent);
    setIsParent(parent);
  };
  return <PaneHeadContext.Provider value={{ actions: null, sync: null, isParent, makeParent }}>{children}</PaneHeadContext.Provider>;
}

describe('the window sync bar', () => {
  let hub: FakeHub;
  let sync: WindowSync;
  let made: boolean[];

  beforeEach(async () => {
    hub = new FakeHub();
    made = [];
    sync = new WindowSync(hub, 'knowledge-graph', 'Knowledge Graph', () => undefined, THIS_WINDOW);
    render(
      <InPane made={made}>
        <WindowSyncBar sync={sync} />
      </InPane>,
    );
    await act(() => sync.followNow());
  });

  afterEach(cleanup);

  // The person, 2026-12-16: "doesnt make sense synch is parent, child or off thats it; single 3 way toggle button", then
  // "and its one visible button that changes its facing" and "you knw a toggle nbot a radipo": one button showing this
  // window's sync alone, each press turning it to the next, Parent, Child, Off and round again.
  const toggle = () => screen.getByRole('button', { name: /^Sync this window/ });

  it('should show one button for this window', () => {
    expect(screen.getAllByRole('button')).toHaveLength(1);
  });

  it('should show no radio choices', () => {
    expect(screen.queryAllByRole('radio')).toEqual([]);
  });

  it('should show how this window is synchronized', () => {
    expect(toggle().textContent).toBe('Parent');
  });

  it('should hold no Synchronize windows switch', () => {
    expect(screen.queryAllByRole('checkbox')).toEqual([]);
  });

  it('should hold no list of the window that drives', () => {
    expect(screen.queryAllByRole('combobox')).toEqual([]);
  });

  // Card c4f072ef9c9d: the hub says which sync a press turns the window to, so the page keeps no order of its own.
  it('should turn to the sync the hub says comes next', async () => {
    hub.nextOf = { parent: 'off', child: 'parent', off: 'child' };
    hub.isListChanged = true;
    await act(() => sync.followNow());
    await userEvent.setup().click(toggle());
    expect(hub.chosen.at(-1)?.sync).toBe('off');
  });

  // Card cca7f15a0a3a: a person on the keyboard reaches the toggle with Tab and turns it with Enter or Space.
  describe('turned from the keyboard', () => {
    it('should be reached with Tab', async () => {
      await userEvent.setup().tab();
      expect(document.activeElement).toBe(toggle());
    });

    it('should turn to Child with Enter', async () => {
      const user = userEvent.setup();
      await user.tab();
      await user.keyboard('{Enter}');
      expect(toggle().textContent).toBe('Child');
    });

    it('should turn to Off with Space after Enter', async () => {
      const user = userEvent.setup();
      await user.tab();
      await user.keyboard('{Enter}');
      await user.keyboard(' ');
      expect(toggle().textContent).toBe('Off');
    });
  });

  // From the review of card 36356da691fc: the hub's answer alone says which pane is the parent, so the pane marked
  // Parent is always the window the others follow, a hand-over the hub made included.
  it("should mark its pane the parent once the hub lists this window the parent", () => {
    expect(made).toEqual([true]);
  });

  describe('with the parent handed to another window by the hub', () => {
    beforeEach(async () => {
      hub.syncs = { [THIS_WINDOW]: 'child', 'file-explorer-1': 'parent' };
      hub.isListChanged = true;
      await act(() => sync.followNow());
    });

    it('should mark its pane a parent no longer', () => {
      expect(made).toEqual([true, false]);
    });

    it('should show this window following the parent', () => {
      expect(toggle().textContent).toBe('Child');
    });
  });

  describe('with the hub not reached', () => {
    beforeEach(async () => {
      hub.isDown = true;
      await act(() => sync.followNow().catch(() => undefined));
    });

    it('should still show how this window was synchronized last', () => {
      expect(toggle().textContent).toBe('Parent');
    });

    it('should draw the toggle disabled', () => {
      expect((toggle() as HTMLButtonElement).disabled).toBe(true);
    });

    it('should draw it enabled again once the hub answers', async () => {
      hub.isDown = false;
      await act(() => sync.followNow());
      expect((toggle() as HTMLButtonElement).disabled).toBe(false);
    });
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

    it("should mark its pane a parent no longer from the hub's answer", () => {
      expect(made).toEqual([true, false]);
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

describe('the window sync bar of a window the hub never answered', () => {
  afterEach(cleanup);

  it('should draw the toggle disabled, saying the windows cannot be reached', async () => {
    const hub = new FakeHub();
    hub.isDown = true;
    const sync = new WindowSync(hub, 'knowledge-graph', 'Knowledge Graph', () => undefined, THIS_WINDOW);
    render(<WindowSyncBar sync={sync} />);
    await act(() => sync.followNow().catch(() => undefined));
    const toggle = screen.getByRole('button', { name: /^Sync this window/ }) as HTMLButtonElement;
    expect([toggle.disabled, toggle.title]).toEqual([true, 'The other windows cannot be reached']);
  });
});
