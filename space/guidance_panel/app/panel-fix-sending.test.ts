// Where every window's messages go, as the guidance panel reads it (PanelFixSending), on a fake page api the generated
// fix-sending client posts through. The page tests of Choose Chat For Messages prove the picker drawn; these prove which
// call the panel makes as it opens.
import { describe, expect, it, vi } from 'vitest';

import type { PageApi } from './page-api';
import { PanelCalls } from './panel-calls';
import { PanelFixSending } from './panel-fix-sending';

const NO_CHAT_CHOSEN = { chat: null, chats: [], sends_directly: false };

function fixSendingServer() {
  const post = vi.fn().mockResolvedValue(NO_CHAT_CHOSEN);
  return { api: { post } as unknown as PageApi, post };
}

describe('Where the guidance panel sends messages', () => {
  describe('with a page opened from the chat checkout-chat', () => {
    it('should choose checkout-chat for messages while no chat is chosen', async () => {
      const { api, post } = fixSendingServer();
      await new PanelFixSending(api, new PanelCalls(() => undefined)).read('checkout-chat');
      expect(post.mock.calls).toEqual([['/fix-sending/open-from', { chat: 'checkout-chat' }]]);
    });
  });

  describe('with a page opened from no chat', () => {
    it('should only read where messages go', async () => {
      const { api, post } = fixSendingServer();
      await new PanelFixSending(api, new PanelCalls(() => undefined)).read();
      expect(post.mock.calls.map(([path]) => path)).toEqual(['/fix-sending/show']);
    });
  });
});
