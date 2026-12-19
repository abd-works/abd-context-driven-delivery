import { afterEach, describe, expect, it, vi } from 'vitest';

import { ReadFailed } from '@cdd/cdd-browser-api';

import { PageApi, RESTART_WAITS_MS } from '@cdd/cdd-page-api';

// The Graph app's page, whose own server answers two reads of its own with no tool behind them.
const OF_THE_GRAPH = { app: 'Graph', ownReads: ['/cdd/progress', '/page-files'] };

// A page whose server does not come back, told at once rather than after the seconds a restart is waited out.
const NO_WAIT = { pause: () => Promise.resolve() };

// A page opened on a project names it on every call, so the server answers it in the session open in that project, the
// one the board shows as active.
describe('Open The Graph On The Session Open In A Project', () => {
  const sent: Headers[] = [];
  vi.stubGlobal('fetch', (_path: string, init?: RequestInit) => {
    sent.push(new Headers(init?.headers));
    return Promise.resolve(Response.json({}));
  });
  afterEach(() => {
    sent.length = 0;
  });

  describe('with a page opened at ?project=C:/dev/sandbox', () => {
    it('should name the project on every call', async () => {
      await new PageApi({ ...OF_THE_GRAPH, project: 'C:/dev/sandbox' }).post('/graph/load-practice-roots');
      expect(sent[0]?.get('X-CDD-Project')).toBe('C:/dev/sandbox');
    });
  });

  describe('with a page opened without a project', () => {
    it('should name no project, so the server works on its own', async () => {
      await new PageApi({ ...OF_THE_GRAPH, project: '' }).post('/graph/inventory');
      expect(sent[0]?.has('X-CDD-Project')).toBe(false);
    });
  });
});

// A request that got no answer because the connection closed under it is sent once more, as a browser does for a GET.
describe('A call the server did not answer', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('should be sent once more and answer what the second send answers', async () => {
    let sends = 0;
    vi.stubGlobal('fetch', () => (++sends === 1 ? Promise.reject(new TypeError('Failed to fetch')) : Promise.resolve(Response.json({ ok: 1 }))));
    expect(await new PageApi({ ...OF_THE_GRAPH, project: '' }).post('/cdd/progress')).toEqual({ ok: 1 });
    expect(sends).toBe(2);
  });

  it('should throw the failure when the second send is not answered either', async () => {
    vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')));
    await expect(new PageApi({ ...OF_THE_GRAPH, project: '', ...NO_WAIT }).post('/cdd/progress')).rejects.toThrow('Failed to fetch');
  });
  it('should not send an edit again, which may already have run', async () => {
    let sends = 0;
    vi.stubGlobal('fetch', () => { sends += 1; return Promise.reject(new TypeError('Failed to fetch')); });
    await expect(new PageApi({ ...OF_THE_GRAPH, project: '' }).post('/cdd/call', { tool: 'story.rename' })).rejects.toThrow('Failed to fetch');
    expect(sends).toBe(1);
  });
});

// An app's server stops when nothing keeps it running, as when the cdd server that started it was ended with its whole
// process tree; the page then says which app's server is gone and how to start it, not only "Failed to fetch". Only a
// read sent again once is known to be unanswered for that reason: an edit whose answer was lost may already have run, so
// the page says to check before sending it again (review of card 655cd85c8ec8).
describe('A call to an app server that does not answer', () => {
  afterEach(() => vi.unstubAllGlobals());

  describe('with a read sent again once and still unanswered', () => {
    it('should name the app server, the call, and how to start it again', async () => {
      vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')));
      await expect(new PageApi({ ...OF_THE_GRAPH, project: '', ...NO_WAIT }).post('/cdd/progress')).rejects.toThrow(
        /The Graph app's server .* did not answer \/cdd\/progress: it is not running\. Open the Graph app again from a chat, which starts its server/
      );
    });
  });

  // Only the progress read was sent again, so a graph read such as the inventory, whose server had stopped, was told it
  // may or may not have run (review of card eb57a32533bf).
  describe('with another read the page sends, sent again once and still unanswered', () => {
    it('should send it again after each wait of the restart', async () => {
      let sends = 0;
      vi.stubGlobal('fetch', () => { sends += 1; return Promise.reject(new TypeError('Failed to fetch')); });
      await new PageApi({ ...OF_THE_GRAPH, project: '', ...NO_WAIT }).post('/graph/inventory').catch(() => null);
      expect(sends).toBe(RESTART_WAITS_MS.length + 1);
    });

    it('should say the server is not running', async () => {
      vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')));
      await expect(new PageApi({ ...OF_THE_GRAPH, project: '', ...NO_WAIT }).post('/graph/inventory')).rejects.toThrow(/did not answer \/graph\/inventory: it is not running/);
    });

    it('should know a read by its route, whatever session its path names', async () => {
      vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')));
      await expect(new PageApi({ ...OF_THE_GRAPH, project: '', ...NO_WAIT }).post('/session/graph-fixes/graph-trees')).rejects.toThrow(/it is not running/);
    });
  });

  describe('with an edit that got no answer', () => {
    it('should say the edit may or may not have run, and to check before sending it again', async () => {
      vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')));
      await expect(new PageApi({ ...OF_THE_GRAPH, project: '' }).post('/cdd/call', { tool: 'story.rename' })).rejects.toThrow(
        /did not answer \/cdd\/call, so it may or may not have run: check whether its change was made before sending it again/,
      );
    });

    it('should not say the server is not running, which it does not know', async () => {
      vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')));
      await expect(new PageApi({ ...OF_THE_GRAPH, project: '' }).post('/cdd/call', { tool: 'story.rename' })).rejects.not.toThrow(/it is not running/);
    });
  });

  describe('with a page of another app', () => {
    it('should name that app and how to open it', async () => {
      vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')));
      await expect(new PageApi({ ...OF_THE_GRAPH, project: '', app: 'Kanban', ...NO_WAIT }).post('/cdd/progress')).rejects.toThrow(/The Kanban app's server .*Open the Kanban app again from a chat/);
    });
  });

  it('should leave a call the server answered with a failure as the server said it', async () => {
    vi.stubGlobal('fetch', () => Promise.resolve(Response.json({ error: 'ToolNotEnrolled' }, { status: 500 })));
    await expect(new PageApi({ ...OF_THE_GRAPH, project: '' }).post('/cdd/call')).rejects.toThrow('ToolNotEnrolled');
  });
});

// app.open stops the Graph app's server and starts it again, often in a newer runtime, which takes a few seconds; a page
// open meanwhile waits that out for a read, and once a newer build answers it says once that the page must be reloaded,
// since it still runs the older build's code (debug-20261216T161500, issue 267).
describe('A page open while its server restarts', () => {
  afterEach(() => vi.unstubAllGlobals());

  describe('with a read sent while the server is starting again', () => {
    it('should answer what the server answers once it is back', async () => {
      let sends = 0;
      vi.stubGlobal('fetch', () => (++sends <= 3 ? Promise.reject(new TypeError('Failed to fetch')) : Promise.resolve(Response.json({ ok: 1 }))));
      expect(await new PageApi({ ...OF_THE_GRAPH, project: '', ...NO_WAIT }).post('/graph/source')).toEqual({ ok: 1 });
    });

    it('should wait a few seconds in all before it says the server is not running', async () => {
      const waited: number[] = [];
      vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')));
      const pause = (ms: number) => { waited.push(ms); return Promise.resolve(); };
      await expect(new PageApi({ ...OF_THE_GRAPH, project: '', pause }).post('/graph/source')).rejects.toThrow(/did not answer \/graph\/source: it is not running/);
      expect(waited.reduce((sum, ms) => sum + ms, 0)).toBeGreaterThanOrEqual(5_000);
      expect(waited.reduce((sum, ms) => sum + ms, 0)).toBeLessThanOrEqual(10_000);
    });
  });

  describe('with an edit cut off by the restart', () => {
    it('should send it once and say it may or may not have run', async () => {
      let sends = 0;
      vi.stubGlobal('fetch', () => { sends += 1; return Promise.reject(new TypeError('Failed to fetch')); });
      await expect(new PageApi({ ...OF_THE_GRAPH, project: '', ...NO_WAIT }).post('/cdd/call', { tool: 'story.rename' })).rejects.toThrow(/may or may not have run/);
      expect(sends).toBe(1);
    });
  });

  describe('with a server of another build than the page was loaded from', () => {
    const answeredBy = (build: string | null) => () => Promise.resolve(Response.json({}, { headers: build ? { 'X-CDD-Build': build } : {} }));

    it('should say the app was updated and the page must be reloaded', async () => {
      vi.stubGlobal('fetch', answeredBy('runtime-6e4857dd1c6a'));
      const api = new PageApi({ ...OF_THE_GRAPH, project: '', build: 'runtime-e093838109f6' });
      const told: string[] = [];
      api.onServerUpdated((notice) => told.push(notice));
      await api.post('/graph/source');
      expect(told).toEqual(['The Graph app was updated: reload this page']);
    });

    it('should say it once, however many answers follow', async () => {
      vi.stubGlobal('fetch', answeredBy('runtime-6e4857dd1c6a'));
      const api = new PageApi({ ...OF_THE_GRAPH, project: '', build: 'runtime-e093838109f6' });
      const told: string[] = [];
      api.onServerUpdated((notice) => told.push(notice));
      await api.post('/graph/source');
      await api.post('/graph/inventory');
      expect(told).toHaveLength(1);
    });

    it('should tell a listener that comes after the update', async () => {
      vi.stubGlobal('fetch', answeredBy('runtime-6e4857dd1c6a'));
      const api = new PageApi({ ...OF_THE_GRAPH, project: '', build: 'runtime-e093838109f6' });
      await api.post('/graph/source');
      const told: string[] = [];
      api.onServerUpdated((notice) => told.push(notice));
      expect(told).toHaveLength(1);
    });
  });

  describe('with a server of the build the page was loaded from', () => {
    it('should say nothing', async () => {
      vi.stubGlobal('fetch', () => Promise.resolve(Response.json({}, { headers: { 'X-CDD-Build': 'runtime-e093838109f6' } })));
      const api = new PageApi({ ...OF_THE_GRAPH, project: '', build: 'runtime-e093838109f6' });
      const told: string[] = [];
      api.onServerUpdated((notice) => told.push(notice));
      await api.post('/graph/source');
      expect(told).toEqual([]);
    });
  });
});

// A repin or an install restarts the cdd server behind the Graph app's server, which cuts off a call it was running
// (ToolCallStopped), such as the panel's long wait on guidance-selection-after; the Graph app's server answers that as cut
// off, and the page sends a read again once the server is back, as it does a read with no answer (issue 267).
describe('A call the cdd server cut off by restarting', () => {
  afterEach(() => vi.unstubAllGlobals());
  const cutOff = () => Response.json({ error: 'ToolCallStopped: session.guidance_selection_after was cut off before it finished' }, { status: 503, headers: { 'X-CDD-Cut-Off': '1' } });
  const GUIDANCE_AFTER = '/session/C%3A%2Fdev%2Fabd-context-driven-delivery%2F.sessions%2Fgraph-fixes%2Fsession.json/guidance-selection-after';

  describe('with a read, such as the wait on the guidance selection of a session named by its file', () => {
    it('should send it again and answer what the server answers once it is back', async () => {
      let sends = 0;
      vi.stubGlobal('fetch', () => Promise.resolve(++sends <= 2 ? cutOff() : Response.json({ version: 4 })));
      expect(await new PageApi({ ...OF_THE_GRAPH, project: '', ...NO_WAIT }).post(GUIDANCE_AFTER)).toEqual({ version: 4 });
    });

    it("should say the server's words when it stays cut off", async () => {
      vi.stubGlobal('fetch', () => Promise.resolve(cutOff()));
      await expect(new PageApi({ ...OF_THE_GRAPH, project: '', ...NO_WAIT }).post(GUIDANCE_AFTER)).rejects.toThrow(/was cut off before it finished/);
    });

    // Card 17d7688e8ff0: a read the restart cut off was told as any failure, so the Story UI said nothing was saved.
    it('should fail as a read the restart cut off, of the kind the server named, when it stays cut off', async () => {
      vi.stubGlobal('fetch', () => Promise.resolve(cutOff()));
      const failed = await new PageApi({ ...OF_THE_GRAPH, project: '', ...NO_WAIT }).post(GUIDANCE_AFTER).catch((failure: unknown) => failure);
      expect([failed instanceof ReadFailed, (failed as ReadFailed).kind]).toEqual([true, 'ToolCallStopped']);
    });

    it('should fail as a read the cdd server did not answer, when the page server names no cdd server', async () => {
      vi.stubGlobal('fetch', () => Promise.resolve(Response.json({ error: 'The cdd server is not connected: nothing answered', kind: 'CddNotConnected' }, { status: 503, headers: { 'X-CDD-Cut-Off': '1' } })));
      const failed = await new PageApi({ ...OF_THE_GRAPH, project: '', ...NO_WAIT }).post(GUIDANCE_AFTER).catch((failure: unknown) => failure);
      expect((failed as ReadFailed).kind).toBe('CddNotConnected');
    });

    it('should fail as a read no server answered, saying the app server is not running', async () => {
      vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')));
      const failed = await new PageApi({ ...OF_THE_GRAPH, project: '', ...NO_WAIT }).post(GUIDANCE_AFTER).catch((failure: unknown) => failure);
      expect([failed instanceof ReadFailed, /it is not running/.test(String((failed as Error).message))]).toEqual([true, true]);
    });

    it('should send it again when it got no answer at all', async () => {
      let sends = 0;
      vi.stubGlobal('fetch', () => (++sends === 1 ? Promise.reject(new TypeError('Failed to fetch')) : Promise.resolve(Response.json({ version: 4 }))));
      expect(await new PageApi({ ...OF_THE_GRAPH, project: '', ...NO_WAIT }).post(GUIDANCE_AFTER)).toEqual({ version: 4 });
    });
  });

  // Card 13c17fe549d7: the Node Editor's read of a node, by its file and path, was on no hand list of reads, so a restart
  // left it on 'Could not read'; the reads now come from the @idempotent marks the install writes.
  describe("with a node's read, such as a story's show in the Node Editor", () => {
    it('should send it again and answer what the server answers once it is back', async () => {
      let sends = 0;
      vi.stubGlobal('fetch', () => Promise.resolve(++sends === 1 ? cutOff() : Response.json({ actor: 'Customer' })));
      expect(await new PageApi({ ...OF_THE_GRAPH, project: '', ...NO_WAIT }).post('/story/.context%2Fstory-map.md/sell-books%2Ffill-cart%2Fadd-book-to-cart/show')).toEqual({ actor: 'Customer' });
    });
  });

  describe('with an edit', () => {
    it("should send it once and say the server's words", async () => {
      let sends = 0;
      vi.stubGlobal('fetch', () => { sends += 1; return Promise.resolve(cutOff()); });
      await expect(new PageApi({ ...OF_THE_GRAPH, project: '', ...NO_WAIT }).post('/cdd/call', { tool: 'story.rename' })).rejects.toThrow(/was cut off before it finished/);
      expect(sends).toBe(1);
    });

    it('should not fail as a read made again, since it may have been saved', async () => {
      vi.stubGlobal('fetch', () => Promise.resolve(cutOff()));
      const failed = await new PageApi({ ...OF_THE_GRAPH, project: '', ...NO_WAIT }).post('/cdd/call', { tool: 'story.rename' }).catch((failure: unknown) => failure);
      expect(failed instanceof ReadFailed).toBe(false);
    });
  });
});
