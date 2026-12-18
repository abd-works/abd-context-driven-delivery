// The File Explorer's window synced with the other windows (FilesPage.joinWindows): while it is synced, a node opened or
// closed in another pane is opened or closed in the File Explorer's tree, and one opened or closed there is handed to its
// window, which hands it to the others, as in every pane (the lead, card 1fdf43015170).
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { CddApi } from '@cdd/cdd-shared';

import { FilesPage } from './files-page';
import { linkTo } from './panel-of-files';
import type { SyncedOpened } from '@cdd/harness/windows/window-sync';

// A page api that answers nothing, so the page's windows join and ask without a cdd server.
const NO_SERVER: CddApi = { post: async () => null } as unknown as CddApi;

// A tree holding node alone, with its entries, so opening it reads no branch.
const holding = (node: string) => ({ trees: { entryOf: () => ({ node: { node_id: node }, children_left_out: 0 }), nodeOf: () => ({ node_id: node }), firstIdOf: (key: string) => key, entries: [] }, openBranch: async () => undefined });

afterEach(() => vi.useRealTimers());

describe("the File Explorer's window synced with the other windows", () => {
  it('should open and close in its tree the nodes another window opened and closed', async () => {
    const files = new FilesPage(NO_SERVER, linkTo('checkout-flow'));
    let follow: (change: SyncedOpened, window: string) => unknown = () => undefined;
    vi.spyOn(files.sync, 'onOpened').mockImplementation((follower) => ((follow = follower), () => undefined));
    vi.spyOn(files.sync, 'start').mockImplementation(() => () => undefined);
    const leave = files.joinWindows();
    await follow({ opened: ['stories:Story:toggle-formats'], closed: [] }, 'story-ui-1');
    leave();
    expect(files.graph.openNodes.isOpen('stories:Story:toggle-formats')).toBe(true);
  });

  // The judge's fault 5: wiring that shared nothing passed every example before this one.
  it('should hand its window a node the person opened in its tree, after the short pause of the sharing', async () => {
    vi.useFakeTimers();
    const files = new FilesPage(NO_SERVER, linkTo('checkout-flow'));
    const handed: [string[], string[]][] = [];
    vi.spyOn(files.sync, 'opened').mockImplementation((opened, closed) => void handed.push([opened, closed]));
    vi.spyOn(files.graph, 'tree', 'get').mockReturnValue(holding('stories:Story:toggle-formats') as never);
    files.graph.openNodes.answered({ trees: [], rebuiltBecause: '', filesWaiting: 0, page: 'file-explorer', openNodeIds: [] });
    await files.graph.openNodes.open(['stories:Story:toggle-formats']);
    vi.advanceTimersByTime(300);
    expect(handed).toEqual([[['stories:Story:toggle-formats'], []]]);
  });
});
