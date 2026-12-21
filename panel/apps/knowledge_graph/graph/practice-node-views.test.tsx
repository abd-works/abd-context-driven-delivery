import { afterEach, describe, expect, it } from 'vitest';
import { NodePlaces } from '@cdd/harness/graph/drawn-edits';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import type { NodeData } from '../../../../harness/graph/web/generated/graph';
import { NodeEditorView } from '../../node_editor/node-editor-view';
import type { NodeEditing } from '@cdd/harness/graph/node-edits';
import { STORIES_IN_THE_KNOWLEDGE_GRAPH } from '@practices/stories/web/knowledge_graph';
import { NodeGraphViews } from '@cdd/harness/graph/node-graph-views';
import { NODE_VIEWS } from './practice-node-views';
import { PRACTICES_DRAWN, unregisteredIn } from '@guidance-panel/shared/graph/node-graph-views-support';

// A node of each practice as the graph answers it, named by its tools by its file and its path: each row of the outline
// A node of any practice is renamed in the Node Editor through its practice's client (Edit Node In Practice Explorer).
const PRACTICE_NODES = [
  { row: 'screen', type: 'Screen', practice: 'ux', file: '.context/ux-map.md', path: 'cart', tools: 'screen', renamed: 'Shopping Cart' },
  { row: 'aggregate', type: 'Aggregate', practice: 'ddd', file: '.context/domain-model.md', path: 'cart', tools: 'aggregate', renamed: 'Basket' },
  { row: 'class', type: 'OoadClass', practice: 'clean_engineering', file: 'shop/.context/shop-model.md', path: 'shelf', tools: 'ooad-class', renamed: 'Bookshelf' },
  { row: 'context', type: 'Context', practice: 'bdd', file: 'shop/cart_spec.py', path: 'with-an-empty-cart', tools: 'context', renamed: 'with no books in the cart' },
  { row: 'background', type: 'Background', practice: 'stories', file: 'story_tests/sell/checkout_story.test.md', path: 'a-full-cart', tools: 'background', renamed: 'A cart of two books' },
  // A step is held as the Given, When or Then it is, never as a plain Step (card 4b1c03dc98d6).
  { row: 'step', type: 'Then', practice: 'stories', file: 'story_tests/sell/checkout_story.test.md', path: 'add-one-book/step-3', tools: 'step', renamed: 'the cart holds a single book' },
];

function nodeOf(node: (typeof PRACTICE_NODES)[number]): NodeData {
  return { node_id: node.path, name: node.path, type: node.type, type_label: node.type, practice: node.practice, source: { file: node.file, start_line: 1, end_line: 2 }, path: node.path, file_named_by_tools: node.file } as NodeData;
}

// The node views the Knowledge Graph app registers for every practice, over an API that keeps each call.
function editingThatKeeps(posted: { path: string; body: Record<string, unknown> }[]): NodeEditing {
  return { views: NODE_VIEWS, api: { post: async (path, body) => { posted.push({ path, body }); return null; } }, sending: { sent: async (_drawing, send) => send(), places: new NodePlaces() }, failed: () => undefined };
}

afterEach(cleanup);

describe('The node views the Knowledge Graph registers', () => {
  for (const node of PRACTICE_NODES) {
    describe(`for a ${node.row} of the ${node.practice} practice`, () => {
      it('should be registered, so its entry and the Node Editor edit it', () => {
        expect(NODE_VIEWS.of(nodeOf(node))?.tools).toBe(node.tools);
      });

      it(`should draw it on the ${node.practice} practice's generated base view, registered with its kinds`, () => {
        const BaseView = NODE_VIEWS.baseViewOf(nodeOf(node))!;
        const { container } = render(<BaseView node={{ isRead: true }} kind={node.tools}>{() => <span>drawn</span>}</BaseView>);
        expect(container.querySelector('.cdd-node-view')?.classList.contains(`cdd-practice-${node.practice}`)).toBe(true);
      });

      it(`should read it with ${node.tools}.show and rename it in the Node Editor through ${node.tools}.rename`, async () => {
        const posted: { path: string; body: Record<string, unknown> }[] = [];
        render(<NodeEditorView node={nodeOf(node)} editing={editingThatKeeps(posted)} />);
        fireEvent.change(screen.getByLabelText('Rename'), { target: { value: node.renamed } });
        fireEvent.keyDown(screen.getByLabelText('Rename'), { key: 'Enter' });
        await new Promise((settled) => setTimeout(settled, 0));
        expect(posted).toEqual([
          { path: `/${node.tools}/${encodeURIComponent(node.file)}/${encodeURIComponent(node.path)}/show`, body: {} },
          { path: '/graph/batch', body: { edits: [{ tool: `${node.tools}.rename`, arguments: { file: node.file, read_path: node.path, name: node.renamed } }] } },
        ]);
      });
    });
  }
});

// What each node class declares in Python (child_kinds, child_labels, movable_under), generated as its kind, so the tree
// keeps no list of its own (card b6c24c27fc18).
describe('The kinds every practice declares in Python', () => {
  const MAP = '.context/ux-map.md';

  it('should move a UX region under a screen named by its path, as region.move_under takes it', () => {
    const region = NODE_VIEWS.ofType('Region')!;
    const moved = region.moveUnder?.({ file: MAP, read_path: 'cart/items' }, { file: MAP, read_path: 'checkout' });
    expect([region.movableUnder, moved]).toEqual([['Screen'], { tool: 'region.move_under', arguments: { file: MAP, read_path: 'cart/items', parent: 'checkout' } }]);
  });

  it('should move a story under an epic named by its place, as story.move_under takes it', () => {
    const place = { file: '.context/story-map.md', read_path: 'sell/join' };
    const epic = { file: '.context/story-map.md', read_path: 'buy' };
    expect(NODE_VIEWS.ofType('Story')!.moveUnder?.(place, epic)).toEqual({ tool: 'story.move_under', arguments: { ...place, parent: epic } });
  });

  it('should add a sub-epic under an epic through epic.new_epic, under what a person calls it', () => {
    const subEpic = NODE_VIEWS.ofType('SubEpic')!.childKinds[0];
    expect([subEpic.label, subEpic.edit({ file: '.context/story-map.md', read_path: 'sell' }, 'Pay')]).toEqual(['Sub-epic', { tool: 'epic.new_epic', arguments: { file: '.context/story-map.md', read_path: 'sell', name: 'Pay' } }]);
  });

  it('should give no base view for a node of no kind it registers, such as a practice of no node kinds', () => {
    const tddNode = { node_id: 'tdd', name: 'TDD', type: 'Practice', type_label: 'Practice', practice: 'tdd', source: null, path: 'tdd', file_named_by_tools: 'tdd.md' } as unknown as NodeData;
    expect(NODE_VIEWS.baseViewOf(tddNode)).toBeNull();
  });

  it('should offer no remove on a UX map, which has no remove tool', () => {
    expect(NODE_VIEWS.ofType('UxMap')!.client({ post: async () => null }, MAP, 'ux-map').edits.remove).toBeUndefined();
  });
});

describe('The generated node kinds of every practice', () => {
  it('should be found, one list for each practice the install generates, through its web package', () => {
    expect(Object.keys(PRACTICES_DRAWN).length).toBeGreaterThanOrEqual(5);
  });

  it('should each be registered in NODE_VIEWS, so no practice is drawn as plain rows', () => {
    expect(unregisteredIn(NODE_VIEWS)).toEqual([]);
  });

  it("should name a practice's kinds when its list is left out of the views", () => {
    const withoutBdd = new NodeGraphViews().registered(STORIES_IN_THE_KNOWLEDGE_GRAPH);
    expect(unregisteredIn(withoutBdd)).toContain('BDD_DRAWN spec');
  });
});

// Card 1fdf43015170: the mark beside each kind's name is drawn by the practice that declares the kind, in its
// presentation, and the app draws only the marks of what no practice declares, such as a file or a rule.
describe('The marks the Knowledge Graph draws beside each kind of node', () => {
  it("should be each practice's own, from its presentation", () => {
    expect(['Epic', 'Aggregate', 'Class', 'Observation'].map((label) => NODE_VIEWS.markOf(label) !== null)).toEqual([true, true, true, true]);
  });

  it('should be none from a practice for what no practice declares, which the app draws', () => {
    expect(['File', 'Rule', 'Practice', 'Story shared'].map((label) => NODE_VIEWS.markOf(label))).toEqual([null, null, null, null]);
  });
});
