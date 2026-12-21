// The chosen nodes as the base keeps them for every page (ChosenNodes): a node read with the file the session names from
// the project, read again only when an edit's answer wrote a file it is written in or changed it, and let go once
// removed. A page of no panes stands in for the guidance page.
import { describe, expect, it } from 'vitest';

import type { CddApi } from '@cdd/cdd-shared';
import { ChosenNodes, pressedOf, type ChosenNodeReads, type ChosenNodesPage, type ChosenState, type LinesOfFile } from '@cdd/harness/graph/chosen-nodes';
import { PageSending } from '@cdd/harness/graph/drawn-edits';
import type { ExplorerTrees } from '@cdd/harness/graph/explorer-trees';
import type { BatchAnsweredData, NodeSourceData } from '../../../../../graph/web/generated/graph';

// The session works in review/, so the graph names the story map from its practice's folder and the page from the project.
const LISTED = 'review/.context/story-map.md';
const OF_PRACTICE = '.context/story-map.md';

const sourceOf = (nodeId: string): NodeSourceData => ({
  node: { node_id: nodeId, name: 'Add one book', type: 'Story', type_label: 'Story', removal_question: '', practice: 'stories', path: 'sell-books/add-one-book', file_named_by_tools: LISTED, source: { file: OF_PRACTICE, start_line: 3, end_line: 3 } },
  owner: '',
  files: [LISTED],
  text: '### (S) Customer --> Add one book',
  members: [],
  heading_folds: [],
  reaches: [],
  whole_part: null,
});

class SessionReads implements ChosenNodeReads {
  readonly asked: string[] = [];
  async sourceOf(nodeId: string): Promise<NodeSourceData | null> {
    this.asked.push(nodeId);
    return sourceOf(nodeId);
  }
  async rangesOf(): Promise<LinesOfFile[]> {
    return [];
  }
}

class Store {
  state: ChosenState<string> = { nodes: [], edited: null, pressed: {}, collapsedFiles: [] };
  change(change: (state: ChosenState<string>) => Partial<ChosenState<string>>): void {
    this.state = { ...this.state, ...change(this.state) };
  }
  subscribe = (): (() => void) => () => undefined;
}

const pageOf = (filesRead: string[]): ChosenNodesPage<string> => ({
  store: new Store(),
  edits: new PageSending<ExplorerTrees>(),
  listedPaths: () => [LISTED],
  wholeFileNodeIds: () => [],
  showNodesOnly(nodes) {
    this.store.change(() => ({ nodes }));
  },
  showViewer: () => undefined,
  showEditor: () => undefined,
  showLines: async () => undefined,
  open: async () => undefined,
  isCollapsed: () => false,
  toggle: () => undefined,
  fileOf: async (path) => {
    filesRead.push(path);
    return `file ${path}`;
  },
  ownEditAnswered: () => undefined,
  sendFix: async () => undefined,
  failed: () => undefined,
});

const NO_API = { post: async () => null } as unknown as CddApi;
const answerWriting = (file: string) => ({ edits: [{ made: [], changed: [] }], files_written: [file] }) as unknown as BatchAnsweredData;

describe('A node chosen on a page whose session works in a folder of the project', () => {
  it('should show the lines of the file the session names from the project, as the page lists it', async () => {
    const filesRead: string[] = [];
    const nodes = new ChosenNodes(pageOf(filesRead), NO_API, new SessionReads());
    await nodes.choose({ nodeId: 'add-one-book', name: 'Add one book', rules: [] });
    expect([nodes.all[0]?.path, filesRead, nodes.all[0]?.file]).toEqual([LISTED, [LISTED], `file ${LISTED}`]);
  });

  it('should name the file that holds it from the project, for a pane that marks it', async () => {
    const nodes = new ChosenNodes(pageOf([]), NO_API, new SessionReads());
    expect(await nodes.filesOf(['add-one-book'])).toEqual([LISTED]);
  });

  it('should be read again when an edit wrote the file it is written in, named as the session names it', async () => {
    const reads = new SessionReads();
    const page = pageOf([]);
    const nodes = new ChosenNodes(page, NO_API, reads);
    await nodes.choose({ nodeId: 'add-one-book', name: 'Add one book', rules: [] });
    await page.edits.saidBy(() => undefined).sent((trees) => trees, async () => answerWriting(LISTED));
    await new Promise((settled) => setTimeout(settled, 0));
    expect(reads.asked).toEqual(['add-one-book', 'add-one-book']);
  });

  it('should not be read again for an edit that wrote another file whose path ends the same way', async () => {
    const reads = new SessionReads();
    const page = pageOf([]);
    const nodes = new ChosenNodes(page, NO_API, reads);
    await nodes.choose({ nodeId: 'add-one-book', name: 'Add one book', rules: [] });
    await page.edits.saidBy(() => undefined).sent((trees) => trees, async () => answerWriting(OF_PRACTICE));
    await new Promise((settled) => setTimeout(settled, 0));
    expect(reads.asked).toEqual(['add-one-book']);
  });

  // The Node Editor's node is named by its tools from the session's own checkout, which in a ticket's worktree is not how
  // the page names a file (session.graph_source names it from the project): it is followed by its id and path alone.
  it('should not be read again for an edit that wrote only the file the edited node\'s tools name it by', async () => {
    const reads = new SessionReads();
    const page = pageOf([]);
    const nodes = new ChosenNodes(page, NO_API, reads);
    await nodes.choose({ nodeId: 'add-one-book', name: 'Add one book', rules: [] });
    nodes.chooseToEdit({ nodeId: 'pay', name: 'Pay', rules: [], node: { ...sourceOf('pay').node, path: 'pay', file_named_by_tools: 'pay.md' } });
    await page.edits.saidBy(() => undefined).sent((trees) => trees, async () => answerWriting('pay.md'));
    await new Promise((settled) => setTimeout(settled, 0));
    expect(reads.asked).toEqual(['add-one-book']);
  });

  it('should be let go once an edit removed the node above it', async () => {
    const nodes = new ChosenNodes(pageOf([]), NO_API, new SessionReads());
    await nodes.choose({ nodeId: 'add-one-book', name: 'Add one book', rules: [] });
    nodes.nodeRemoved({ node_id: 'sell-books', path: 'sell-books' });
    expect(nodes.all).toEqual([]);
  });
});

// Card b4ff53a63098, step 5 (a): each pane built the node it hands over when pressed from its tree entry itself.
describe('A node pressed in a tree', () => {
  const node = { node_id: 'stories:Story:one', name: 'One', path: 'sell/one' } as never;
  const rules = [{ slug: 'verb-noun-format' }] as never;

  it('should be handed over with its id, name, rules and the node as the tree holds it', () => {
    expect(pressedOf(node, rules)).toEqual({ nodeId: 'stories:Story:one', name: 'One', rules, node });
  });

  it('should name the rule pressed under it', () => {
    expect(pressedOf(node, rules, 'verb-noun-format').rule).toBe('verb-noun-format');
  });
});

// Card b4ff53a63098, step 7 (c): which nodes each pane marks was changed by the guidance page reaching into the store;
// the base names each change (press, markIn) and answers what a pane marks (pressedIn).
describe('The nodes pressed in a pane', () => {
  const node = (nodeId: string, path: string) => ({ nodeId, name: nodeId, rules: [], node: { path } as never });

  it('should hold the node pressed alone in place of those pressed before', () => {
    const chosen = new ChosenNodes(pageOf([]), NO_API, new SessionReads());
    chosen.press('files', node('Cart', 'shop/cart'));
    chosen.press('files', node('Order', 'shop/order'));
    expect(chosen.pressedIn('files')).toEqual([{ nodeId: 'Order', nodePath: 'shop/order' }]);
  });

  it('should hold a node pressed also after those pressed before, once', () => {
    const chosen = new ChosenNodes(pageOf([]), NO_API, new SessionReads());
    chosen.press('files', node('Cart', 'shop/cart'));
    chosen.press('files', node('Order', 'shop/order'), true);
    chosen.press('files', node('Cart', 'shop/cart'), true);
    expect(chosen.pressedIn('files').map((place) => place.nodeId)).toEqual(['Order', 'Cart']);
  });

  it('should keep each pane its own', () => {
    const chosen = new ChosenNodes(pageOf([]), NO_API, new SessionReads());
    chosen.press('files', node('Cart', 'shop/cart'));
    expect(chosen.pressedIn('graph')).toEqual([]);
  });

  it('should mark the nodes another window selected, with no path', () => {
    const chosen = new ChosenNodes(pageOf([]), NO_API, new SessionReads());
    chosen.markIn('graph', ['Cart', 'Order']);
    expect(chosen.pressedIn('graph')).toEqual([{ nodeId: 'Cart', nodePath: '' }, { nodeId: 'Order', nodePath: '' }]);
  });
});

// Card db4eb3ba1918: an epic renamed in the Story UI as it was pressed was handed to the Node Editor by its old id, which
// the graph no longer held, and the Node Editor said it was reading it for ever.
describe('A node handed to the Node Editor by its id alone', () => {
  class ReadsHoldingNone extends SessionReads {
    override async sourceOf(nodeId: string): Promise<NodeSourceData | null> {
      this.asked.push(nodeId);
      return null;
    }
  }

  it('should be kept as it is when pressed again by its id alone, never read again', async () => {
    const reads = new SessionReads();
    const nodes = new ChosenNodes(pageOf([]), NO_API, reads);
    nodes.chooseToEdit({ nodeId: 'browse-books', name: 'Browse Books', rules: [] });
    await new Promise((settled) => setTimeout(settled, 0));
    const edited = nodes.edited;
    nodes.chooseToEdit({ nodeId: 'browse-books', name: 'Browse Books', rules: [] });
    await new Promise((settled) => setTimeout(settled, 0));
    expect([reads.asked, nodes.edited === edited]).toEqual([['browse-books'], true]);
  });

  it('should be let go when the graph no longer holds that id, so the Node Editor asks for a node to be chosen', async () => {
    const nodes = new ChosenNodes(pageOf([]), NO_API, new ReadsHoldingNone());
    nodes.chooseToEdit({ nodeId: 'stories:Epic:.context:Browse Books', name: 'Browse Books', rules: [] });
    await new Promise((settled) => setTimeout(settled, 0));
    expect(nodes.edited).toBeNull();
  });
});

// Card db4eb3ba1918: an epic double-clicked in the Story UI was chosen by its id just as a rename of it landed, so the
// graph held that id no more when it was read; the Content Viewer stayed on the old name, saying the graph held no source
// for it, and the Node Editor let it go. The pane hands over where the node stands (place), by which it is followed.
describe('A node chosen by an id the graph no longer holds, as a rename of it lands', () => {
  const OLD = 'stories:Epic:.:Fill Cart';
  const NEW = 'stories:Epic:.:Fill Big Cart';
  const atPath = (nodeId: string, path: string): NodeSourceData => ({ ...sourceOf(nodeId), node: { ...sourceOf(nodeId).node, name: nodeId.split(':').at(-1)!, path } });
  class ReadsAfterTheRename extends SessionReads {
    override async sourceOf(nodeId: string): Promise<NodeSourceData | null> {
      this.asked.push(nodeId);
      return nodeId === NEW ? atPath(NEW, 'fill-big-cart') : null;
    }
  }
  const graphAfterTheRename = { post: async (_route: string, body: { path: string }) => (body.path === 'fill-big-cart' ? atPath(NEW, 'fill-big-cart') : null) } as unknown as CddApi;
  const RENAME = { practice: 'stories', path: 'fill-cart', path_after: 'fill-big-cart' };
  const pressed = { nodeId: OLD, name: 'Fill Cart', rules: [], place: { practice: 'stories', path: 'fill-cart' } };

  const chosenAsTheRenameLands = async () => {
    const nodes = new ChosenNodes(pageOf([]), graphAfterTheRename, new ReadsAfterTheRename());
    nodes.chooseToEdit(pressed);
    await nodes.choose(pressed);
    return nodes;
  };

  it('should be changed by the rename the change log tells', async () => {
    const nodes = await chosenAsTheRenameLands();
    expect(nodes.isChangedBy(RENAME)).toBe(true);
  });

  it('should be followed to the new path and shown there', async () => {
    const nodes = await chosenAsTheRenameLands();
    await nodes.followed([RENAME]);
    await nodes.readAgain();
    expect(nodes.all.map(({ nodeId, nodePath, note }) => [nodeId, nodePath, note])).toEqual([[NEW, 'fill-big-cart', '']]);
  });

  it('should be the node the Node Editor edits, at the new path', async () => {
    const nodes = await chosenAsTheRenameLands();
    await nodes.followed([RENAME]);
    expect([nodes.edited?.nodeId, nodes.edited?.node?.path]).toEqual([NEW, 'fill-big-cart']);
  });
});

// Card db4eb3ba1918: after the cdd server started again, the change log could not say which nodes changed, and the node
// the Node Editor edits stayed at a path a rename had left.
describe('The node the Node Editor edits, when the change log could not say which nodes changed', () => {
  const editing = (nodes: ChosenNodes<string>) => nodes.chooseToEdit({ nodeId: 'browse-books', name: 'Browse Books', rules: [], node: { ...sourceOf('browse-books').node, path: 'browse-books' } });

  it('should be changed by a rename of it the change log tells, with no node chosen in the Content Viewer', () => {
    const nodes = new ChosenNodes(pageOf([]), NO_API, new SessionReads());
    editing(nodes);
    expect([nodes.isChangedBy({ practice: 'stories', path: 'browse-books', path_after: 'browse-many-books' }), nodes.isChangedBy({ practice: 'stories', path: 'browse-books-later', path_after: null })]).toEqual([true, false]);
  });

  it('should be let go when the graph holds no node where it was', async () => {
    const nodes = new ChosenNodes(pageOf([]), { post: async () => null } as unknown as CddApi, new SessionReads());
    editing(nodes);
    await nodes.followed([], true);
    expect(nodes.edited).toBeNull();
  });

  it('should be followed to where an edit the log still names put it', async () => {
    const asked: unknown[] = [];
    const api = { post: async (_route: string, body: { path: string }) => (asked.push(body.path), { ...sourceOf('browse-many-books'), node: { ...sourceOf('browse-many-books').node, path: body.path } }) } as unknown as CddApi;
    const nodes = new ChosenNodes(pageOf([]), api, new SessionReads());
    editing(nodes);
    await nodes.followed([{ practice: 'stories', path: 'browse-books', path_after: 'browse-many-books' }], true);
    expect([asked, nodes.edited?.nodeId, nodes.edited?.node?.path]).toEqual([['browse-many-books'], 'browse-many-books', 'browse-many-books']);
  });
});
