// The panes as the guidance panel turns them on and off (PanelPanes), on a fake page api the generated pane clients post
// through. The page tests of Toggle Pane On Or Off prove the row drawn; these prove the calls the panel makes for one press.
import { describe, expect, it, vi } from 'vitest';

import type { PaneData } from '../../../harness/panes/web/generated/pane';

import type { PageApi } from '@cdd/cdd-page-api';
import { PanelCalls } from './panel-calls';
import { PanelPanes } from './panel-panes';

const pane = (kind: string, title: string, is_on: boolean): PaneData => ({ kind, title, is_in_app: true, is_on, is_parent: false, width: 0 });

// The CDD server's pane layout: the Story UI and the Knowledge Graph app on, the File Explorer off, until a pane is turned.
// A turn the server answers with a pane is kept, as Pane.turn_on keeps it, so the layout read again holds it; one it
// answers with nothing changes nothing.
function paneServer(isAnswered: boolean) {
  let panes = [pane('story-ui', 'Story UI', true), pane('knowledge-graph', 'Knowledge Graph', true), pane('file-explorer', 'File Explorer', false)];
  const post = vi.fn(async (path: string, body: { is_on?: boolean }) => {
    if (path === '/pane-layout/show') return { panes, parent: '' };
    if (!isAnswered) return null;
    const kind = path.split('/')[2];
    panes = panes.map((each) => (each.kind === kind ? { ...each, is_on: Boolean(body.is_on) } : each));
    return panes.find((each) => each.kind === kind);
  });
  return { api: { post } as unknown as PageApi, post };
}

describe('The panes of the guidance panel', () => {
  describe('with the File Explorer turned on', () => {
    it('should send the File Explorer pane the turn on, then read the layout again', async () => {
      const { api, post } = paneServer(true);
      const panes = new PanelPanes(api, new PanelCalls(() => undefined));
      await panes.read();
      await panes.turnOn('file-explorer', true);
      expect(post.mock.calls).toEqual([['/pane-layout/show', {}], ['/pane/file-explorer/turn-on', { is_on: true }], ['/pane-layout/show', {}]]);
    });

    it('should show the File Explorer on', async () => {
      const { api } = paneServer(true);
      const panes = new PanelPanes(api, new PanelCalls(() => undefined));
      await panes.read();
      await panes.turnOn('file-explorer', true);
      expect([panes.isOn('file-explorer'), panes.shown?.map(({ kind, is_on }) => [kind, is_on])]).toEqual([true, [['story-ui', true], ['knowledge-graph', true], ['file-explorer', true]]]);
    });
  });

  describe('with a turn the server answers with no pane', () => {
    it('should not read the layout again, and keep the File Explorer shown off', async () => {
      const { api, post } = paneServer(false);
      const panes = new PanelPanes(api, new PanelCalls(() => undefined));
      await panes.read();
      await panes.turnOn('file-explorer', true);
      expect([post.mock.calls.map(([path]) => path), panes.isOn('file-explorer')]).toEqual([['/pane-layout/show', '/pane/file-explorer/turn-on'], false]);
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
