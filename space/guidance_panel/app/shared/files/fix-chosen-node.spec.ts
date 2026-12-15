import { describe, expect, it } from 'vitest';

import type { CddApi } from '@cdd/cdd-shared';

import { FilesPage } from './files-page';
import { linkTo } from './panel-of-files';

// What Python writes for the correction, which the page sends as it is; its words are pinned by Python's spec.
const PROMPT = 'Fix this violation using the Clean Engineering practice guidelines and a test-driven approach.\n…\nRule: limit-operation-parameters';

// The page's server: each post is kept in order; it answers the correction Python writes,
// none for a node that no longer breaks the rule; a chat send can be made to fail.
class FakeGraphServer implements CddApi {
  readonly posts: { path: string; body: Record<string, unknown> }[] = [];
  isChatDown = false;
  correction = PROMPT;

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    this.posts.push({ path, body });
    if (path === '/graph/correction-prompt') return this.correction as Result;
    if (this.isChatDown && body.kind === 'fill') throw new Error("chat 'chat-1' is not connected");
    return null;
  }
}

const CORRECTION = {
  rule: 'limit-operation-parameters',
  place: { message: "Operation 'failure' takes 4 parameters (maximum 2).", startLine: 10, endLine: 18 },
  nodeId: 'clean_engineering:Operation:failure',
  startLine: 10,
  endLine: 18,
};

const pageOf = (server: FakeGraphServer, chat = 'chat-1'): FilesPage => new FilesPage(server, linkTo('checkout-flow', chat ? `?chat=${chat}` : ''));

const filledIn = (server: FakeGraphServer): string[] =>
  server.posts.filter((post) => post.path === '/chat/chat-1/send' && post.body.kind === 'fill').map((post) => String(post.body.text));

// Fix this one on a chosen node reaches the chat as a sent file comment does: the chat's prompt box is filled with it,
// for the person to review and send; requested 2026-11-20: Correct, now Fix this one, must work "the same as comments".
describe('Fix Broken Rule On A Chosen Node', () => {
  describe('with a page the chat bar opened', () => {
    it('should ask Python for the correction of the rule on its node', async () => {
      const server = new FakeGraphServer();
      await pageOf(server).nodes.fixOne(CORRECTION);
      expect(server.posts.filter((post) => post.path === '/graph/correction-prompt').map((post) => post.body)).toEqual([
        { node_id: 'clean_engineering:Operation:failure', rule: 'limit-operation-parameters' },
      ]);
    });

    it("should fill the chat's prompt with the correction Python wrote", async () => {
      const server = new FakeGraphServer();
      await pageOf(server).nodes.fixOne(CORRECTION);
      expect(filledIn(server)).toEqual([PROMPT]);
    });

    it('should answer that it was sent to the chat', async () => {
      expect(await pageOf(new FakeGraphServer()).nodes.fixOne(CORRECTION)).toEqual({ isSent: true, words: 'Sent to chat' });
    });

    describe('that is not connected', () => {
      it('should answer that it was not sent, and say why on the page', async () => {
        const server = new FakeGraphServer();
        server.isChatDown = true;
        const page = pageOf(server);
        expect(await page.nodes.fixOne(CORRECTION)).toEqual({ isSent: false, words: 'Not sent' });
        expect(page.state.toasts).toContain("The fix for limit-operation-parameters was not sent: chat 'chat-1' is not connected");
      });
    });

    describe('with a node that no longer breaks the rule', () => {
      const withNoCorrection = (): FakeGraphServer => Object.assign(new FakeGraphServer(), { correction: '' });

      it('should answer that it was not sent', async () => {
        expect(await pageOf(withNoCorrection()).nodes.fixOne(CORRECTION)).toEqual({ isSent: false, words: 'Not sent' });
      });

      it("should leave the chat's prompt as it was", async () => {
        const server = withNoCorrection();
        await pageOf(server).nodes.fixOne(CORRECTION);
        expect(filledIn(server)).toEqual([]);
      });
    });
  });

  describe('with a page no chat opened', () => {
    it('should answer that it was not sent, and say to open the page from the chat bar', async () => {
      const server = new FakeGraphServer();
      const page = pageOf(server, '');
      expect(await page.nodes.fixOne(CORRECTION)).toEqual({ isSent: false, words: 'Not sent' });
      expect(server.posts).toEqual([]);
      expect(page.state.toasts).toContain('No chat opened this page, so the fix was not sent: open the page from the chat bar.');
    });
  });
});
