// Where the session's nodes are written, as every page reads it, through the base (harness/graph/node-sources.ts): the lines
// of a node, the members a file's lines reach, and the nodes a file holds. No app reads them from the session itself
// (card cb64efdd777e).
import { describe, expect, it } from 'vitest';

import { NodeSources, type NodeSourcesRead } from '@cdd/harness/graph/node-sources';

type Range = { path: string; start: number; end: number };

// A session that answers what it is given for each read, and counts the reads.
function session(answer: unknown = []) {
  const asked: string[] = [];
  const read = {
    graphNodeRanges: async (nodeId: string) => (asked.push(`ranges ${nodeId}`), answer),
    graphMembers: async (file?: string) => (asked.push(`members ${file}`), answer),
    fileNodes: async (path: string) => (asked.push(`nodes ${path}`), answer),
  } as unknown as NodeSourcesRead<Range, unknown, unknown>;
  return { sources: new NodeSources(() => read), asked };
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
});
