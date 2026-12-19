import { describe, expect, it } from 'vitest';
import { HeldCallsChannel, type HeldCallsSocket, type Send } from '@cdd/cdd-browser-api';

// Card cde6a821b69f: a browser keeps six connections to one server, for every tab of it together, and each guidance page
// held two calls open on them (the session's graph changes and its guidance selection), so three tabs took all six and
// every other call waited in the browser for one to end: a graph_nodes_shown of 38 ms on the server took 5.2 s. A page
// holds every call of a @waits_for_news tool (HELD_ROUTES) on one socket of its own, which takes none of the six.

const GRAPH_CHANGES = '/api/session/.sessions%2Fmain%2Fsession.json/graph-changes-after';
const SELECTION = '/api/session/.sessions%2Fmain%2Fsession.json/guidance-selection-after';
const TREES = '/api/session/.sessions%2Fmain%2Fsession.json/graph-trees';
const CALL = { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{"position":3}' };

// A socket to the page's server, as a test drives it: it opens, answers and closes when the example says.
class SocketToServer implements HeldCallsSocket {
  onopen: (() => void) | null = null;
  onmessage: ((event: { data: unknown }) => void) | null = null;
  onclose: (() => void) | null = null;
  readonly sent: Record<string, unknown>[] = [];
  isClosed = false;

  send(text: string): void {
    this.sent.push(JSON.parse(text));
  }

  close(): void {
    this.isClosed = true;
  }

  opens(): void {
    this.onopen?.();
  }

  answers(id: unknown, status: number, text: string): void {
    this.onmessage?.({ data: JSON.stringify({ id, status, headers: { 'content-type': 'application/json' }, text }) });
  }

  closes(): void {
    this.onclose?.();
  }
}

// A page whose server answers each fetch at once, counting what it fetched, and opens a new socket each time it is asked.
class PageOfSockets {
  readonly sockets: SocketToServer[] = [];
  readonly fetched: string[] = [];
  readonly channel = new HeldCallsChannel(
    () => {
      const socket = new SocketToServer();
      this.sockets.push(socket);
      return socket;
    },
    (async (path: string) => {
      this.fetched.push(path);
      return new Response('{}', { status: 200 });
    }) as Send,
  );

  get socket(): SocketToServer {
    return this.sockets[this.sockets.length - 1];
  }
}

const settled = async (): Promise<void> => {
  for (let turn = 0; turn < 5; turn += 1) await Promise.resolve();
};

describe('a page holding its calls that wait for news', () => {
  describe('with two calls held open', () => {
    it('should hold them both on one socket', async () => {
      const page = new PageOfSockets();
      void page.channel.send(GRAPH_CHANGES, CALL);
      void page.channel.send(SELECTION, CALL);
      page.socket.opens();
      await settled();
      expect([page.sockets.length, page.socket.sent.map((sent) => sent.path)]).toEqual([1, [GRAPH_CHANGES, SELECTION]]);
    });

    it('should fetch none of them', async () => {
      const page = new PageOfSockets();
      void page.channel.send(GRAPH_CHANGES, CALL);
      void page.channel.send(SELECTION, CALL);
      page.socket.opens();
      await settled();
      expect(page.fetched).toEqual([]);
    });

    it('should answer each call what the server answered it', async () => {
      const page = new PageOfSockets();
      const changes = page.channel.send(GRAPH_CHANGES, CALL);
      const selection = page.channel.send(SELECTION, CALL);
      page.socket.opens();
      await settled();
      page.socket.answers(page.socket.sent[1].id, 200, '{"version":4}');
      page.socket.answers(page.socket.sent[0].id, 503, '{"kind":"ToolCallStopped"}');
      const answered = await Promise.all([changes, selection]);
      expect(await Promise.all(answered.map(async (response) => [response.status, await response.text()]))).toEqual([
        [503, '{"kind":"ToolCallStopped"}'],
        [200, '{"version":4}'],
      ]);
    });
  });

  describe('with an ordinary call', () => {
    it('should fetch it, as every call that answers at once', async () => {
      const page = new PageOfSockets();
      await page.channel.send(TREES, CALL);
      expect([page.fetched, page.sockets.length]).toEqual([[TREES], 0]);
    });
  });

  describe('with a held call let go of', () => {
    it('should tell the server to let go of it too', async () => {
      const page = new PageOfSockets();
      const letGo = new AbortController();
      const held = page.channel.send(GRAPH_CHANGES, { ...CALL, signal: letGo.signal });
      held.catch(() => undefined);
      page.socket.opens();
      await settled();
      letGo.abort(new Error('the pane closed'));
      await settled();
      expect(page.socket.sent[1]).toEqual({ id: page.socket.sent[0].id, letGo: true });
    });

    it('should fail with the reason it was let go of', async () => {
      const page = new PageOfSockets();
      const letGo = new AbortController();
      const held = page.channel.send(GRAPH_CHANGES, { ...CALL, signal: letGo.signal });
      page.socket.opens();
      await settled();
      letGo.abort(new Error('the pane closed'));
      await expect(held).rejects.toThrow('the pane closed');
    });
  });

  describe('that the socket closed under', () => {
    it('should fail each call held as no server answering it, so the page holds it again', async () => {
      const page = new PageOfSockets();
      const held = page.channel.send(GRAPH_CHANGES, CALL);
      page.socket.opens();
      await settled();
      page.socket.closes();
      await expect(held).rejects.toBeInstanceOf(TypeError);
    });

    it('should hold the next call on a new socket', async () => {
      const page = new PageOfSockets();
      const held = page.channel.send(GRAPH_CHANGES, CALL);
      held.catch(() => undefined);
      page.socket.opens();
      await settled();
      page.socket.closes();
      void page.channel.send(GRAPH_CHANGES, CALL);
      page.socket.opens();
      await settled();
      expect([page.sockets.length, page.socket.sent.length]).toEqual([2, 1]);
    });

    it('should fail a call sent before the socket opened as no server answering it', async () => {
      const page = new PageOfSockets();
      const held = page.channel.send(GRAPH_CHANGES, CALL);
      page.socket.closes();
      await expect(held).rejects.toBeInstanceOf(TypeError);
    });
  });
});
