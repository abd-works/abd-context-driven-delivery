import { describe, expect, it } from 'vitest';
import type { ChangedNodeData } from '../../../../../../space/session/web/generated/session';
import { PageSending, type Saving } from '@cdd/harness/graph/drawn-edits';
import { ExplorerTrees } from '@cdd/harness/graph/explorer-trees';
import { NodeTree } from '@cdd/harness/graph/node-tree';
import { OpenNodesShown, PageOpenNodes } from '@cdd/harness/graph/open-nodes';
import type { TreeReadWith } from '@cdd/harness/graph/tree-reading';
import { FakeReads, entry, settled } from './node-tree-fixtures';

// The nodes one pane of a page shows open (OpenNodesShown), on a fake session: a page opened again draws them open from
// its one whole read, a node opened sends its place once, a node closed sends once and reads nothing, and two panes of
// one page keep theirs apart (card 17d7688e8ff0, B3).

const READ_WITH: TreeReadWith = { answeredFor: '' };
const PAUSE = 1;
const paused = () => new Promise((resolve) => setTimeout(resolve, 10));

// The stories tree as the server answers it: the root open one level, each epic closed with its entries left out.
const CLOSED = [entry('', [entry('sell-books', [], 2)])];
const SELL_BOOKS = entry('sell-books', [entry('sell-books/fill-cart', [], 1), entry('sell-books/check-out')]);
const FILL_CART = entry('sell-books/fill-cart', [entry('sell-books/fill-cart/add-book')]);
// The same tree as the server answers it for a page that shows sell-books and fill-cart open.
const OPENED = [entry('', [entry('sell-books', [FILL_CART, entry('sell-books/check-out')])])];

// A page's tree, held by the page as the Graph app holds it, with a pane of page joined that keeps its open nodes.
function pageTree(reads: FakeReads, page = 'knowledge-graph', shared: [string[], string[]][] | null = null) {
  let shown = ExplorerTrees.NONE;
  const failed: string[] = [];
  const tree = NodeTree.fromPage<ChangedNodeData>(new PageSending<ExplorerTrees>(), { join: () => ({ leave: () => undefined }) } as never, () => reads, (reason, doing) => failed.push(`${doing}: ${reason}`), 'the tree');
  const sharing = shared ? { opened: (opened: string[], closed: string[]) => void shared.push([opened, closed]) } : null;
  const openNodes = new OpenNodesShown(page, () => tree, () => reads, (reason, doing) => failed.push(`${doing}: ${reason}`), PAUSE, () => sharing, PAUSE);
  tree.joinedBy({ wanted: () => READ_WITH, openNodes, readsWhole: async (reading) => void (await reading), shows: (trees: ExplorerTrees, _saving: Saving) => void (shown = trees) });
  return { tree, openNodes, failed, shown: () => shown };
}

async function opened(reads: FakeReads, page?: string, shared: [string[], string[]][] | null = null) {
  const held = pageTree(reads, page, shared);
  await held.tree.readWhole();
  await settled();
  reads.asked.length = 0;
  return held;
}

describe('the nodes a pane of a page shows open (OpenNodesShown)', () => {
  // Card 1a0d457442ba: while panes are synced, a node opened or closed in one is opened or closed in the others.
  describe('synced with other panes', () => {
    it('should hand them the nodes a person opened and closed, once the person pauses', async () => {
      const reads = new FakeReads();
      reads.trees = OPENED;
      reads.openNodeIds = ['id:sell-books'];
      const shared: [string[], string[]][] = [];
      const { openNodes } = await opened(reads, undefined, shared);
      openNodes.open(['id:sell-books/fill-cart']);
      openNodes.close('id:sell-books');
      await paused();
      expect(shared).toEqual([[['id:sell-books/fill-cart'], ['id:sell-books']]]);
    });

    it('should open a node another pane opened, reading the branch its entry left out without keeping it, and hand nothing back', async () => {
      const reads = new FakeReads({ 'id:sell-books': SELL_BOOKS });
      reads.trees = CLOSED;
      reads.openNodeIds = [];
      const shared: [string[], string[]][] = [];
      const { openNodes, shown } = await opened(reads, undefined, shared);
      openNodes.followed(['id:sell-books'], []);
      await paused();
      expect([openNodes.isOpen('id:sell-books'), shown().nodeOf('id:sell-books/fill-cart')?.name, reads.asked, shared]).toEqual([true, 'fill-cart', ['graph_branch id:sell-books'], []]);
    });
  });

  describe('a page opened again', () => {
    it('should draw its open nodes from one whole read and read no branch', async () => {
      const reads = new FakeReads();
      reads.trees = OPENED;
      reads.openNodeIds = ['id:sell-books', 'id:sell-books/fill-cart'];
      const { tree, openNodes, shown } = pageTree(reads);
      await tree.readWhole();
      await settled();
      expect([reads.asked, openNodes.isOpen('id:sell-books'), openNodes.isOpen('id:sell-books/fill-cart'), shown().nodeOf('id:sell-books/fill-cart/add-book')?.name]).toEqual([['graph_trees for knowledge-graph'], true, true, 'add-book']);
    });
  });

  describe('a node opened', () => {
    it('should read the branch its entry left out once, naming the page, and send nothing more', async () => {
      const reads = new FakeReads({ 'id:sell-books': SELL_BOOKS });
      reads.trees = CLOSED;
      reads.openNodeIds = [];
      const { openNodes, shown } = await opened(reads);
      openNodes.open(['id:sell-books']);
      await paused();
      expect([reads.asked, openNodes.isOpen('id:sell-books'), shown().nodeOf('id:sell-books/fill-cart')?.name]).toEqual([['graph_branch id:sell-books on knowledge-graph'], true, 'fill-cart']);
    });

    it('should send its place once, after the pause, when its branch is held', async () => {
      const reads = new FakeReads();
      reads.trees = OPENED;
      reads.openNodeIds = ['id:sell-books'];
      const { openNodes } = await opened(reads);
      openNodes.open(['id:sell-books/fill-cart']);
      expect(reads.asked).toEqual([]);
      await paused();
      expect(reads.asked).toEqual(['graph_nodes_shown knowledge-graph opened [id:sell-books/fill-cart] closed []']);
    });

    // Found live (card 17d7688e8ff0): the Story Map area closed over an epic kept open, then opened again, showed the
    // epic open with nothing under it, since the area's own entries were held and nothing read the epic's.
    it('should read the branch of each node open under it that its entry left out, when its own branch is held', async () => {
      const reads = new FakeReads({ 'id:sell-books': SELL_BOOKS });
      reads.trees = [entry('', [entry('@story-map', [entry('sell-books', [], 2)], 0, 'Story Map')])];
      reads.openNodeIds = ['id:', 'id:sell-books'];
      const { openNodes, shown } = await opened(reads);
      openNodes.open(['id:@story-map']);
      await paused();
      expect([reads.asked[0], shown().nodeOf('id:sell-books/fill-cart')?.name]).toEqual(['graph_branch id:sell-books', 'fill-cart']);
    });

    it('should stay open once an edit gave it another id', async () => {
      const reads = new FakeReads();
      reads.trees = OPENED;
      reads.openNodeIds = ['id:sell-books', 'id:sell-books/fill-cart'];
      const { tree, openNodes } = await opened(reads);
      tree.drawn.readInto((trees) => trees.withReplaced('id:sell-books/fill-cart', entry('sell-books/fill-basket', [entry('sell-books/fill-basket/add-book')])), tree.drawn.reading());
      expect(openNodes.isOpen('id:sell-books/fill-basket')).toBe(true);
    });
  });

  describe('a node opened while a whole read for the page is out', () => {
    it('should stay open when that read lands without it, its branch still being read', async () => {
      const reads = new FakeReads({ 'id:sell-books': SELL_BOOKS });
      reads.trees = CLOSED;
      reads.openNodeIds = [];
      const { tree, openNodes } = await opened(reads);
      const branch = reads.graphBranch.bind(reads);
      let answered = () => undefined as void;
      reads.graphBranch = async (...asked) => {
        await new Promise<void>((resolve) => (answered = resolve));
        return branch(...asked);
      };
      const opening = openNodes.open(['id:sell-books']);
      await tree.readWhole();
      answered();
      await opening;
      await settled();
      expect(openNodes.isOpen('id:sell-books')).toBe(true);
    });
  });

  describe('a node closed', () => {
    it('should read nothing and send its place once, after the pause', async () => {
      const reads = new FakeReads();
      reads.trees = OPENED;
      reads.openNodeIds = ['id:sell-books', 'id:sell-books/fill-cart'];
      const { openNodes } = await opened(reads);
      openNodes.close('id:sell-books/fill-cart');
      await paused();
      expect([reads.asked, openNodes.isOpen('id:sell-books/fill-cart')]).toEqual([['graph_nodes_shown knowledge-graph opened [] closed [id:sell-books/fill-cart]'], false]);
    });

    it('should send nothing for a node opened and closed again in one pause, and one call for the rest', async () => {
      const reads = new FakeReads();
      reads.trees = OPENED;
      reads.openNodeIds = ['id:sell-books'];
      const { openNodes } = await opened(reads);
      openNodes.open(['id:sell-books/fill-cart']);
      openNodes.close('id:sell-books/fill-cart');
      openNodes.close('id:sell-books');
      await paused();
      expect(reads.asked).toEqual(['graph_nodes_shown knowledge-graph opened [] closed [id:sell-books]']);
    });

    it('should open a row that is no node, such as its metrics, in the page alone', async () => {
      const reads = new FakeReads();
      reads.trees = OPENED;
      reads.openNodeIds = [];
      const { openNodes } = await opened(reads);
      openNodes.open(['id:sell-books:metrics']);
      await paused();
      expect([reads.asked, openNodes.isOpen('id:sell-books:metrics')]).toEqual([[], true]);
    });
  });

  describe('an open node an edit answered closed', () => {
    it('should read its branch once, so it shows open with its entries again', async () => {
      const reads = new FakeReads({ 'id:sell-books/fill-cart': FILL_CART });
      reads.trees = OPENED;
      reads.openNodeIds = ['id:', 'id:sell-books', 'id:sell-books/fill-cart'];
      const { tree } = await opened(reads);
      tree.drawn.readInto((trees) => trees.withReplaced('id:sell-books/fill-cart', entry('sell-books/fill-cart', [], 1)), tree.drawn.reading());
      await paused();
      expect(reads.asked).toEqual(['graph_branch id:sell-books/fill-cart']);
    });
  });

  describe('two panes of one page', () => {
    it('should keep their open nodes apart, the pane of another page asking its own once and finding them by their ids', async () => {
      const reads = new FakeReads({ 'id:sell-books': SELL_BOOKS });
      reads.trees = CLOSED;
      reads.openNodeIds = [];
      reads.openIds = { 'file-explorer': ['id:sell-books'] };
      const { tree, openNodes } = pageTree(reads);
      const files = new OpenNodesShown('file-explorer', () => tree, () => reads, () => undefined, PAUSE);
      tree.joinedBy({ wanted: () => READ_WITH, openNodes: files, readsWhole: async (reading) => void (await reading) });
      await tree.readWhole();
      await paused();
      expect([reads.asked, files.isOpen('id:sell-books'), openNodes.isOpen('id:sell-books')]).toEqual([['graph_trees for knowledge-graph', 'graph_nodes_shown file-explorer opened [] closed []', 'graph_branch id:sell-books'], true, false]);
    });

    // Card 17d7688e8ff0: the Story Map area the File Explorer alone opened showed closed after a reload, since an area is
    // kept at a place no entry's path names (its root's path and /@story-map), and the pane looked for it by place.
    it("should find an area the pane of another page opened by the id the session answers for it, opening it with no read when its entries are held", async () => {
      const area = { ...entry('', [entry('sell-books', [], 2)], 0, 'Story Map'), node: { ...entry('').node, node_id: 'stories:Area:Story Map', name: 'Story Map', type: 'Area' } };
      const reads = new FakeReads({ 'id:sell-books': SELL_BOOKS });
      reads.trees = [entry('', [area])];
      reads.openNodeIds = [];
      reads.openIds = { 'file-explorer': ['stories:Area:Story Map'] };
      const { tree, openNodes } = pageTree(reads);
      const files = new OpenNodesShown('file-explorer', () => tree, () => reads, () => undefined, PAUSE);
      tree.joinedBy({ wanted: () => READ_WITH, openNodes: files, readsWhole: async (reading) => void (await reading) });
      await tree.readWhole();
      await paused();
      expect([files.isOpen('stories:Area:Story Map'), openNodes.isOpen('stories:Area:Story Map'), reads.asked.filter((asked) => asked.startsWith('graph_branch'))]).toEqual([true, false, []]);
    });

    it('should open none of its own nodes by the place the session keeps them at, only by the ids it answers', async () => {
      const reads = new FakeReads({ 'id:sell-books': SELL_BOOKS });
      reads.trees = CLOSED;
      reads.openNodeIds = [];
      reads.graphNodesShown = async () => ({ open_nodes: [{ practice: 'stories', path: 'sell-books' }], open_node_ids: [] });
      const { tree } = pageTree(reads);
      const files = new OpenNodesShown('file-explorer', () => tree, () => reads, () => undefined, PAUSE);
      tree.joinedBy({ wanted: () => READ_WITH, openNodes: files, readsWhole: async (reading) => void (await reading) });
      await tree.readWhole();
      await paused();
      expect([files.isOpen('id:sell-books'), reads.asked.filter((asked) => asked.startsWith('graph_branch'))]).toEqual([false, []]);
    });
  });
});

// The nodes any tree of nodes a page shows keeps open and closed (PageOpenNodes), such as the story map's cards, shown
// closed until opened, and its lanes, shown open until folded: kept by their ids for the page, and sent together once the
// person pauses (card 17d7688e8ff0, step 19).
describe('the nodes a page shows open and closed (PageOpenNodes)', () => {
  function keptOn(page = 'story-ui') {
    const sent: string[] = [];
    const failed: string[] = [];
    const kept = new PageOpenNodes(page, () => ({ graphNodesShown: async (on: string, opened: string[], closed: string[]) => void sent.push(`${on} opened [${opened}] closed [${closed}]`) }), (reason, doing) => failed.push(`${doing}: ${reason}`), PAUSE);
    return { kept, sent, failed };
  }

  describe('before the session said the page\'s nodes', () => {
    it('should keep what opened and closed in the page alone, sending nothing', async () => {
      const { kept, sent } = keptOn();
      kept.open(['id:sell-books']);
      kept.close(['id:check-out']);
      await paused();
      expect([sent, kept.isOpen('id:sell-books'), kept.isClosed('id:check-out')]).toEqual([[], true, true]);
    });
  });

  describe('once the session said the page\'s nodes', () => {
    it('should show each node it kept open as open and each it kept closed as closed, and any other as neither', () => {
      const { kept } = keptOn();
      kept.answered({ openNodeIds: ['id:sell-books'], closedNodeIds: ['id:check-out'] });
      expect([kept.isOpen('id:sell-books'), kept.isClosed('id:check-out'), kept.isOpen('id:fill-cart'), kept.isClosed('id:fill-cart')]).toEqual([true, true, false, false]);
    });

    it('should send a node opened and a node closed together once, after the pause', async () => {
      const { kept, sent } = keptOn();
      kept.answered({ openNodeIds: [], closedNodeIds: [] });
      kept.open(['id:sell-books']);
      kept.close(['id:check-out']);
      expect(sent).toEqual([]);
      await paused();
      expect(sent).toEqual(['story-ui opened [id:sell-books] closed [id:check-out]']);
    });

    it('should show a node closed that was open, and send nothing for one opened and closed again in one pause', async () => {
      const { kept, sent } = keptOn();
      kept.answered({ openNodeIds: ['id:sell-books'], closedNodeIds: [] });
      kept.close(['id:sell-books']);
      kept.open(['id:fill-cart']);
      kept.close(['id:fill-cart']);
      await paused();
      expect([kept.isOpen('id:sell-books'), kept.isClosed('id:sell-books'), sent]).toEqual([false, true, ['story-ui opened [] closed [id:sell-books]']]);
    });

    it('should lay what the session says again under the changes not sent yet', () => {
      const { kept } = keptOn();
      kept.answered({ openNodeIds: ['id:sell-books'], closedNodeIds: ['id:check-out'] });
      kept.close(['id:sell-books']);
      kept.open(['id:check-out']);
      kept.answered({ openNodeIds: ['id:sell-books'], closedNodeIds: ['id:check-out'] });
      expect([kept.isClosed('id:sell-books'), kept.isOpen('id:check-out')]).toEqual([true, true]);
    });

    it('should say a send that failed, naming the page', async () => {
      const failed: string[] = [];
      const kept = new PageOpenNodes('story-ui', () => ({ graphNodesShown: async () => { throw new Error('the cdd server is restarting'); } }), (reason, doing) => failed.push(`${doing}: ${reason}`), PAUSE);
      kept.answered({ openNodeIds: [], closedNodeIds: [] });
      kept.open(['id:sell-books']);
      await paused();
      expect(failed).toEqual(['Keeping the nodes opened and closed on story-ui: the cdd server is restarting']);
    });
  });
});
