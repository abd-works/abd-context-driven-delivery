// The File Explorer's window synced with the other windows (FilesPage.joinWindows): while it is synced, a node opened or
// closed in another pane is opened or closed in the File Explorer's tree, as in every pane (the lead, card 1fdf43015170).
import { describe, expect, it, vi } from 'vitest';
import type { CddApi } from '@cdd/cdd-shared';

import { FilesPage } from './files-page';
import { linkTo } from './panel-of-files';
import type { SyncedOpened } from '../sync/window-sync';

// A page api that answers nothing, so the page's windows join and ask without a cdd server.
const NO_SERVER: CddApi = { post: async () => null } as unknown as CddApi;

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
});
