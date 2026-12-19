// Where every window's messages go, as the guidance panel reads it (PanelFixSending), on a fake page api the generated
// fix-sending client posts through. The page tests of Choose Chat For Messages prove the picker drawn; these prove which
// call the panel makes as it opens, and that it shows the chat CDD answers as chosen.
import { afterEach, describe, expect, it, vi } from 'vitest';

import type { ChatData } from '@cdd/harness/chat/chat';

import type { PageApi } from '@cdd/cdd-page-api';
import { PanelCalls } from './panel-calls';
import { PanelFixSending } from './panel-fix-sending';

const chat = (id: string): ChatData => ({ id, name: id, is_busy: false, folder: '' });

// The CDD server's fix sending, as FixSending.open_from keeps it: the chat a page was opened from is chosen only while no
// chat is chosen, so a chat chosen before holds.
function fixSendingServer(chosen: string | null) {
  let chosenNow = chosen;
  const answer = () => ({ chat: chosenNow ? chat(chosenNow) : null, chats: [], sends_directly: false });
  const post = vi.fn(async (path: string, body: { chat?: string }) => {
    if (path === '/fix-sending/open-from' && body.chat && !chosenNow) chosenNow = body.chat;
    return answer();
  });
  return { api: { post } as unknown as PageApi, post };
}

describe('Where the guidance panel sends messages', () => {
  describe('with a page opened from the chat checkout-chat', () => {
    describe('that no chat is chosen for yet', () => {
      it('should choose checkout-chat for messages, and show it chosen', async () => {
        const { api, post } = fixSendingServer(null);
        const sending = new PanelFixSending(api, new PanelCalls(() => undefined));
        await sending.read('checkout-chat');
        expect([post.mock.calls, sending.client.chat?.id]).toEqual([[['/fix-sending/open-from', { chat: 'checkout-chat' }]], 'checkout-chat']);
      });
    });

    describe('that billing-chat is chosen for already', () => {
      it('should keep showing billing-chat chosen, as CDD answers it', async () => {
        const { api } = fixSendingServer('billing-chat');
        const sending = new PanelFixSending(api, new PanelCalls(() => undefined));
        await sending.read('checkout-chat');
        expect(sending.client.chat?.id).toBe('billing-chat');
      });
    });
  });

  describe('with a page opened from no chat', () => {
    it('should only read where messages go, choosing no chat', async () => {
      const { api, post } = fixSendingServer(null);
      const sending = new PanelFixSending(api, new PanelCalls(() => undefined));
      await sending.read();
      expect([post.mock.calls.map(([path]) => path), sending.client.chat]).toEqual([['/fix-sending/show'], null]);
    });
  });
});

describe('The guidance panel watching where messages go', () => {
  afterEach(() => vi.useRealTimers());

  // A server that answers each read only after ms, counting the reads sent.
  function slowServer(ms: number) {
    const post = vi.fn(() => new Promise((answer) => setTimeout(() => answer({ chat: null, chats: [], sends_directly: false }), ms)));
    return { api: { post } as unknown as PageApi, post };
  }

  describe('with a cdd server that takes longer to answer than the wait between reads', () => {
    it('should send no read while one is out', async () => {
      vi.useFakeTimers();
      const { api, post } = slowServer(5_000);
      const stop = new PanelFixSending(api, new PanelCalls(() => undefined)).watch(2_000);
      await vi.advanceTimersByTimeAsync(14_000);
      stop();
      expect(post).toHaveBeenCalledTimes(2);
    });
  });

  describe('with the page hidden', () => {
    it('should read nothing on its timer', async () => {
      vi.useFakeTimers();
      const { api, post } = slowServer(0);
      Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' });
      try {
        const stop = new PanelFixSending(api, new PanelCalls(() => undefined)).watch(2_000);
        await vi.advanceTimersByTimeAsync(60_000);
        stop();
        expect(post).not.toHaveBeenCalled();
      } finally {
        Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' });
      }
    });
  });
});
