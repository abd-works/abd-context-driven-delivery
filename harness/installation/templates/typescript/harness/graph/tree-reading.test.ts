import { describe, expect, it, vi } from 'vitest';
import type { ChangedNodeData } from '@cdd/space/session/session';
import { DrawnEdits } from '@cdd/harness/graph/drawn-edits';
import { ExplorerTrees, carryFirstIds } from '@cdd/harness/graph/explorer-trees';
import { NodeTree } from '@cdd/harness/graph/node-tree';
import { OpenNodesShown } from '@cdd/harness/graph/open-nodes';
import type { TreeReadWith } from '@cdd/harness/graph/tree-reading';
import { FakeReads, HeldBranchReads, HeldReads, STORIES, changed, entry, settled, treeWanting } from './node-tree-fixtures';

// The reading of a tree of nodes (TreeReading), through the tree that holds it (NodeTree), on a fake session: what it
// reads on opening, on a branch opened, and after an edit of the graph, and when it reads for what the pane wants, so the
// behaviour holds while the apps' own reading moves into it (fourth judge of card 5257b958bc64, fault 8).

// A tree read once on fake reads, with what it told as failed and how many times it read whole again.
async function treeRead(reads: FakeReads) {
  let shown = ExplorerTrees.NONE;
  const failed: string[] = [];
  const whole = { count: 0 };
  const drawn = new DrawnEdits<ExplorerTrees>(ExplorerTrees.NONE, (trees) => void (shown = trees), carryFirstIds);
  const tree = new NodeTree(drawn, () => shown, () => reads, (reason, doing) => failed.push(`${doing}: ${reason}`), 'the tree');
  const readWith = { filter: {}, paths: ['story-map.md'] };
  tree.joinedBy({ wanted: () => readWith, readsWhole: async (reading) => { whole.count += 1; await reading; } });
  await tree.read(readWith, () => true);
  reads.asked.length = 0;
  return { tree, failed, whole, shown: () => shown };
}

// The open nodes a pane of page keeps, which name the page its tree is read for.
function keeping(page: string): OpenNodesShown {
  return new OpenNodesShown(page, () => ({ trees: ExplorerTrees.NONE, openBranch: async () => undefined }), () => ({ graphNodesShown: async () => null }), () => undefined);
}

describe('the reading of a tree of nodes (TreeReading)', () => {
  describe('read on opening', () => {
    it('should read the trees whole once', async () => {
      const reads = new FakeReads();
      let shown = ExplorerTrees.NONE;
      const tree = new NodeTree(new DrawnEdits<ExplorerTrees>(ExplorerTrees.NONE, (trees) => void (shown = trees)), () => shown, () => reads, () => undefined, 'the tree');
      await tree.read({ filter: {}, paths: ['story-map.md'] }, () => true);
      expect([reads.asked, shown.nodeOf('id:sell-books')?.name]).toEqual([['graph_trees'], 'sell-books']);
    });
  });

  describe('read for a page', () => {
    it('should read the trees for the page of the first pane shown that names one, and say the nodes it shows open', async () => {
      const reads = new FakeReads();
      reads.openNodeIds = ['id:sell-books'];
      let shown = ExplorerTrees.NONE;
      const tree = new NodeTree(new DrawnEdits<ExplorerTrees>(ExplorerTrees.NONE, (trees) => void (shown = trees)), () => shown, () => reads, () => undefined, 'the tree');
      const readWith = { filter: {}, paths: ['story-map.md'] };
      tree.joinedBy({ wanted: () => readWith, isShown: () => false, openNodes: keeping('file-explorer'), readsWhole: async (reading) => void (await reading) });
      tree.joinedBy({ wanted: () => readWith, openNodes: keeping('knowledge-graph'), readsWhole: async (reading) => void (await reading) });
      const said = await tree.readWanted();
      expect([reads.asked, said.page, said.openNodeIds]).toEqual([['graph_trees for knowledge-graph'], 'knowledge-graph', ['id:sell-books']]);
    });

    it('should say none of the nodes shown open when the session names none for the page', async () => {
      const reads = new FakeReads();
      let shown = ExplorerTrees.NONE;
      const tree = new NodeTree(new DrawnEdits<ExplorerTrees>(ExplorerTrees.NONE, (trees) => void (shown = trees)), () => shown, () => reads, () => undefined, 'the tree');
      const readWith = { filter: {}, paths: ['story-map.md'] };
      tree.joinedBy({ wanted: () => readWith, openNodes: keeping('knowledge-graph'), readsWhole: async (reading) => void (await reading) });
      expect((await tree.readWanted()).openNodeIds).toEqual([]);
    });

    it('should read the trees for the page only, never again without it, when the session refuses the read', async () => {
      const reads = new FakeReads();
      const graphTrees = reads.graphTrees.bind(reads);
      reads.graphTrees = async (paths, filter, page) => {
        if (page) {
          reads.asked.push(`graph_trees for ${page}`);
          throw new Error("TypeError: Session.graph_trees() got an unexpected keyword argument 'page'");
        }
        return graphTrees(paths, filter, page);
      };
      let shown = ExplorerTrees.NONE;
      const tree = new NodeTree(new DrawnEdits<ExplorerTrees>(ExplorerTrees.NONE, (trees) => void (shown = trees)), () => shown, () => reads, () => undefined, 'the tree');
      tree.joinedBy({ wanted: () => ({ filter: {}, paths: ['story-map.md'] }), openNodes: keeping('knowledge-graph'), readsWhole: async (reading) => void (await reading) });
      const read = await tree.readWanted().then(() => 'read', () => 'refused');
      expect([reads.asked, read, shown.nodeOf('id:sell-books')]).toEqual([['graph_trees for knowledge-graph'], 'refused', null]);
    });

    it('should read a branch opened on a page for that page', async () => {
      const reads = new FakeReads({ 'id:sell-books/check-out': entry('sell-books/check-out', [entry('sell-books/check-out/pay')]) });
      const { tree } = await treeRead(reads);
      await tree.openBranch('id:sell-books/check-out', 'knowledge-graph');
      expect(reads.asked).toEqual(['graph_branch id:sell-books/check-out on knowledge-graph']);
    });

    it('should read again no branch held that the whole read answered open', async () => {
      const reads = new FakeReads({ 'id:sell-books/check-out': entry('sell-books/check-out', [entry('sell-books/check-out/pay')]) });
      const { tree } = await treeRead(reads);
      await tree.openBranch('id:sell-books/check-out');
      reads.trees = [entry('', [entry('sell-books', [entry('sell-books/fill-cart', [entry('sell-books/fill-cart/add-book')]), entry('sell-books/check-out', [entry('sell-books/check-out/pay')])])])];
      reads.asked.length = 0;
      await tree.read({ filter: { types: ['Story'] }, paths: ['story-map.md'] }, () => true);
      expect(reads.asked).toEqual(['graph_trees']);
    });
  });

  describe('a branch opened', () => {
    it('should read the branch once, when first opened, and put it in its place', async () => {
      const reads = new FakeReads({ 'id:sell-books/check-out': entry('sell-books/check-out', [entry('sell-books/check-out/pay')]) });
      const { tree, shown } = await treeRead(reads);
      await tree.openBranch('id:sell-books/check-out');
      expect([reads.asked, shown().nodeOf('id:sell-books/check-out/pay')?.name]).toEqual([['graph_branch id:sell-books/check-out'], 'pay']);
    });

    it('should read the branch again with the trees, with every other entry held open, on a whole read', async () => {
      const reads = new FakeReads({ 'id:sell-books/check-out': entry('sell-books/check-out', [entry('sell-books/check-out/pay')]) });
      const { tree, shown } = await treeRead(reads);
      await tree.openBranch('id:sell-books/check-out');
      reads.asked.length = 0;
      await tree.read({ filter: {}, paths: ['story-map.md'] }, () => true);
      // sell-books and fill-cart came with their entries in the answer, so only check-out, left out there, is read again.
      expect([reads.asked, shown().nodeOf('id:sell-books/check-out/pay')?.name]).toEqual([['graph_trees', 'graph_branch id:sell-books/check-out'], 'pay']);
    });
  });

  describe('after an edit of the graph', () => {
    it('should read again only the entry above the node renamed, never the trees whole', async () => {
      const reads = new FakeReads({ 'id:sell-books/fill-cart': entry('sell-books/fill-cart', [entry('sell-books/fill-cart/add-books', [], 0)]) });
      const { tree, whole, shown } = await treeRead(reads);
      await tree.changedAt([changed('sell-books/fill-cart/add-book', 'sell-books/fill-cart/add-books')]);
      expect([reads.asked, whole.count, shown().nodeOf('id:sell-books/fill-cart/add-books')?.name]).toEqual([['graph_branch id:sell-books/fill-cart'], 0, 'add-books']);
    });

    it('should walk up to the entry above, when the graph no longer holds the entry', async () => {
      const reads = new FakeReads({ 'id:sell-books/fill-cart': null, 'id:sell-books': entry('sell-books', [entry('sell-books/check-out')]) });
      const { tree, whole, shown } = await treeRead(reads);
      await tree.changedAt([changed('sell-books/fill-cart/add-book', null)]);
      expect([reads.asked, whole.count, shown().nodeOf('id:sell-books/fill-cart')]).toEqual([['graph_branch id:sell-books/fill-cart', 'graph_branch id:sell-books'], 0, null]);
    });

    it('should read an entry once more after its read out lands, for an edit of it made while that read was out, however many such edits come', async () => {
      const reads = new HeldBranchReads({ 'id:sell-books/fill-cart': entry('sell-books/fill-cart', [entry('sell-books/fill-cart/add-books', [], 0)]) });
      const { tree, shown } = await treeRead(reads);
      const first = tree.changedAt([changed('sell-books/fill-cart/add-book', 'sell-books/fill-cart/add-books')]);
      await settled();
      reads.branches['id:sell-books/fill-cart'] = entry('sell-books/fill-cart', [entry('sell-books/fill-cart/add-many-books', [], 0)]);
      const second = tree.changedAt([changed('sell-books/fill-cart/add-books', 'sell-books/fill-cart/add-many-books')]);
      const third = tree.changedAt([changed('sell-books/fill-cart/add-many-books', 'sell-books/fill-cart/add-many-books')]);
      reads.answerAll();
      await settled();
      reads.answerAll();
      await Promise.all([first, second, third]);
      expect([reads.asked, shown().nodeOf('id:sell-books/fill-cart/add-many-books')?.name]).toEqual([['graph_branch id:sell-books/fill-cart', 'graph_branch id:sell-books/fill-cart'], 'add-many-books']);
    });

    it('should read the trees whole once no entry above is held either', async () => {
      const reads = new FakeReads({});
      const { tree, whole } = await treeRead(reads);
      await tree.changedAt([changed('sell-books/fill-cart/add-book', null)]);
      // The base reads the trees whole itself once no entry above is held, with every branch the trees held.
      expect([reads.asked.slice(0, 4), whole.count]).toEqual([['graph_branch id:sell-books/fill-cart', 'graph_branch id:sell-books', 'graph_branch id:', 'graph_trees'], 1]);
    });
  });

  describe('an entry whose read again failed', () => {
    it('should tell the failure once and read the entry again at the next edit', async () => {
      const reads = new FakeReads({ 'id:sell-books/fill-cart': new Error('the server is restarting'), 'id:sell-books/check-out': entry('sell-books/check-out') });
      const { tree, failed } = await treeRead(reads);
      await tree.changedAt([changed('sell-books/fill-cart/add-book', null)]);
      await tree.changedAt([changed('sell-books/check-out', 'sell-books/check-out')]);
      expect([reads.asked, failed]).toEqual([
        ['graph_branch id:sell-books/fill-cart', 'graph_branch id:sell-books/check-out', 'graph_branch id:sell-books/fill-cart'],
        ['Reading id:sell-books/fill-cart again in the tree after an edit of the graph: the server is restarting'],
      ]);
    });

    it('should stop reading it again once a read of it answers', async () => {
      const reads = new FakeReads({ 'id:sell-books/fill-cart': new Error('the server is restarting'), 'id:sell-books/check-out': entry('sell-books/check-out') });
      const { tree } = await treeRead(reads);
      await tree.changedAt([changed('sell-books/fill-cart/add-book', null)]);
      reads.branches['id:sell-books/fill-cart'] = entry('sell-books/fill-cart');
      await tree.changedAt([changed('sell-books/check-out', 'sell-books/check-out')]);
      reads.asked.length = 0;
      await tree.changedAt([changed('sell-books/check-out', 'sell-books/check-out')]);
      expect(reads.asked).toEqual(['graph_branch id:sell-books/check-out']);
    });
  });

  describe('read for what the pane wants', () => {
    it('should read the trees once with what the pane wants', async () => {
      const reads = new FakeReads();
      const { tree } = treeWanting(reads, { current: STORIES });
      await tree.readWanted();
      expect([reads.asked, tree.hasRead, tree.shown]).toEqual([['graph_trees'], true, STORIES]);
    });

    it('should hold a want that differs only by fewer of the node types it was read with, so it needs no read', async () => {
      const reads = new FakeReads();
      const want = { current: { ...STORIES, filter: { ...STORIES.filter, types: ['Story', 'Scenario'] } } as TreeReadWith | null };
      const { tree } = treeWanting(reads, want);
      await tree.readWanted();
      want.current = STORIES;
      expect([tree.holdsWanted, tree.holdsPractices(['stories']), tree.holdsPractices(['ux'])]).toEqual([true, true, false]);
    });

    it('should read every node type either read once the types wanted are not all held, so a stage turned off and on again finds its nodes', async () => {
      const reads = new FakeReads();
      const graphTrees = vi.spyOn(reads, 'graphTrees');
      const want = { current: STORIES as TreeReadWith | null };
      const { tree } = treeWanting(reads, want);
      await tree.readWanted();
      want.current = { ...STORIES, filter: { ...STORIES.filter, types: ['Scenario'] } };
      await tree.readWanted();
      expect(graphTrees.mock.calls[1]).toEqual([['story-map.md'], { stages: ['scenarios'], types: ['Scenario', 'Story'] }, '']);
    });

    it('should read again once the read out lands, for a want changed while it was out that the trees do not hold', async () => {
      const reads = new HeldReads();
      const want = { current: STORIES as TreeReadWith | null };
      const { tree, whole } = treeWanting(reads, want);
      const reading = tree.readWanted();
      await settled();
      expect(tree.isReading).toBe(true);
      want.current = { ...STORIES, paths: ['other.md'] };
      tree.owesTrees();
      reads.out.shift()!();
      await settled();
      reads.out.shift()?.();
      await reading;
      await settled();
      reads.out.shift()?.();
      await settled();
      expect([reads.asked.filter((asked) => asked === 'graph_trees').length, whole.count, tree.shown]).toEqual([2, 0, want.current]);
    });

    it('should show no trees once the read out lands, for a want emptied while it was out, though the pane reads nothing whole while nothing is wanted', async () => {
      const reads = new HeldReads();
      const want = { current: STORIES as TreeReadWith | null };
      let shown = ExplorerTrees.NONE;
      // The person empties the guidance panel's choice as the read answers, the way the Knowledge Graph's want empties.
      const drawn = new DrawnEdits<ExplorerTrees>(ExplorerTrees.NONE, (trees) => {
        shown = trees;
        if (trees.entries.length && want.current) {
          want.current = null;
          tree.owesTrees();
        }
      }, carryFirstIds);
      const tree = new NodeTree<ChangedNodeData>(drawn, () => shown, () => reads, () => undefined, 'the tree');
      tree.joinedBy({ wanted: () => want.current, readsWhole: async (reading) => void (await reading) });
      const reading = tree.readWanted();
      await settled();
      reads.out.shift()!();
      await reading;
      await settled();
      expect([shown.entries.length, tree.shown]).toEqual([0, null]);
    });

    it('should read the counts once the read out lands, never while it is out', async () => {
      const reads = new HeldReads();
      const { tree } = treeWanting(reads, { current: STORIES });
      const reading = tree.readWanted();
      await settled();
      await tree.countAgain();
      expect(reads.asked).toEqual(['graph_trees']);
      reads.out.shift()!();
      await reading;
      await settled();
      expect(reads.asked.map((asked) => asked.split(' ')[0])).toEqual(['graph_trees', 'graph_violation_totals']);
    });
  });

  // Card 17d7688e8ff0, B1 for the File Explorer: when to read moves out of the app's graph list into the base.
  describe('a want the pane says may have changed (wantChecked)', () => {
    it('should read the trees whole on the first check, and not again while the want stays the same', async () => {
      const reads = new FakeReads();
      const { tree, whole } = treeWanting(reads, { current: STORIES });
      tree.wantChecked();
      await settled();
      tree.wantChecked();
      await settled();
      expect([reads.asked, whole.count]).toEqual([['graph_trees'], 1]);
    });

    it('should read the trees whole again for what the answer depends on beside the files and filter, such as the areas laid over the graph', async () => {
      const reads = new FakeReads();
      const want = { current: { ...STORIES, answeredFor: 'areas 0' } as TreeReadWith | null };
      const { tree } = treeWanting(reads, want);
      tree.wantChecked();
      await settled();
      want.current = { ...STORIES, answeredFor: 'areas 1' };
      tree.wantChecked();
      await settled();
      expect(reads.asked.filter((asked) => asked === 'graph_trees')).toEqual(['graph_trees', 'graph_trees']);
    });

    // Card 17d7688e8ff0, sixth judge's fault 3: the Knowledge Graph's own deciding moves into the base, so the base's
    // check reads the counts, waits for the pane's first want and reads a practice turned on that the trees lack.
    it('should read nothing while the pane wants nothing yet, such as before the guidance panel answered', async () => {
      const reads = new FakeReads();
      const { tree, whole } = treeWanting(reads, { current: null });
      tree.wantChecked();
      await settled();
      expect([reads.asked, whole.count, tree.hasRead]).toEqual([[], 0, false]);
    });

    it('should read again only the counts for a change of what the pane counts, never the trees', async () => {
      const reads = new FakeReads();
      const counted = { current: 'rules a' };
      const { tree } = treeWanting(reads, { current: STORIES }, counted);
      tree.wantChecked();
      await settled();
      counted.current = 'rules b';
      tree.wantChecked();
      await settled();
      expect(reads.asked.map((asked) => asked.split(' ')[0])).toEqual(['graph_trees', 'graph_violation_totals']);
    });

    it('should read the counts once the read out lands, for a change of what the pane counts while it was out', async () => {
      const reads = new HeldReads();
      const counted = { current: 'rules a' };
      const { tree } = treeWanting(reads, { current: STORIES }, counted);
      tree.wantChecked();
      await settled();
      counted.current = 'rules b';
      tree.wantChecked();
      await settled();
      expect(reads.asked).toEqual(['graph_trees']);
      reads.out.shift()!();
      await settled();
      await settled();
      expect(reads.asked.map((asked) => asked.split(' ')[0])).toEqual(['graph_trees', 'graph_violation_totals']);
    });

    it('should read the trees whole for a practice turned on that the trees do not hold, though the filter is the same', async () => {
      const reads = new FakeReads();
      const want = { current: { ...STORIES, practices: ['stories'] } as TreeReadWith | null };
      const { tree } = treeWanting(reads, want);
      tree.wantChecked();
      await settled();
      want.current = { ...STORIES, practices: ['stories', 'ux'] };
      tree.wantChecked();
      await settled();
      expect(reads.asked.filter((asked) => asked === 'graph_trees')).toEqual(['graph_trees', 'graph_trees']);
    });

    it('should read nothing for a practice turned off, or turned on again while the trees hold it or were read for it', async () => {
      const reads = new FakeReads();
      const want = { current: { ...STORIES, practices: ['stories', 'ux'] } as TreeReadWith | null };
      const { tree } = treeWanting(reads, want);
      tree.wantChecked();
      await settled();
      for (const practices of [['ux'], [], ['stories'], ['stories', 'ux']]) {
        want.current = { ...STORIES, practices };
        tree.wantChecked();
        await settled();
      }
      expect(reads.asked).toEqual(['graph_trees']);
    });
  });

  // Seventh judge of card 17d7688e8ff0, F4: a pane's own tree let go once the page's tree holds its trees for it.
  describe('a tree let go while its whole read is out', () => {
    it('should drop the read when it lands, holding no trees and saying it holds none, and read whole once shown again', async () => {
      const reads = new HeldReads();
      const { tree, shownPane } = treeWanting(reads, { current: STORIES });
      tree.wantChecked();
      await settled();
      shownPane.current = false;
      tree.wantChecked();
      tree.letGo();
      reads.out.splice(0).forEach((answer) => answer());
      await settled();
      const heldOnceLanded = [tree.trees.entries.length, tree.holdsWanted, tree.shown];
      shownPane.current = true;
      tree.wantChecked();
      await settled();
      reads.out.splice(0).forEach((answer) => answer());
      await settled();
      expect([heldOnceLanded, reads.asked.filter((asked) => asked === 'graph_trees').length, tree.trees.entries.length]).toEqual([[0, false, null], 2, 1]);
    });
  });

  describe("a whole read followed for the cdd server's progress", () => {
    it('should show each step the cdd server reports while the read is out, and that it reads no longer once it lands', async () => {
      const reads = new HeldReads();
      const { tree } = treeWanting(reads, { current: STORIES });
      const progress: { isReading: boolean; log: string[] }[] = [];
      const api = { post: async <Result>() => [{ tool: 'session.graph_trees', message: 'load: 1/2 stories' }] as Result };
      tree.progressFrom(api, (reading) => progress.push(reading), 1);
      const reading = tree.readWanted();
      await new Promise((resolve) => setTimeout(resolve, 20));
      reads.out.shift()!();
      await reading;
      expect([progress[0], progress.at(-1), progress.some((each) => each.log.includes('load: 1/2 stories'))]).toEqual([{ isReading: true, log: [] }, { isReading: false, log: ['load: 1/2 stories'] }, true]);
    });

    // The second judging of card 17d7688e8ff0, fault 4: the progress was asked on a fixed timer of its own, as often
    // while the cdd server did not answer as while it did, a second copy of what ReadInTurn does.
    it('should ask for the progress less often while the cdd server does not answer it', async () => {
      const reads = new HeldReads();
      const { tree } = treeWanting(reads, { current: STORIES });
      let asked = 0;
      const api = {
        post: async <Result>(): Promise<Result | null> => {
          asked += 1;
          throw new Error('The cdd server is not connected');
        },
      };
      tree.progressFrom(api, () => undefined, 1);
      const reading = tree.readWanted();
      await new Promise((resolve) => setTimeout(resolve, 30));
      reads.out.shift()!();
      await reading;
      expect(asked).toBe(1);
    });
  });
});
