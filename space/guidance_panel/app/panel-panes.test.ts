// The panes as the guidance panel turns them on and off (PanelPanes), on a fake page api the generated pane clients post
// through. The page tests of Toggle Pane On Or Off prove the row drawn; these prove the calls the panel makes for one press.
import { describe, expect, it, vi } from 'vitest';

import type { PaneData } from '@cdd/harness/panes/pane';

import type { PageApi } from './page-api';
import { PanelCalls } from './panel-calls';
import { PanelPanes } from './panel-panes';

const pane = (kind: string, title: string, is_on: boolean): PaneData => ({ kind, title, is_in_app: true, is_on, is_parent: false });

// The CDD server's pane layout: the Story UI and the Knowledge Graph app on, the File Explorer off, until a pane is turned.
function paneServer(turned: PaneData | null) {
  const panes = [pane('story-ui', 'Story UI', true), pane('knowledge-graph', 'Knowledge Graph', true), pane('file-explorer', 'File Explorer', false)];
  const post = vi.fn(async (path: string) => {
    if (path === '/pane-layout/show') return { panes, parent: '' };
    return turned;
  });
  return { api: { post } as unknown as PageApi, post };
}

describe('The panes of the guidance panel', () => {
  describe('with the File Explorer turned on', () => {
    it('should send the turn to the File Explorer pane and read the layout again', async () => {
      const { api, post } = paneServer(pane('file-explorer', 'File Explorer', true));
      const panes = new PanelPanes(api, new PanelCalls(() => undefined));
      await panes.read();
      await panes.turnOn('file-explorer', true);
      expect(post.mock.calls.map(([path]) => path)).toEqual(['/pane-layout/show', '/pane/file-explorer/turn-on', '/pane-layout/show']);
    });
  });

  describe('with a turn the server answers with no pane', () => {
    it('should not read the layout again', async () => {
      const { api, post } = paneServer(null);
      const panes = new PanelPanes(api, new PanelCalls(() => undefined));
      await panes.read();
      await panes.turnOn('file-explorer', true);
      expect(post.mock.calls.map(([path]) => path)).toEqual(['/pane-layout/show', '/pane/file-explorer/turn-on']);
    });
  });

  describe('with a layout that cannot be read', () => {
    it('should tell the failure to the panel and show no pane', async () => {
      const failed = vi.fn();
      const api = { post: vi.fn().mockRejectedValue(new Error('the cdd server is not running')) } as unknown as PageApi;
      const panes = new PanelPanes(api, new PanelCalls(failed));
      await panes.read();
      expect([failed.mock.calls[0]?.[0], panes.shown]).toEqual(['Reading the panes failed: the cdd server is not running', null]);
    });
  });
});
