import { describe, expect, it } from 'vitest';

import { PanelFilter, TreeReadsShown, treesWantedWith, type TreeReadStatus } from '@cdd/harness/graph/tree-read-shown';
import type { TreeReadSaid, TreeReadWith } from '@cdd/harness/graph/tree-reading';

// Card b4ff53a63098, step 5 (a): what a whole read of the trees says, the pane's reading status while it is out, the
// count that drops a read overtaken by a later one, and what the trees are wanted read with were each written in the
// Knowledge Graph's pane (explorer-filter.ts, graph-load.ts) and again in the File Explorer's (files-graph.ts).
const said = (over: Partial<TreeReadSaid> = {}): TreeReadSaid => ({ trees: [{}] as never, rebuiltBecause: '', filesWaiting: 0, page: '', openNodeIds: null, ...over });

class StatusTold implements TreeReadStatus {
  readonly told: string[] = [];
  begin(label: string): void { this.told.push(`begin ${label}`); }
  say(words: string): void { this.told.push(`say ${words}`); }
  end(): void { this.told.push('end'); }
  failed(cause: unknown, isOvertaken: boolean): void { this.told.push(`failed ${String(cause)}${isOvertaken ? ' overtaken' : ''}`); }
}

describe('A whole read of the trees a pane shows', () => {
  const shown = (isChosen = true) => {
    const status = new StatusTold();
    return { status, reads: new TreeReadsShown(status, () => ({ paths: ['a.md', 'b.md'], isChosen })) };
  };

  it('should say it reads the graph for the files listed while it is out, and end', async () => {
    const { status, reads } = shown();
    await reads.shown(Promise.resolve(said()));
    expect(status.told).toEqual(["begin Reading the session's graph for 2 files…", 'say ', 'end']);
  });

  it('should say why the graph was read whole again', async () => {
    const { status, reads } = shown();
    await reads.shown(Promise.resolve(said({ rebuiltBecause: 'the cdd server started' })));
    expect(status.told[1]).toBe("say The session's graph was read whole again: the cdd server started");
  });

  it('should say how many files are not read yet', async () => {
    const { status, reads } = shown();
    await reads.shown(Promise.resolve(said({ filesWaiting: 3 })));
    expect(status.told[1]).toBe('say 3 files are not read yet');
  });

  it('should say the graph holds no node of the choice, only while something is chosen', async () => {
    const chosen = shown(true);
    const none = shown(false);
    await chosen.reads.shown(Promise.resolve(said({ trees: [] })));
    await none.reads.shown(Promise.resolve(said({ trees: [] })));
    expect([chosen.status.told[1], none.status.told[1]]).toEqual(["say The session's graph holds no node of the chosen stages, practices and formats in the 2 files the page lists.", 'say ']);
  });

  it('should tell a read that failed, and end', async () => {
    const { status, reads } = shown();
    await reads.shown(Promise.reject(new Error('down')));
    expect(status.told.slice(1)).toEqual(['failed Error: down', 'end']);
  });

  describe('overtaken by a later read', () => {
    it('should say nothing, and tell its failure as overtaken', async () => {
      const { status, reads } = shown();
      let failFirst: (cause: unknown) => void = () => undefined;
      const first = reads.shown(new Promise<TreeReadSaid>((_landed, failed) => (failFirst = failed)));
      const second = reads.shown(Promise.resolve(said({ filesWaiting: 1 })));
      await second;
      failFirst(new Error('cut off'));
      await first;
      expect(status.told.filter((each) => !each.startsWith('begin'))).toEqual(['say 1 files are not read yet', 'end', 'failed Error: cut off overtaken', 'end']);
    });
  });
});

describe('What the trees are wanted read with', () => {
  const held: TreeReadWith = { filter: { stories: ['Story'] }, paths: ['a.md'] };

  it('should be the filter chosen, for the files listed, with the patterns and practices on', () => {
    expect(treesWantedWith({ filter: { stories: [] }, paths: ['a.md'], patterns: 'cdd_architecture', practices: ['stories'] }, null)).toEqual({ filter: { stories: [] }, paths: ['a.md'], answeredFor: 'cdd_architecture', practices: ['stories'] });
  });

  it('should be nothing before the panel has answered its practices or patterns, or while no file is listed', () => {
    expect([
      treesWantedWith({ filter: {}, paths: ['a.md'], patterns: null }, held),
      treesWantedWith({ filter: {}, paths: ['a.md'], patterns: '', practices: null }, held),
      treesWantedWith({ filter: {}, paths: [], patterns: '' }, held),
    ]).toEqual([null, null, null]);
  });

  it('should keep the trees as they were read while nothing is chosen', () => {
    expect(treesWantedWith({ filter: null, paths: ['a.md'], patterns: '' }, held)).toBe(held);
  });
});

// Card b4ff53a63098, step 7 (b): the Knowledge Graph's pane read the guidance panel's filter from its text itself.
describe("the guidance panel's filter, as its one text", () => {
  it('should answer what it chose, with the node types it shows', () => {
    const filter = new PanelFilter(JSON.stringify({ types: ['Epic', 'Story'], practices: ['stories'] }));
    expect({ chosen: filter.chosen, types: filter.types, isNothingChosen: filter.isNothingChosen }).toEqual({ chosen: { types: ['Epic', 'Story'], practices: ['stories'] }, types: ['Epic', 'Story'], isNothingChosen: false });
  });

  it('should answer nothing chosen for the text null', () => {
    const filter = new PanelFilter('null');
    expect({ chosen: filter.chosen, types: filter.types, isNothingChosen: filter.isNothingChosen }).toEqual({ chosen: null, types: [], isNothingChosen: true });
  });

  it('should show no practice while nothing is chosen, and the practices on otherwise', () => {
    expect([new PanelFilter('null').practicesShown(['stories']), new PanelFilter('{"types":["Epic"]}').practicesShown(['stories'])]).toEqual([[], ['stories']]);
  });

  it('should refuse a text that is no filter, naming it', () => {
    expect(() => new PanelFilter('{types').chosen).toThrow(/\{types/);
  });
});
