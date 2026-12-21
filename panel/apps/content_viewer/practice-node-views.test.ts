import { describe, expect, it } from 'vitest';
import type { NodeData } from '../../../harness/graph/web/generated/graph';
import { unregisteredIn } from '@guidance-panel/shared/graph/node-graph-views-support';
import { CONTENT_VIEWER_NODE_VIEWS } from './practice-node-views';

// A node of each practice as the graph answers it, named by its tools by its file and its path, and whether its practice
// draws a mark of its own beside its kind (UX draws none yet).
const PRACTICE_NODES = [
  { type: 'Epic', label: 'Epic', practice: 'stories', marked: true, file: '.context/story-map.md' },
  { type: 'Screen', label: 'Screen', practice: 'ux', marked: false, file: '.context/ux-map.md' },
  { type: 'Aggregate', label: 'Aggregate', practice: 'ddd', marked: true, file: '.context/domain-model.md' },
  { type: 'OoadClass', label: 'Class', practice: 'clean_engineering', marked: true, file: 'shop/.context/shop-model.md' },
  { type: 'Observation', label: 'Observation', practice: 'bdd', marked: true, file: 'shop/cart_spec.py' },
];

function nodeOf(node: (typeof PRACTICE_NODES)[number]): NodeData {
  return { node_id: 'cart', name: 'cart', type: node.type, type_label: node.label, practice: node.practice, source: { file: node.file, start_line: 1, end_line: 2 }, path: 'cart', file_named_by_tools: node.file } as NodeData;
}

// Card 17d7688e8ff0: the Content Viewer takes each practice's node views from that practice's own presentation for it
// (web/content_viewer/), never from another app's registry.
describe('The node views the Content Viewer registers', () => {
  it('should hold every kind each practice generates, so no practice is drawn as plain rows', () => {
    expect(unregisteredIn(CONTENT_VIEWER_NODE_VIEWS)).toEqual([]);
  });

  for (const node of PRACTICE_NODES) {
    it(`should draw a ${node.label} on the ${node.practice} practice's generated base view, with its practice's mark when it draws one`, () => {
      expect([CONTENT_VIEWER_NODE_VIEWS.baseViewOf(nodeOf(node)) !== null, CONTENT_VIEWER_NODE_VIEWS.markOf(node.label) !== null]).toEqual([true, node.marked]);
    });
  }
});
