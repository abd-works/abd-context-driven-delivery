import { describe, expect, it } from 'vitest';
import type { ChangedNodeData } from '../../../../../../space/session/web/generated/session';
import { MISSED_NODES_KEPT } from '@cdd/harness/graph/missed-edits';
import type { TreeReadWith } from '@cdd/harness/graph/tree-reading';
import { FakeReads, HeldReads, ROOTS, STORIES, changed, entry, settled, treeWanting } from './node-tree-fixtures';

// The edits of the graph a tree of nodes missed while no pane showed it (MissedEdits), through the tree that keeps them
// (NodeTree), on a fake session: what it reads once shown again.

describe('the edits a tree of nodes missed while hidden (MissedEdits)', () => {
  describe('a pane hidden and shown again', () => {
    async function hiddenTree(reads: FakeReads, want: { current: TreeReadWith | null } = { current: STORIES }) {
      const { tree, whole, shownPane } = treeWanting(reads, want);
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
      const { tree, shownPane } = treeWanting(reads, { current: STORIES });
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
      const { tree, shownPane } = treeWanting(reads, { current: STORIES });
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
      // No branch held is read with the read, since its answer holds each whole; then the entry the missed edit changed,
      // read again once it lands.
      expect(reads.asked).toEqual(['graph_branch id:sell-books/fill-cart']);
    });

    it('should drop on a read the edits it missed before that read asked, since the read holds them', async () => {
      const reads = new HeldReads({ 'id:sell-books/fill-cart': entry('sell-books/fill-cart', [entry('sell-books/fill-cart/add-books')]) });
      const { tree, shownPane } = treeWanting(reads, { current: STORIES });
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
      want.current = { ...STORIES, answeredFor: 'cdd_architecture' };
      tree.wantChecked();
      await settled();
      const whileHidden = [...reads.asked];
      shownPane.current = true;
      tree.wantChecked();
      await settled();
      expect([whileHidden, reads.asked.filter((asked) => asked === 'graph_trees')]).toEqual([[], ['graph_trees']]);
    });
  });
});
