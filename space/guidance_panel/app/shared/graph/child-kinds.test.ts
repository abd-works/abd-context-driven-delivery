import { describe, expect, it } from 'vitest';
import type { NodeKind } from '@cdd/cdd-node-kinds';
import { STORIES_NODE_KINDS } from '@practices/stories/web/generated/stories-node-kinds';

// Card 5257b958bc64, B7: a page added a node last and then moved it to its place, two edits and two writes of the
// file. A kind's child is added at its place in one edit: its new_<type> tool takes the sibling it goes before.

const MAP = '.context/story-map.md';
const TAKE_ORDERS = { file: MAP, read_path: 'sell-books/take-orders' };

function childOf(tools: string, label: string) {
  const kind = STORIES_NODE_KINDS.find((each: NodeKind) => each.tools === tools)!;
  return kind.childKinds.find(child => child.label === label)!;
}

describe('a child a node adds through its own node tool', () => {
  describe('with the sibling it goes before', () => {
    it('should be one edit of the add, naming the sibling, as epic.new_story takes it', () => {
      const edit = childOf('epic', 'Story').edit(TAKE_ORDERS, 'Ship Order', 'sell-books/take-orders/pay-order');
      expect(edit).toEqual({ tool: 'epic.new_story', arguments: { ...TAKE_ORDERS, name: 'Ship Order', before: 'sell-books/take-orders/pay-order' } });
    });

    it('should name the sibling a sub-epic goes before, as epic.new_epic takes it', () => {
      const edit = childOf('epic', 'Sub-epic').edit({ file: MAP, read_path: 'sell-books' }, 'Ship Orders', 'sell-books/take-orders');
      expect(edit).toEqual({ tool: 'epic.new_epic', arguments: { file: MAP, read_path: 'sell-books', name: 'Ship Orders', before: 'sell-books/take-orders' } });
    });

    it('should name the epic a top epic goes before, as story-map.new_epic takes it', () => {
      const edit = childOf('story-map', 'Epic').edit({ file: MAP, read_path: '' }, 'Return Books', 'sell-books');
      expect(edit.arguments).toEqual({ file: MAP, name: 'Return Books', before: 'sell-books' });
    });
  });

  describe('with no sibling named', () => {
    it('should add it last, sending no before', () => {
      const edit = childOf('epic', 'Story').edit(TAKE_ORDERS, 'Ship Order');
      expect(edit.arguments.before).toBeUndefined();
    });
  });
});
