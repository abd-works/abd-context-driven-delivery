import { afterEach, describe, expect, it, vi } from 'vitest';

import { CddCallRefused } from '@cdd/cdd-shared';

import { PageApi } from '@cdd/cdd-page-api';

// The Graph app's page, whose own server answers two reads of its own with no tool behind them.
const OF_THE_GRAPH = { app: 'Graph', ownReads: ['/cdd/progress', '/page-files'] };

// The page's server answers a call a tool refused with 400 and the tool's words; the page throws it as a refusal, which a
// node view's form shows as its answer, rather than as a failure of the page (issue 266).
describe('A call the server refuses', () => {
  afterEach(() => vi.unstubAllGlobals());
  const REFUSAL = 'write_missing_scenarios on Open Any Board refused: Open Any Board has no scenarios yet: add one first (story.new_scenario)';

  it('should be thrown as a refusal', async () => {
    vi.stubGlobal('fetch', () => Promise.resolve(Response.json({ error: REFUSAL }, { status: 400 })));
    await expect(new PageApi({ ...OF_THE_GRAPH, project: '' }).post('/story/write-missing-scenarios')).rejects.toBeInstanceOf(CddCallRefused);
  });

  it("should say the server's words", async () => {
    vi.stubGlobal('fetch', () => Promise.resolve(Response.json({ error: REFUSAL, diagnosis: 'I just encountered an error' }, { status: 400 })));
    await expect(new PageApi({ ...OF_THE_GRAPH, project: '' }).post('/graph/inventory')).rejects.toThrow(REFUSAL);
  });

  it('should throw a failure of the server as a failure, not a refusal', async () => {
    vi.stubGlobal('fetch', () => Promise.resolve(Response.json({ error: 'cdd story.rename failed: KeyError' }, { status: 500 })));
    const failure = await new PageApi({ ...OF_THE_GRAPH, project: '' }).post('/story/rename').catch((caught: unknown) => caught);
    expect(failure).not.toBeInstanceOf(CddCallRefused);
  });
});
