import { describe, expect, it } from 'vitest';
import type { NodeData } from '../../../harness/graph/web/generated/graph';
import { unregisteredIn } from '@guidance-panel/shared/graph/node-graph-views-support';
import { NODE_EDITOR_NODE_VIEWS } from './practice-node-views';

// A node of each practice as the graph answers it, named by its tools by its file and its path.
const PRACTICE_NODES = [
  { type: 'Epic', label: 'Epic', practice: 'stories', file: '.context/story-map.md' },
  { type: 'Screen', label: 'Screen', practice: 'ux', file: '.context/ux-map.md' },
  { type: 'Aggregate', label: 'Aggregate', practice: 'ddd', file: '.context/domain-model.md' },
  { type: 'OoadClass', label: 'Class', practice: 'clean_engineering', file: 'shop/.context/shop-model.md' },
  { type: 'Observation', label: 'Observation', practice: 'bdd', file: 'shop/cart_spec.py' },
];

function nodeOf(node: (typeof PRACTICE_NODES)[number]): NodeData {
  return { node_id: 'cart', name: 'cart', type: node.type, type_label: node.label, practice: node.practice, source: { file: node.file, start_line: 1, end_line: 2 }, path: 'cart', file_named_by_tools: node.file } as NodeData;
}

// The second judging of card 17d7688e8ff0, fault 6: the Node Editor's registry of each practice's node views had no
// example. It takes each practice's presentation for the Content Viewer, whose chosen nodes it edits.
describe('The node views the Node Editor registers', () => {
  it('should hold every kind each practice generates, so the Node Editor offers every node its fields and edits', () => {
    expect(unregisteredIn(NODE_EDITOR_NODE_VIEWS)).toEqual([]);
  });

  for (const node of PRACTICE_NODES) {
    it(`should edit a ${node.label} on the ${node.practice} practice's generated base view`, () => {
      expect(NODE_EDITOR_NODE_VIEWS.baseViewOf(nodeOf(node)) !== null).toBe(true);
    });
  }
});
