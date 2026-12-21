// Where every window's messages go, as the guidance panel reads it (PanelFixSending), on a fake page api the generated
// fix-sending client posts through. The page tests of Choose Chat For Messages prove the picker drawn; these prove which
// call the panel makes as it opens, and that it shows the chat CDD answers as chosen.
import { afterEach, describe, expect, it, vi } from 'vitest';

import type { ChatData } from '../../../harness/chat/web/generated/chat';

import type { PageApi } from '@cdd/cdd-page-api';
import { PanelCalls } from './panel-calls';
import { PanelFixSending } from './panel-fix-sending';

const chat = (id: string): ChatData => ({ id, name: id, is_busy: false, folder: '' });

// The CDD server's fix sending, as FixSending.open_from keeps it: the chat a page was opened from is chosen only while no
// chat is chosen, so a chat chosen before holds.
function fixSendingServer(chosen: string | null) {
  let chosenNow = chosen;
  const answer = () => ({ chat: chosenNow ? chat(chosenNow) : null, chats: [], sends_directly: false, version: 0 });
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

// Card f322aa619945: the panel read fix-sending.show every 2 s while the page sat still (31 calls in 63 s from one idle
// page); it holds one waiting call on where messages go instead, which the server answers as soon as it changes.
describe('The guidance panel waiting on where messages go', () => {
  afterEach(() => vi.useRealTimers());

  // The CDD server's fix sending: a read answers at once, and a wait (fix-sending.show_after) is answered once where
  // messages go reads other than at the version it names, or unchanged after waitMs; choose changes it, as a chat chosen
  // in another window does, answering every wait held.
  function waitingServer(waitMs: number) {
    let chosen: string | null = null;
    const version = () => (chosen ? 2 : 1);
    const answer = () => ({ chat: chosen ? chat(chosen) : null, chats: chosen ? [chat(chosen)] : [], sends_directly: false, version: version() });
    const held = new Set<() => void>();
    const post = vi.fn((path: string, body: { version?: number }, signal?: AbortSignal) => {
      if (path !== '/fix-sending/show-after' || body.version !== version()) return Promise.resolve(answer());
      return new Promise((resolve) => {
        const answered = () => {
          clearTimeout(timer);
          held.delete(answered);
          resolve(answer());
        };
        const timer = setTimeout(answered, waitMs);
        held.add(answered);
        signal?.addEventListener('abort', () => {
          clearTimeout(timer);
          held.delete(answered);
        });
      });
    });
    const choose = (id: string) => {
      chosen = id;
      for (const answered of [...held]) answered();
    };
    const paths = () => post.mock.calls.map(([path]) => path);
    return { api: { post } as unknown as PageApi, post, choose, paths };
  }

  describe('with a page that sits still for a minute', () => {
    it('should read where messages go once and hold one wait on it at a time, never reading it on a timer', async () => {
      vi.useFakeTimers();
      const { api, paths } = waitingServer(25_000);
      const sending = new PanelFixSending(api, new PanelCalls(() => undefined));
      const stop = sending.watch();
      await sending.read();
      await vi.advanceTimersByTimeAsync(60_000);
      stop();
      expect(paths()).toEqual(['/fix-sending/show', '/fix-sending/show-after', '/fix-sending/show-after', '/fix-sending/show-after']);
    });
  });

  describe('with a chat chosen in another window while the page waits', () => {
    it('should show that chat chosen as soon as the server answers the wait', async () => {
      vi.useFakeTimers();
      const { api, choose } = waitingServer(25_000);
      const sending = new PanelFixSending(api, new PanelCalls(() => undefined));
      const stop = sending.watch();
      await sending.read();
      await vi.advanceTimersByTimeAsync(1_000);
      choose('billing-chat');
      await vi.advanceTimersByTimeAsync(0);
      stop();
      expect(sending.client.chat?.id).toBe('billing-chat');
    });
  });

  describe('that is stopped with a wait held', () => {
    it('should hold no further wait', async () => {
      vi.useFakeTimers();
      const { api, paths } = waitingServer(25_000);
      const sending = new PanelFixSending(api, new PanelCalls(() => undefined));
      const stop = sending.watch();
      await sending.read();
      await vi.advanceTimersByTimeAsync(1_000);
      stop();
      await vi.advanceTimersByTimeAsync(60_000);
      expect(paths()).toEqual(['/fix-sending/show', '/fix-sending/show-after']);
    });
  });

  describe('with the page hidden', () => {
    // The wait held as the page read it is the base's to send (HeldCall); once it is answered, none follows while hidden.
    it('should hold no further wait once the one held is answered', async () => {
      vi.useFakeTimers();
      const { api, paths } = waitingServer(0);
      Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' });
      try {
        const sending = new PanelFixSending(api, new PanelCalls(() => undefined));
        const stop = sending.watch();
        await sending.read();
        await vi.advanceTimersByTimeAsync(60_000);
        stop();
        expect(paths()).toEqual(['/fix-sending/show', '/fix-sending/show-after']);
      } finally {
        Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' });
      }
    });
  });
});
