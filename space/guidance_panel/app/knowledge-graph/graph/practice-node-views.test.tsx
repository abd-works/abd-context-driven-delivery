import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import type { NodeData } from '@cdd/harness/graph/graph';
import { NodeEditorView } from '../../node-editor/node-editor-view';
import type { NodeEditing } from './node-graph-view';
import { NODE_VIEWS } from './practice-node-views';

// A node of each practice as the graph answers it, named by its tools by its file and its path: each row of the outline
// A node of any practice is renamed in the Node Editor through its practice's client (Edit Node In Practice Explorer).
const PRACTICE_NODES = [
  { row: 'screen', type: 'Screen', practice: 'ux', file: '.context/ux-map.md', path: 'cart', tools: 'screen', renamed: 'Shopping Cart' },
  { row: 'aggregate', type: 'Aggregate', practice: 'ddd', file: '.context/domain-model.md', path: 'cart', tools: 'aggregate', renamed: 'Basket' },
  { row: 'class', type: 'OoadClass', practice: 'clean_engineering', file: 'shop/.context/shop-model.md', path: 'shelf', tools: 'ooad-class', renamed: 'Bookshelf' },
  { row: 'context', type: 'Context', practice: 'bdd', file: 'shop/cart_spec.py', path: 'with-an-empty-cart', tools: 'context', renamed: 'with no books in the cart' },
  { row: 'background', type: 'Background', practice: 'stories', file: 'story_tests/sell/checkout_story.test.md', path: 'a-full-cart', tools: 'background', renamed: 'A cart of two books' },
];

function nodeOf(node: (typeof PRACTICE_NODES)[number]): NodeData {
  return { node_id: node.path, name: node.path, type: node.type, type_label: node.type, practice: node.practice, source: { file: node.file, start_line: 1, end_line: 2 }, path: node.path, file_named_by_tools: node.file } as NodeData;
}

// The node views the Knowledge Graph app registers for every practice, over an API that keeps each call.
function editingThatKeeps(posted: { path: string; body: Record<string, unknown> }[]): NodeEditing {
  return { views: NODE_VIEWS, api: { post: async (path, body) => { posted.push({ path, body }); return null; } }, sending: { sent: async (_drawing, send) => send() } };
}

afterEach(cleanup);

describe('The node views the Knowledge Graph registers', () => {
  for (const node of PRACTICE_NODES) {
    describe(`for a ${node.row} of the ${node.practice} practice`, () => {
      it('should be registered, so its entry and the Node Editor edit it', () => {
        expect(NODE_VIEWS.of(nodeOf(node))?.tools).toBe(node.tools);
      });

      it(`should read it with ${node.tools}.show and rename it in the Node Editor through ${node.tools}.rename`, async () => {
        const posted: { path: string; body: Record<string, unknown> }[] = [];
        render(<NodeEditorView node={nodeOf(node)} editing={editingThatKeeps(posted)} />);
        fireEvent.change(screen.getByLabelText('Rename'), { target: { value: node.renamed } });
        fireEvent.keyDown(screen.getByLabelText('Rename'), { key: 'Enter' });
        await new Promise((settled) => setTimeout(settled, 0));
        expect(posted).toEqual([
          { path: `/${node.tools}/${encodeURIComponent(node.file)}/${node.path}/show`, body: {} },
          { path: '/graph/batch', body: { edits: [{ tool: `${node.tools}.rename`, arguments: { file: node.file, read_path: node.path, name: node.renamed } }] } },
        ]);
      });
    });
  }
});
