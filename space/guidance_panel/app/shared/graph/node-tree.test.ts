import { describe, expect, it, vi } from 'vitest';
import type { ExplorerEntryData } from '@cdd/harness/graph/graph';
import type { ChangedNodeData } from '@cdd/space/session/session';
import { DrawnEdits } from '@cdd/harness/graph/drawn-edits';
import { ExplorerTrees, carryFirstIds } from '@cdd/harness/graph/explorer-trees';
import { MISSED_NODES_KEPT, NodeTree, type TreeReadWith, type TreeReads } from '@cdd/harness/graph/node-tree';

// The base's reading of a tree of nodes by itself (NodeTree), on a fake session: what it reads on opening, on a branch
// opened, and after an edit of the graph, so the behaviour holds while the apps' own reading moves into it (fourth judge
// of card 5257b958bc64, fault 8).

// An entry of the stories practice at path, with the entries below it, and how many it left out.
function entry(path: string, children: ExplorerEntryData[] = [], leftOut = 0, name = path.split('/').pop() || 'stories'): ExplorerEntryData {
  return { node: { node_id: `id:${path}`, name, type: path ? 'Node' : 'Practice', type_label: 'Node', removal_question: '', source: null, practice: 'stories', path, file_named_by_tools: '' }, label: name, children, rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], is_unread: false, has_unread_links: false, unread_files_naming_it: null, files_changed_since_check: 0, edge: null, children_left_out: leftOut, creations: [], violation_total: 0 };
}

function changed(path: string, path_after: string | null): ChangedNodeData {
  return { practice: 'stories', path, path_after };
}

// The stories tree: the epic sell-books, with the sub-epic fill-cart holding the story add-book, and the sub-epic
// check-out, its children left out until it is opened.
const ROOTS = [entry('', [entry('sell-books', [entry('sell-books/fill-cart', [entry('sell-books/fill-cart/add-book')]), entry('sell-books/check-out', [], 1)])])];

// A session whose reads answer trees whole, and each branch as branches says (null: the graph no longer holds it; an
// Error: the read fails), counting each call.
class FakeReads implements TreeReads {
  readonly asked: string[] = [];
  constructor(public branches: Record<string, ExplorerEntryData | null | Error> = {}) {}

  async graphTrees(): Promise<unknown> {
    this.asked.push('graph_trees');
    return { trees: ROOTS };
  }

  async graphBranch(nodeId: string): Promise<ExplorerEntryData | null> {
    this.asked.push(`graph_branch ${nodeId}`);
    const answer = this.branches[nodeId];
    if (answer instanceof Error) throw answer;
    return answer === undefined ? null : answer;
  }

  async graphViolationTotals(nodeIds: string[]): Promise<Record<string, number> | null> {
    this.asked.push(`graph_violation_totals ${nodeIds.length}`);
    return {};
  }
}

// Fake reads whose read of the trees is held until answered, so a change while it is out can be made.
class HeldReads extends FakeReads {
  readonly out: (() => void)[] = [];

  async graphTrees(): Promise<unknown> {
    this.asked.push('graph_trees');
    await new Promise<void>((answer) => this.out.push(answer));
    return { trees: ROOTS };
  }
}

const settled = () => new Promise((resolve) => setTimeout(resolve, 0));

// A tree that reads what a pane wants (want), never read yet, counting how many times it read whole again for an owed
// read.
function treeWanting(reads: FakeReads, want: { current: TreeReadWith | null }) {
  let shown = ExplorerTrees.NONE;
  const whole = { count: 0 };
  const drawn = new DrawnEdits<ExplorerTrees>(ExplorerTrees.NONE, (trees) => void (shown = trees), carryFirstIds);
  const tree: NodeTree<ChangedNodeData> = new NodeTree<ChangedNodeData>(drawn, () => shown, () => reads, () => undefined, 'the tree', async () => { whole.count += 1; await tree.readWanted(); });
  tree.wantedBy(() => want.current);
  return { tree, whole };
}

const STORIES = { filter: { types: ['Story'], stages: ['scenarios'] }, paths: ['story-map.md'] };

// A tree read once on fake reads, with what it told as failed and how many times it read whole again.
async function treeRead(reads: FakeReads) {
  let shown = ExplorerTrees.NONE;
  const failed: string[] = [];
  const whole = { count: 0 };
  const drawn = new DrawnEdits<ExplorerTrees>(ExplorerTrees.NONE, (trees) => void (shown = trees), carryFirstIds);
  const tree = new NodeTree(drawn, () => shown, () => reads, (reason, doing) => failed.push(`${doing}: ${reason}`), 'the tree', async () => void (whole.count += 1));
  await tree.read({ filter: {}, paths: ['story-map.md'] }, () => true);
  reads.asked.length = 0;
  return { tree, failed, whole, shown: () => shown };
}

describe('a tree of nodes the base reads (NodeTree)', () => {
  describe('read on opening', () => {
    it('should read the trees whole once', async () => {
      const reads = new FakeReads();
      let shown = ExplorerTrees.NONE;
      const tree = new NodeTree(new DrawnEdits<ExplorerTrees>(ExplorerTrees.NONE, (trees) => void (shown = trees)), () => shown, () => reads, () => undefined, 'the tree', async () => undefined);
      await tree.read({ filter: {}, paths: ['story-map.md'] }, () => true);
      expect([reads.asked, shown.nodeOf('id:sell-books')?.name]).toEqual([['graph_trees'], 'sell-books']);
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
      expect([reads.asked, shown().nodeOf('id:sell-books/check-out/pay')?.name]).toEqual([['graph_trees', 'graph_branch id:sell-books', 'graph_branch id:sell-books/fill-cart', 'graph_branch id:sell-books/check-out'], 'pay']);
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

    it('should read the trees whole once no entry above is held either', async () => {
      const reads = new FakeReads({});
      const { tree, whole } = await treeRead(reads);
      await tree.changedAt([changed('sell-books/fill-cart/add-book', null)]);
      expect([reads.asked, whole.count]).toEqual([['graph_branch id:sell-books/fill-cart', 'graph_branch id:sell-books', 'graph_branch id:'], 1]);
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
      expect(graphTrees.mock.calls[1]).toEqual([['story-map.md'], { stages: ['scenarios'], types: ['Scenario', 'Story'] }]);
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
      const tree: NodeTree<ChangedNodeData> = new NodeTree<ChangedNodeData>(drawn, () => shown, () => reads, () => undefined, 'the tree', async () => {
        if (want.current) await tree.readWanted();
      });
      tree.wantedBy(() => want.current);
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
      const { tree } = treeWanting(reads, { current: STORIES });
      tree.countedBy(() => counted.current);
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
      const { tree } = treeWanting(reads, { current: STORIES });
      tree.countedBy(() => counted.current);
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

  describe('a pane hidden and shown again', () => {
    async function hiddenTree(reads: FakeReads, want: { current: TreeReadWith | null } = { current: STORIES }) {
      const shownPane = { current: true };
      const { tree, whole } = treeWanting(reads, want);
      tree.shownBy(() => shownPane.current);
      tree.wantChecked();
      await settled();
      reads.asked.length = 0;
      shownPane.current = false;
      tree.wantChecked();
      return { tree, whole, shownPane };
    }

    it('should read nothing for an edit of the graph while hidden', async () => {
      const reads = new FakeReads({ 'id:sell-books/fill-cart': entry('sell-books/fill-cart', [entry('sell-books/fill-cart/add-books')]) });
      const { tree } = await hiddenTree(reads);
      await tree.changedAt([changed('sell-books/fill-cart/add-book', 'sell-books/fill-cart/add-books')]);
      expect(reads.asked).toEqual([]);
    });

    it('should read again only the entries the edit it missed changed once shown again, never the trees whole', async () => {
      const reads = new FakeReads({ 'id:sell-books/fill-cart': entry('sell-books/fill-cart', [entry('sell-books/fill-cart/add-books')]) });
      const { tree, whole, shownPane } = await hiddenTree(reads);
      await tree.changedAt([changed('sell-books/fill-cart/add-book', 'sell-books/fill-cart/add-books')]);
      shownPane.current = true;
      tree.wantChecked();
      await settled();
      expect([reads.asked, whole.count, tree.trees.nodeOf('id:sell-books/fill-cart/add-books')?.name]).toEqual([['graph_branch id:sell-books/fill-cart'], 1, 'add-books']);
    });

    it('should read nothing once shown again when it missed no edit and the want stayed the same', async () => {
      const reads = new FakeReads();
      const { tree, shownPane } = await hiddenTree(reads);
      shownPane.current = true;
      tree.wantChecked();
      await settled();
      expect(reads.asked).toEqual([]);
    });

    // Sixth judge of card 17d7688e8ff0, fault 2: a read that asked the session before an edit the pane missed holds
    // none of it, so its landing must not drop the edit.
    it('should read again the entry an edit missed while a read was out changed, since that read asked before the edit', async () => {
      const reads = new HeldReads({ 'id:sell-books/fill-cart': entry('sell-books/fill-cart', [entry('sell-books/fill-cart/add-books')]) });
      const shownPane = { current: true };
      const { tree } = treeWanting(reads, { current: STORIES });
      tree.shownBy(() => shownPane.current);
      tree.wantChecked();
      await settled();
      shownPane.current = false;
      tree.wantChecked();
      await tree.changedAt([changed('sell-books/fill-cart/add-book', 'sell-books/fill-cart/add-books')]);
      reads.out.shift()?.();
      await settled();
      reads.asked.length = 0;
      shownPane.current = true;
      tree.wantChecked();
      await settled();
      expect([reads.asked, tree.trees.nodeOf('id:sell-books/fill-cart/add-books')?.name]).toEqual([['graph_branch id:sell-books/fill-cart'], 'add-books']);
    });

    it('should read again the entries the edits it missed changed once the read out when it was shown again lands', async () => {
      const reads = new HeldReads({ 'id:sell-books/fill-cart': entry('sell-books/fill-cart', [entry('sell-books/fill-cart/add-books')]) });
      const shownPane = { current: true };
      const { tree } = treeWanting(reads, { current: STORIES });
      tree.shownBy(() => shownPane.current);
      tree.wantChecked();
      await settled();
      reads.out.shift()?.();
      await settled();
      const readOut = tree.readWanted();
      shownPane.current = false;
      tree.wantChecked();
      await tree.changedAt([changed('sell-books/fill-cart/add-book', 'sell-books/fill-cart/add-books')]);
      shownPane.current = true;
      tree.wantChecked();
      reads.asked.length = 0;
      reads.out.shift()?.();
      await readOut;
      await settled();
      // The read's own reads of the branches held, then the entry the missed edit changed, read again once it lands.
      expect(reads.asked).toEqual(['graph_branch id:sell-books', 'graph_branch id:sell-books/fill-cart', 'graph_branch id:sell-books/fill-cart']);
    });

    it('should drop on a read the edits it missed before that read asked, since the read holds them', async () => {
      const reads = new HeldReads({ 'id:sell-books/fill-cart': entry('sell-books/fill-cart', [entry('sell-books/fill-cart/add-books')]) });
      const shownPane = { current: true };
      const { tree } = treeWanting(reads, { current: STORIES });
      tree.shownBy(() => shownPane.current);
      tree.wantChecked();
      await settled();
      reads.out.shift()?.();
      await settled();
      shownPane.current = false;
      tree.wantChecked();
      await tree.changedAt([changed('sell-books/fill-cart/add-book', 'sell-books/fill-cart/add-books')]);
      const readOut = tree.readWanted();
      reads.out.shift()?.();
      await readOut;
      reads.asked.length = 0;
      shownPane.current = true;
      tree.wantChecked();
      await settled();
      expect(reads.asked).toEqual([]);
    });

    // Sixth judge of card 17d7688e8ff0, fault 2, third part: each edit missed is found by the path its node stands at now,
    // carried through the edits missed after it, never by a path the graph gave up since.
    async function shownAfter(reads: FakeReads, missed: ChangedNodeData[], placed?: [string, string]) {
      const { tree, shownPane } = await hiddenTree(reads);
      if (placed) tree.drawn.places.movedTo(placed[0], { file: '', read_path: placed[1] });
      for (const each of missed) await tree.changedAt([each]);
      shownPane.current = true;
      tree.wantChecked();
      await settled();
      return tree;
    }

    it('should read again the entry of a node edited under a parent renamed after the edit, where the page names it now', async () => {
      const reads = new FakeReads({ 'id:sell-books': entry('sell-books', [entry('sell-books/fill-basket', [entry('sell-books/fill-basket/add-book')])]), 'id:sell-books/fill-cart/add-book': entry('sell-books/fill-basket/add-book') });
      await shownAfter(reads, [changed('sell-books/fill-cart/add-book', 'sell-books/fill-cart/add-book'), changed('sell-books/fill-cart', 'sell-books/fill-basket')], ['sell-books/fill-cart', 'sell-books/fill-basket']);
      expect([...reads.asked].sort()).toEqual(['graph_branch id:sell-books', 'graph_branch id:sell-books/fill-cart/add-book']);
    });

    it('should read again only the entry above a node removed, never the entries of the nodes edited under it before', async () => {
      const reads = new FakeReads({ 'id:sell-books': entry('sell-books', [entry('sell-books/check-out', [], 1)]) });
      const tree = await shownAfter(reads, [changed('sell-books/fill-cart/add-book', 'sell-books/fill-cart/add-book'), changed('sell-books/fill-cart', null)]);
      expect([reads.asked, tree.trees.nodeOf('id:sell-books/fill-cart')]).toEqual([['graph_branch id:sell-books'], null]);
    });

    it('should read again the entry above a node edited and then renamed once, where it stood and stands', async () => {
      const reads = new FakeReads({ 'id:sell-books/fill-cart': entry('sell-books/fill-cart', [entry('sell-books/fill-cart/add-books')]) });
      const tree = await shownAfter(reads, [changed('sell-books/fill-cart/add-book', 'sell-books/fill-cart/add-book'), changed('sell-books/fill-cart/add-book', 'sell-books/fill-cart/add-books')]);
      expect([reads.asked, tree.trees.nodeOf('id:sell-books/fill-cart/add-books')?.name]).toEqual([['graph_branch id:sell-books/fill-cart'], 'add-books']);
    });

    // Sixth judge of card 17d7688e8ff0, fault 1: a pane hidden through a long run of edits keeps one edit for each node,
    // and past MISSED_NODES_KEPT nodes of a practice one mark to read that practice's tree again.
    it('should read the entry of a node edited many times while hidden once, as one edit', async () => {
      const reads = new FakeReads({ 'id:sell-books/fill-cart/add-book': entry('sell-books/fill-cart/add-book') });
      const edits = Array.from({ length: MISSED_NODES_KEPT * 5 }, () => changed('sell-books/fill-cart/add-book', 'sell-books/fill-cart/add-book'));
      await shownAfter(reads, edits);
      expect(reads.asked).toEqual(['graph_branch id:sell-books/fill-cart/add-book']);
    });

    it("should read the practice's tree again, its root and each branch it held, once more nodes were edited while hidden than it keeps", async () => {
      const reads = new FakeReads({ 'id:': entry('', [entry('sell-books', [], 1)]), 'id:sell-books': ROOTS[0].children[0], 'id:sell-books/fill-cart': ROOTS[0].children[0].children[0] });
      const edits = Array.from({ length: MISSED_NODES_KEPT + 1 }, (_, each) => changed(`sell-books/fill-cart/story-${each}`, `sell-books/fill-cart/story-${each}`));
      const tree = await shownAfter(reads, edits);
      expect([[...reads.asked].sort(), tree.trees.nodeOf('id:sell-books/fill-cart/add-book')?.name]).toEqual([['graph_branch id:', 'graph_branch id:sell-books', 'graph_branch id:sell-books/fill-cart'], 'add-book']);
    });

    it('should read nothing for a want changed while hidden, and the trees whole once shown again', async () => {
      const reads = new FakeReads();
      const want = { current: STORIES as TreeReadWith | null };
      const { tree, shownPane } = await hiddenTree(reads, want);
      want.current = { ...STORIES, paths: ['other.md'] };
      tree.wantChecked();
      await settled();
      const whileHidden = [...reads.asked];
      shownPane.current = true;
      tree.wantChecked();
      await settled();
      expect([whileHidden, reads.asked.filter((asked) => asked === 'graph_trees')]).toEqual([[], ['graph_trees']]);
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
  });
});
