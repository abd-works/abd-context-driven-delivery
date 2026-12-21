import { describe, expect, it } from 'vitest';
import { NodePlaces } from '@cdd/harness/graph/drawn-edits';
import type { NodeData } from '../../../../../graph/web/generated/graph';
import type { NodeEntered } from '@cdd/harness/graph/node-view';
import { STORIES_IN_THE_KNOWLEDGE_GRAPH } from '@practices/stories/web/knowledge_graph';
import { NodeGraphViews } from '@cdd/harness/graph/node-graph-views';
import { added, childAddings, editFailed, moved, NodeEditRefused, removed, renamed, type NodeEditing } from '@cdd/harness/graph/node-edits';

// Card a61f0a433ad0: what the person enters in the Knowledge Graph's tree, a node added, renamed, removed or moved, goes
// to the one place a page catches what is entered, as what they enter in a node's view does (EntriesCaughtBy).
const MAP = '.context/story-map.md';
const EPIC = { node_id: 'stories:Epic:sell', name: 'Sell', type: 'Epic', type_label: 'Epic', practice: 'stories', source: null, path: 'sell', file_named_by_tools: MAP } as NodeData;

function editingCaughtBy(caught: NodeEntered[]): NodeEditing {
  return {
    views: new NodeGraphViews().registered(STORIES_IN_THE_KNOWLEDGE_GRAPH),
    api: { post: async <Result,>() => ({ failed: false, edits: [] }) as Result },
    sending: { sent: async (_drawing, send) => send(), places: new NodePlaces() },
    caught: (entered) => caught.push(entered),
    failed: () => undefined,
  };
}

describe("The Knowledge Graph tree's edits", () => {
  it('should give a rename to the catch as the name the person entered on the node', async () => {
    const caught: NodeEntered[] = [];
    await renamed(editingCaughtBy(caught), EPIC, 'Sell Books');
    expect(caught).toEqual([{ node: EPIC, kind: 'epic', practice: 'stories', entry: { field: 'name', value: 'Sell Books' } }]);
  });

  it('should give a remove to the catch as the remove the person ran on the node', async () => {
    const caught: NodeEntered[] = [];
    await removed(editingCaughtBy(caught), EPIC);
    expect(caught.map(({ entry }) => entry)).toEqual([{ operation: 'remove', values: {} }]);
  });

  it('should give an add to the catch as the child the person added under the node, by its kind and name', async () => {
    const caught: NodeEntered[] = [];
    const editing = editingCaughtBy(caught);
    const story = childAddings(editing, EPIC).find((each) => each.label === 'Story')!;
    await added(editing, EPIC, story, 'Gift a book');
    expect(caught.map(({ node, entry }) => ({ node: node === EPIC, entry }))).toEqual([{ node: true, entry: { operation: 'add', values: { child: 'Story', name: 'Gift a book' } } }]);
  });

  it('should give a move to the catch as where the person dropped the node', async () => {
    const caught: NodeEntered[] = [];
    await moved(editingCaughtBy(caught), { ...EPIC, read_path: EPIC.path }, { tool: 'epic.move_under', arguments: {} }, { under: 'stories:Area:Story Map' });
    expect(caught.map(({ entry }) => entry)).toEqual([{ operation: 'move', values: { under: 'stories:Area:Story Map' } }]);
  });
});

// A failure of an edit goes where the page sends failures, which the page gives the base (NodeEditing.failed), since the
// base knows no page; a refusal written for the person is said beside the edit, so it goes nowhere else.
describe("A tree edit's failure", () => {
  const failedInto = (told: string[]): NodeEditing => ({ ...editingCaughtBy([]), failed: (failure, context) => told.push(`${context}: ${(failure as Error).message}`) });

  it("should go to the page's failure sink when it is no refusal", () => {
    const told: string[] = [];
    editFailed(failedInto(told), new Error('the server stopped'), 'rename Sell');
    expect(told).toEqual(['rename Sell: the server stopped']);
  });

  it('should go nowhere when the graph refused it for the person', () => {
    const told: string[] = [];
    editFailed(failedInto(told), new NodeEditRefused('Sell is already on the map'), 'rename Sell');
    expect(told).toEqual([]);
  });
});
