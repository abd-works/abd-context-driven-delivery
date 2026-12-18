// What a page reads of the session's graph beside its trees, through the base (harness/graph/session-graph-reads.ts):
// the lines of a node, the members a file's lines reach, the nodes a file holds, the filter the session narrows its
// graph to, and the fix of the rules a view shows broken. No app reads them from the session itself (card cb64efdd777e).
import { describe, expect, it } from 'vitest';

import { SessionGraphReads, type SessionGraphRead } from '@cdd/harness/graph/session-graph-reads';

type Range = { path: string; start: number; end: number };

// A session that answers what it is given for each read, and counts the reads.
function session(answer: unknown = []) {
  const asked: string[] = [];
  const read = {
    graphNodeRanges: async (nodeId: string) => (asked.push(`ranges ${nodeId}`), answer),
    graphMembers: async (file?: string) => (asked.push(`members ${file}`), answer),
    fileNodes: async (path: string) => (asked.push(`nodes ${path}`), answer),
    graphFilter: async () => (asked.push('filter'), answer),
    graphFixPrompt: async (paths: string[], nodeFilter: unknown, rule: string, nodeId: string) => (asked.push(`fix ${paths.join(',')} ${JSON.stringify(nodeFilter)} ${rule} ${nodeId}`), answer),
  } as unknown as SessionGraphRead<Range, unknown, unknown>;
  return { sources: new SessionGraphReads(() => read), asked };
}

describe("the sources of the session's nodes", () => {
  it('should answer the lines of a node in the paths shown', async () => {
    const ranges: Range[] = [{ path: 'story-map.md', start: 3, end: 5 }];
    expect(await session(ranges).sources.rangesOf('stories:Story:one', ['story-map.md'])).toEqual(ranges);
  });

  it('should read no lines of a node while no path is shown', async () => {
    const { sources, asked } = session();
    await sources.rangesOf('stories:Story:one', []);
    expect(asked).toEqual([]);
  });

  it('should answer no members for a file the session answers nothing of', async () => {
    expect(await session(null).sources.membersOf('cart.py')).toEqual([]);
  });

  it('should fail a read the session answers with no list, saying what it answered', async () => {
    await expect(session({ error: 'no session' }).sources.nodesIn('cart.py')).rejects.toThrow('The nodes of cart.py did not read: no session');
  });

  it('should answer the filter the session narrows its graph to', async () => {
    expect(await session({ practices: ['stories'] }).sources.filter()).toEqual({ practices: ['stories'] });
  });

  it('should ask the fix of a rule on a node for the files shown, with no node filter of its own', async () => {
    const { sources, asked } = session('Fix it');
    expect([await sources.fixPrompt(['story-map.md'], 'one-actor', 'stories:Story:one'), asked]).toEqual(['Fix it', ['fix story-map.md {} one-actor stories:Story:one']]);
  });
});

// Card b4ff53a63098, step 5 (a): Go to file on a fold-out was worked out in the File Explorer's page.
describe('the lines Go to file on a fold-out opens', () => {
  it("should be the lines of the fold-out's node in the paths shown", async () => {
    const ranges: Range[] = [{ path: 'ticket.py', start: 3, end: 9 }];
    const { sources, asked } = session(ranges);
    expect([await sources.linesOf({ kind: 'member', id: 'ticket.close', path: 'ticket.py', startLine: 0, endLine: 0, text: '' }, ['ticket.py']), asked]).toEqual([ranges, ['ranges ticket.close']]);
  });

  it('should be the lines a section a markdown link opens names, read from nothing', async () => {
    const { sources, asked } = session();
    expect([await sources.linesOf({ kind: 'section', id: '', path: 'docs/a.md', startLine: 4, endLine: 8, text: 'Intro' }, ['docs/a.md']), asked]).toEqual([[{ path: 'docs/a.md', start_line: 4, end_line: 8, content: 'Intro', anchor: '' }], []]);
  });
});
