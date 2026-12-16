import { describe, expect, it } from 'vitest';
import type { DragEvent } from 'react';
import type { NodeData } from '@cdd/harness/graph/graph';
import { registerStoriesNodeViews } from '@stories-client/stories-node-views';
import { nodeDragging, type NodeEditing } from './node-graph-view';
import { NodeGraphViews } from './node-graph-views';

const FILE = 'story_tests/sell/checkout_story.test.md';

// The Stories practice's own node views, as the Knowledge Graph app registers them, over an API that keeps each call.
function editingThatKeeps(posted: { path: string; body: Record<string, unknown> }[]): NodeEditing {
  return { views: registerStoriesNodeViews(new NodeGraphViews()), api: { post: async (path, body) => { posted.push({ path, body }); return null; } }, onEdited: async () => undefined };
}

const EDITING = editingThatKeeps([]);

function nodeOf(type: string, path: string): NodeData {
  return { node_id: path, name: path, type, type_label: type, practice: 'stories', source: { file: FILE, start_line: 1, end_line: 2 }, path } as NodeData;
}

// What a browser hands the entry a node is dragged from, then the entry it is dropped on.
function dropped(from: NodeData, on: NodeData, editing: NodeEditing): boolean {
  const carried = new Map<string, string>();
  const transfer = { setData: (kind: string, value: string) => carried.set(kind, value), getData: (kind: string) => carried.get(kind) ?? '', get types() { return [...carried.keys()]; } };
  let taken = false;
  const event = { dataTransfer: transfer, preventDefault: () => { taken = true; } } as unknown as DragEvent;
  nodeDragging(from, editing).onDragStart?.(event);
  nodeDragging(on, editing).onDrop?.(event);
  return taken;
}

describe('A tree entry of the Knowledge Graph', () => {
  describe('that shows a step, whose client moves it before another', () => {
    it('should be dragged to move its step', () => {
      expect(nodeDragging(nodeOf('Step', 'sell/checkout/pay/given-a-cart'), EDITING)).toHaveProperty('draggable', true);
    });
  });

  describe('that shows an outline example, which keeps the place its table gives it', () => {
    it('should not be dragged', () => {
      expect(nodeDragging(nodeOf('Example', 'sell/checkout/pay/1'), EDITING)).not.toHaveProperty('draggable');
    });
  });

  describe('that shows a story dropped on another story', () => {
    it('should move the dropped story before it', () => {
      const posted: { path: string; body: Record<string, unknown> }[] = [];
      dropped(nodeOf('Story', 'sell/fill-cart/change-quantity'), nodeOf('Story', 'sell/fill-cart/add-book'), editingThatKeeps(posted));
      expect(posted).toEqual([{ path: `/story/${encodeURIComponent(FILE)}/${encodeURIComponent('sell/fill-cart/change-quantity')}/move-before`, body: { other: { file: FILE, read_path: 'sell/fill-cart/add-book' } } }]);
    });
  });

  describe('that shows a sub-epic a story is dropped on', () => {
    it('should move the story under it', () => {
      const posted: { path: string; body: Record<string, unknown> }[] = [];
      dropped(nodeOf('Story', 'sell/fill-cart/change-quantity'), nodeOf('SubEpic', 'sell/check-out'), editingThatKeeps(posted));
      expect(posted).toEqual([{ path: `/story/${encodeURIComponent(FILE)}/${encodeURIComponent('sell/fill-cart/change-quantity')}/move-under`, body: { parent: { file: FILE, read_path: 'sell/check-out' } } }]);
    });
  });

  describe('that shows a story a scenario of another story is dropped on', () => {
    it('should move the scenario under it', () => {
      const posted: { path: string; body: Record<string, unknown> }[] = [];
      dropped(nodeOf('Scenario', 'sell/fill-cart/add-book/add-one-book'), nodeOf('Story', 'sell/fill-cart/change-quantity'), editingThatKeeps(posted));
      expect(posted.map((each) => each.path.split('/').pop())).toEqual(['move-under']);
    });
  });

  describe('that shows a scenario a story is dropped on, which holds no stories', () => {
    it('should take no drop', () => {
      const posted: { path: string; body: Record<string, unknown> }[] = [];
      expect(dropped(nodeOf('Story', 'sell/fill-cart/change-quantity'), nodeOf('Scenario', 'sell/fill-cart/add-book/add-one-book'), editingThatKeeps(posted))).toBe(false);
      expect(posted).toEqual([]);
    });
  });

  describe('that shows a node no practice registered views for', () => {
    it('should take no drop', () => {
      expect(nodeDragging(nodeOf('Aggregate', 'shop/cart'), EDITING)).toEqual({});
    });
  });
});
