import { afterEach, describe, expect, it, vi } from 'vitest';

import { PageApi } from './page-api';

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
      await new PageApi('C:/dev/sandbox').post('/graph/load-practice-roots');
      expect(sent[0]?.get('X-CDD-Project')).toBe('C:/dev/sandbox');
    });
  });

  describe('with a page opened without a project', () => {
    it('should name no project, so the server works on its own', async () => {
      await new PageApi('').post('/graph/inventory');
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
    expect(await new PageApi('').post('/cdd/progress')).toEqual({ ok: 1 });
    expect(sends).toBe(2);
  });

  it('should throw the failure when the second send is not answered either', async () => {
    vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')));
    await expect(new PageApi('').post('/cdd/progress')).rejects.toThrow('Failed to fetch');
  });
  it('should not send an edit again, which may already have run', async () => {
    let sends = 0;
    vi.stubGlobal('fetch', () => { sends += 1; return Promise.reject(new TypeError('Failed to fetch')); });
    await expect(new PageApi('').post('/cdd/call', { tool: 'story.rename' })).rejects.toThrow('Failed to fetch');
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
      await expect(new PageApi('').post('/cdd/progress')).rejects.toThrow(
        /The Graph app's server .* did not answer \/cdd\/progress: it is not running\. Open the Graph app again .*app\.open.*Graph/,
      );
    });
  });

  // Only the progress read was sent again, so a graph read such as the inventory, whose server had stopped, was told it
  // may or may not have run (review of card eb57a32533bf).
  describe('with another read the page sends, sent again once and still unanswered', () => {
    it('should send it again once', async () => {
      let sends = 0;
      vi.stubGlobal('fetch', () => { sends += 1; return Promise.reject(new TypeError('Failed to fetch')); });
      await new PageApi('').post('/graph/inventory').catch(() => null);
      expect(sends).toBe(2);
    });

    it('should say the server is not running', async () => {
      vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')));
      await expect(new PageApi('').post('/graph/inventory')).rejects.toThrow(/did not answer \/graph\/inventory: it is not running/);
    });

    it('should know a read by its route, whatever session its path names', async () => {
      vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')));
      await expect(new PageApi('').post('/session/graph-fixes/graph-trees')).rejects.toThrow(/it is not running/);
    });
  });

  describe('with an edit that got no answer', () => {
    it('should say the edit may or may not have run, and to check before sending it again', async () => {
      vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')));
      await expect(new PageApi('').post('/cdd/call', { tool: 'story.rename' })).rejects.toThrow(
        /did not answer \/cdd\/call, so it may or may not have run: check whether its change was made before sending it again/,
      );
    });

    it('should not say the server is not running, which it does not know', async () => {
      vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')));
      await expect(new PageApi('').post('/cdd/call', { tool: 'story.rename' })).rejects.not.toThrow(/it is not running/);
    });
  });

  describe('with a page of another app', () => {
    it('should name that app and how to open it', async () => {
      vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')));
      await expect(new PageApi('', 'Kanban').post('/cdd/progress')).rejects.toThrow(/The Kanban app's server .*app\.open.*"Kanban"/);
    });
  });

  it('should leave a call the server answered with a failure as the server said it', async () => {
    vi.stubGlobal('fetch', () => Promise.resolve(Response.json({ error: 'ToolNotEnrolled' }, { status: 500 })));
    await expect(new PageApi('').post('/cdd/call')).rejects.toThrow('ToolNotEnrolled');
  });
});
