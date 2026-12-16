import { afterEach, describe, expect, it, vi } from 'vitest';

import { chatOfPage, type CddApi } from '@cdd/cdd-shared';

import { GraphFailures } from './graph-failures';

// The Graph app's server as the page reaches it: each post is kept in order; telling the chosen chat can be made to fail.
class FakeGraphServer implements CddApi {
  readonly posts: { path: string; body: Record<string, unknown> }[] = [];
  isChatDown = false;

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    this.posts.push({ path, body });
    if (this.isChatDown) throw new Error('the cdd server is not running');
    return null;
  }

  sent(): Record<string, unknown>[] {
    return this.posts.filter((post) => post.path === TELL_FAILURE).map((post) => post.body);
  }
}

// Where a page tells the chat chosen for messages of a failure (FixSending.tell_failure).
const TELL_FAILURE = '/fix-sending/tell-failure';
const DIAGNOSIS = 'I just encountered an error doing load_files on C:/work. Please diagnose and fix.\n\nno such folder';
const CONTEXT = 'Loading the graph of C:/work';

async function settled(): Promise<void> {
  await new Promise((resolve) => setTimeout(resolve, 0));
}

describe('Graph app failures', () => {
  afterEach(() => {
    vi.useRealTimers();
    window.history.replaceState(null, '', '/');
  });

  describe('with a page the chat bar opened', () => {
    it('should name the chat from the page link', () => {
      window.history.replaceState(null, '', '/?project=C:/work&chat=chat-1');
      expect(chatOfPage()).toBe('chat-1');
    });

    describe('that meets a failure the server diagnosed', () => {
      it('should send the diagnosis to the chat chosen for messages, naming the chat that opened the page', () => {
        const server = new FakeGraphServer();
        new GraphFailures(server, 'chat-1').fail(DIAGNOSIS, CONTEXT);
        expect(server.posts).toEqual([{ path: TELL_FAILURE, body: { failure: DIAGNOSIS, context: CONTEXT, opened_from: 'chat-1' } }]);
      });

      it('should show the diagnosis on the page', () => {
        const failures = new GraphFailures(new FakeGraphServer(), 'chat-1');
        failures.fail(DIAGNOSIS, CONTEXT);
        expect(failures.shown).toEqual([DIAGNOSIS]);
      });

      // The failure pane keeps each failure until the person takes it off, so one met while they looked away is still there.
      it('should keep it in the failure pane a minute later', () => {
        vi.useFakeTimers();
        const failures = new GraphFailures(new FakeGraphServer(), 'chat-1');
        failures.fail(DIAGNOSIS, CONTEXT);
        vi.advanceTimersByTime(60_000);
        expect(failures.shown).toEqual([DIAGNOSIS]);
      });

      it('should take it off once dismissed', () => {
        const failures = new GraphFailures(new FakeGraphServer(), 'chat-1');
        failures.fail(DIAGNOSIS, CONTEXT);
        failures.dismiss(DIAGNOSIS);
        expect(failures.shown).toEqual([]);
      });
    });

    describe('that meets the same failure again on the next progress read', () => {
      it('should send it to the chat once', () => {
        const server = new FakeGraphServer();
        const failures = new GraphFailures(server, 'chat-1');
        failures.fail(DIAGNOSIS, CONTEXT);
        failures.fail(DIAGNOSIS, CONTEXT);
        expect(server.sent()).toHaveLength(1);
      });

      it('should show it once', () => {
        const failures = new GraphFailures(new FakeGraphServer(), 'chat-1');
        failures.fail(DIAGNOSIS, CONTEXT);
        failures.fail(DIAGNOSIS, CONTEXT);
        expect(failures.shown).toEqual([DIAGNOSIS]);
      });
    });

    describe('that cannot reach the chat', () => {
      it('should show on the page that the chat was not told', async () => {
        const server = new FakeGraphServer();
        server.isChatDown = true;
        const failures = new GraphFailures(server, 'chat-1');
        failures.fail(DIAGNOSIS, CONTEXT);
        await settled();
        expect(failures.shown).toEqual([DIAGNOSIS, 'The chat was not told: the cdd server is not running']);
      });

      it('should not send the failure of telling the chat to the chat', async () => {
        const server = new FakeGraphServer();
        server.isChatDown = true;
        new GraphFailures(server, 'chat-1').fail(DIAGNOSIS, CONTEXT);
        await settled();
        expect(server.posts).toHaveLength(1);
      });

      describe('that meets two failures while the chat is down', () => {
        it('should show that the chat was not told once', async () => {
          const server = new FakeGraphServer();
          server.isChatDown = true;
          const failures = new GraphFailures(server, 'chat-1');
          failures.fail(DIAGNOSIS, CONTEXT);
          failures.fail('The Graph app did not read the progress', 'Reading the progress');
          await settled();
          expect(failures.shown.filter((shown) => shown.startsWith('The chat was not told'))).toHaveLength(1);
        });
      });
    });
  });

  describe('with a page no chat opened', () => {
    it('should show the failure on the page', () => {
      const failures = new GraphFailures(new FakeGraphServer(), '');
      failures.fail(DIAGNOSIS, CONTEXT);
      expect(failures.shown).toEqual([DIAGNOSIS]);
    });

    // Card 327a0824dc2a: a page no chat opened told no chat, though the person had chosen one for every window.
    it('should send it to the chat chosen for messages', () => {
      const server = new FakeGraphServer();
      new GraphFailures(server, '').fail(DIAGNOSIS, CONTEXT);
      expect(server.sent()).toEqual([{ failure: DIAGNOSIS, context: CONTEXT, opened_from: '' }]);
    });
  });
});
