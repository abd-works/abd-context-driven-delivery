import { describe, expect, it } from 'vitest';
import type { BatchEdit } from '@cdd/cdd-shared';
import { DrawnEdits } from '@cdd/harness/graph/drawn-edits';
import type { ExplorerEntryData, NodeData } from '@cdd/harness/graph/graph';
import { STORIES_NODE_KINDS } from '@practices/stories/web/generated/stories-node-kinds';
import { StoriesNodeViewGenerated } from '@practices/stories/web/generated/stories-node-view';
import { ExplorerTrees } from '@cdd/harness/graph/explorer-trees';
import { moved, removed, renamed } from './node-edits';
import type { NodeEditing } from './node-graph-view';
import { NodeGraphViews } from './node-graph-views';

// Card f997629e01a8: the Knowledge Graph names each edit by the path the graph gave the node, as the Story UI does
// (story-map-client.spec.tsx, an epic nested two deep). The fixture is the epic Pick Books nested two deep, under Sell
// Books and Fill Cart, holding the stories Add Book To Cart and Gift A Book. The graph answers a rename with the
// renamed node's entry closed (Graph.changed_in_tree), so its stories are not in the answer.

const FILE = '.context/story-map.md';

function nodeOf(type: string, path: string): NodeData {
  return { node_id: `stories:${type}:${path}`, name: path.slice(path.lastIndexOf('/') + 1), type, type_label: type, practice: 'stories', source: { file: FILE, start_line: 1, end_line: 2 }, path, file_named_by_tools: FILE } as NodeData;
}

function entryOf(node: NodeData, children: ExplorerEntryData[] = [], left_out = 0): ExplorerEntryData {
  return { node, label: node.name, children, rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], is_unread: false, has_unread_links: false, unread_files_naming_it: null, files_changed_since_check: 0, edge: null, children_left_out: left_out, creations: [], violation_total: 0 } as unknown as ExplorerEntryData;
}

const PICK_BOOKS = nodeOf('SubEpic', 'sell-books/fill-cart/pick-books');
const CHOOSE_BOOKS = nodeOf('SubEpic', 'sell-books/fill-cart/choose-books');
const STORIES = () => [entryOf(nodeOf('Story', 'sell-books/fill-cart/pick-books/add-book-to-cart')), entryOf(nodeOf('Story', 'sell-books/fill-cart/pick-books/gift-a-book'))];
const TREES = new ExplorerTrees([entryOf(nodeOf('Epic', 'sell-books'), [entryOf(nodeOf('SubEpic', 'sell-books/fill-cart'), [entryOf(PICK_BOOKS, STORIES())])])]);

// The Knowledge Graph's editing over TREES: each graph.batch kept, an epic.rename answered with the epic's entry closed
// at its new path, every other edit answered with nothing changed.
function editingOnTrees() {
  const posted: BatchEdit[] = [];
  let trees = TREES;
  const drawn = new DrawnEdits(TREES, (shown) => { trees = shown; });
  const answerOf = (edit: BatchEdit) => ({ tool: edit.tool, position: 1, failure: '', refusal: '', told: {}, made: [], changed: edit.tool === 'epic.rename' ? [{ entry: entryOf(CHOOSE_BOOKS, [], 2), under: '', after: '' }] : [] });
  const api = { post: async <Result,>(_path: string, body: Record<string, unknown> = {}) => {
    const edits = body.edits as BatchEdit[];
    posted.push(...edits);
    return { edits: edits.map(answerOf), failed: false, files_written: [], files_waiting: [], formats_written: [], first_position: 1, last_position: 1 } as Result;
  } };
  const editing: NodeEditing = { views: new NodeGraphViews().registered(STORIES_NODE_KINDS, StoriesNodeViewGenerated), api, sending: drawn };
  const story = (name: string) => found(trees.entries, name);
  return { editing, posted, story };
}

function found(entries: ExplorerEntryData[], name: string): NodeData {
  for (const entry of entries) {
    if (entry.node.name === name) return entry.node;
    const below = entry.children.length ? found(entry.children, name) : null;
    if (below) return below;
  }
  return null as unknown as NodeData;
}

// The editing with Pick Books renamed Choose Books and answered.
async function renamedEpic() {
  const editing = editingOnTrees();
  await renamed(editing.editing, PICK_BOOKS, 'Choose Books');
  return editing;
}

describe('an epic nested two deep, renamed in the Knowledge Graph, the graph answering it at its new path', () => {
  it('should send the rename naming the epic at its whole path', async () => {
    const { posted } = await renamedEpic();
    expect(posted.map((edit) => [edit.tool, edit.arguments.read_path])).toEqual([['epic.rename', 'sell-books/fill-cart/pick-books']]);
  });

  describe('with a story under it then renamed', () => {
    it('should name the story at the whole path under the epic\'s new one', async () => {
      const { editing, posted, story } = await renamedEpic();
      await renamed(editing, story('add-book-to-cart'), 'Add Books To Cart');
      expect(posted.at(-1)!.arguments.read_path).toBe('sell-books/fill-cart/choose-books/add-book-to-cart');
    });
  });

  describe('with a story under it then removed', () => {
    it('should name the story at the whole path under the epic\'s new one', async () => {
      const { editing, posted, story } = await renamedEpic();
      await removed(editing, story('add-book-to-cart'));
      expect(posted.at(-1)!.arguments.read_path).toBe('sell-books/fill-cart/choose-books/add-book-to-cart');
    });
  });

  describe('with the story under it still drawn as it was read', () => {
    it('should draw the story where it was read, the page\'s sending naming it under the epic\'s new path', async () => {
      const { editing, story } = await renamedEpic();
      expect([story('add-book-to-cart').path, editing.sending.places.placeOf(story('add-book-to-cart')).read_path]).toEqual(['sell-books/fill-cart/pick-books/add-book-to-cart', 'sell-books/fill-cart/choose-books/add-book-to-cart']);
    });
  });

  describe('with a story under it then moved after the other', () => {
    it('should name both stories at their whole paths under the epic\'s new one', async () => {
      const { editing, posted, story } = await renamedEpic();
      const dragged = story('add-book-to-cart');
      const now = editing.sending.places.placeOf(dragged);
      const edits = editing.views.of(dragged)!.client(editing.api, now.file, now.read_path).edits;
      await moved(editing, { ...dragged, read_path: dragged.path }, edits.moveAfter!(editing.sending.places.placeOf(story('gift-a-book'))), { after: story('gift-a-book').node_id });
      expect(posted.at(-1)!.arguments).toEqual({ file: FILE, read_path: 'sell-books/fill-cart/choose-books/add-book-to-cart', other: { file: FILE, read_path: 'sell-books/fill-cart/choose-books/gift-a-book' } });
    });
  });
});
