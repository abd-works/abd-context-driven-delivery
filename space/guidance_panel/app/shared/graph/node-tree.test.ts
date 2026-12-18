import { describe, expect, it } from 'vitest';
import type { ExplorerEntryData } from '@cdd/harness/graph/graph';
import type { ChangedNodeData } from '@cdd/space/session/session';
import { DrawnEdits } from '@cdd/harness/graph/drawn-edits';
import { ExplorerTrees, carryFirstIds } from '@cdd/harness/graph/explorer-trees';
import { NodeTree, type TreeReads } from '@cdd/harness/graph/node-tree';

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
}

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
});
