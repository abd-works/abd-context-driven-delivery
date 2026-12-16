import { describe, expect, it } from 'vitest';
import type { NodeData } from '@cdd/harness/graph/graph';
import { registerStoriesNodeViews } from '@stories-client/stories-node-views';
import { nodeDragging, type NodeEditing } from './node-graph-view';
import { NodeGraphViews } from './node-graph-views';

// The Stories practice's own node views, as the Knowledge Graph app registers them.
const EDITING: NodeEditing = { views: registerStoriesNodeViews(new NodeGraphViews()), api: { post: async () => null }, onEdited: async () => undefined };

function nodeOf(type: string, path: string): NodeData {
  return { node_id: path, name: path, type, type_label: type, practice: 'stories', source: { file: 'story_tests/sell/checkout_story.test.md', start_line: 1, end_line: 2 }, path } as NodeData;
}

describe('A tree entry of the Knowledge Graph', () => {
  describe('that shows a step, whose client moves it before another', () => {
    it('should be dragged to move its step', () => {
      expect(nodeDragging(nodeOf('Step', 'sell/checkout/pay/given-a-cart'), EDITING)).toHaveProperty('draggable', true);
    });
  });

  describe('that shows an outline example, which keeps the place its table gives it', () => {
    it('should offer no move', () => {
      expect(nodeDragging(nodeOf('Example', 'sell/checkout/pay/1'), EDITING)).toEqual({});
    });
  });
});
