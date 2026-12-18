import { afterEach, describe, expect, it, vi } from 'vitest';
import type { DragEvent } from 'react';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import type { NodeData } from '@cdd/harness/graph/graph';
import { STORIES_NODE_KINDS } from '@practices/stories/web/generated/stories-node-kinds';
import { StoriesNodeViewGenerated } from '@practices/stories/web/generated/stories-node-view';
import { failures } from './graph-page';
import { NodeGraphView, nodeDragging, type NodeAround, type NodeDrop, type NodeEditing } from './node-graph-view';
import { NodeEditorView } from '../../node-editor/node-editor-view';
import { NodeGraphViews } from './node-graph-views';
import { ExplorerTrees } from '../../shared/graph/explorer-trees';
import { DrawnEdits } from '@cdd/harness/graph/drawn-edits';
import type { ExplorerEntryData } from '@cdd/harness/graph/graph';

// node's entry of the tree, holding children.
function entryOf(node: NodeData, children: ExplorerEntryData[] = []): ExplorerEntryData {
  return { node, label: node.name, children, rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], is_unread: false, has_unread_links: false, unread_files_naming_it: null, files_changed_since_check: 0, edge: null, children_left_out: 0, creations: [], violation_total: 0 };
}

const FILE = 'story_tests/sell/checkout_story.test.md';
const MAP = '.context/story-map.md';
const SLICE = '.context/thin-slice.md';

// The Stories practice's own node views, as the Knowledge Graph app registers them, over an API that keeps each call.
function editingThatKeeps(posted: { path: string; body: Record<string, unknown> }[]): NodeEditing {
  return { views: new NodeGraphViews().registered(STORIES_NODE_KINDS, StoriesNodeViewGenerated), api: { post: async (path, body) => { posted.push({ path, body }); return null; } }, sending: { sent: async (_drawing, send) => send() } };
}

const EDITING = editingThatKeeps([]);

function nodeOf(type: string, path: string): NodeData {
  return { node_id: path, name: path, type, type_label: type, practice: 'stories', source: { file: FILE, start_line: 1, end_line: 2 }, path, file_named_by_tools: FILE } as NodeData;
}

// An increment as the graph answers it: written in the thin slice, and named by its tools by the story map's file.
function incrementOf(path: string): NodeData {
  return { ...nodeOf('Increment', path), source: { file: SLICE, start_line: 3, end_line: 9 }, file_named_by_tools: MAP };
}


// What a browser hands the entry a node is dragged from, then the entry it is dragged over and dropped on, at depth (0 at
// the entry's top edge, 1 at its bottom). Over the entry, as browsers do, the drag's data cannot be read, only its types.
function dragOver(from: NodeData, on: NodeData, editing: NodeEditing, depth: number, around: NodeAround = {}) {
  const carried = new Map<string, string>();
  let reading = false;
  const transfer = { setData: (kind: string, value: string) => carried.set(kind, value), getData: (kind: string) => (reading ? carried.get(kind) ?? '' : ''), get types() { return [...carried.keys()]; } };
  let taken = false;
  const shown: (NodeDrop | null)[] = [];
  const event = { dataTransfer: transfer, clientY: 100 + depth * 20, currentTarget: { getBoundingClientRect: () => ({ top: 100, height: 20 }) }, preventDefault: () => { taken = true; } } as unknown as DragEvent;
  nodeDragging(from, editing).onDragStart?.(event);
  const target = nodeDragging(on, editing, around, (drop) => shown.push(drop));
  target.onDragOver?.(event);
  const takenOver = taken;
  return { shown, takenOver, drop: () => { reading = true; taken = false; target.onDrop?.(event); return taken; } };
}

function dropped(from: NodeData, on: NodeData, editing: NodeEditing, depth = 0.5, around: NodeAround = {}): boolean {
  return dragOver(from, on, editing, depth, around).drop();
}

const posts = () => [] as { path: string; body: Record<string, unknown> }[];
// One move as graph.batch is sent it: the moved node's tool, its file and path, and where it goes (card dd2a52877138: a
// drop called the node's client, whose answer the tree never drew, so the node kept the path it no longer had).
const moveOf = (type: string, path: string, how: 'before' | 'under', place: string, file = FILE) => ({ tool: `${type}.move_${how}`, arguments: { file, read_path: path, [how === 'before' ? 'other' : 'parent']: { file, read_path: place } } });
const batchOf = (...edits: Record<string, unknown>[]) => ({ path: '/graph/batch', body: { edits } });

describe('A tree entry of the Knowledge Graph', () => {
  afterEach(cleanup);

  // Card 7cb68d2b7fa1: a node removed with the tree's ✕ stayed in the Node Editor until another was chosen. Card
  // d0bd7ea6b8b4: the graph's answer decides it plainly, as graph.batch answers it (BatchAnswered); a refusal or a failure
  // throws before anything is told, so an answer with nothing in it still removed the node.
  describe('whose node is removed', () => {
    // Card 094376090ec5: the ✕ asked with window.confirm, which the Claude app's built-in browser always cancels, so no
    // node could be removed there. It asks in the page.
    it('should ask in the page, never with a browser question, and send nothing on No', async () => {
      const posted = vi.fn(async () => ({}));
      const confirmed = vi.spyOn(window, 'confirm').mockReturnValue(false);
      render(<NodeGraphView node={nodeOf('Story', 'sell/checkout')} editing={{ ...EDITING, api: { post: posted as never } }} />);
      fireEvent.click(screen.getByTestId('node-remove'));
      const asked = screen.getByTestId('node-remove-ask').textContent;
      fireEvent.click(screen.getByTestId('node-remove-no'));
      await new Promise((settled) => setTimeout(settled, 0));
      const calls = [confirmed.mock.calls.length, posted.mock.calls.length];
      confirmed.mockRestore();
      expect([asked, calls, screen.queryByTestId('node-remove-ask'), Boolean(screen.getByTestId('node-remove'))]).toEqual(['Remove sell/checkout?YesNo', [0, 0], null, true]);
    });

    const removedWith = async (post: () => Promise<unknown>) => {
      const removed = vi.fn();
      const confirmed = vi.spyOn(window, 'confirm').mockReturnValue(false);
      const told = vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      const editing = { ...EDITING, api: { post: post as never }, removed };
      render(<NodeGraphView node={nodeOf('Story', 'sell/checkout')} editing={editing} />);
      fireEvent.click(screen.getByTestId('node-remove'));
      fireEvent.click(screen.getByTestId('node-remove-yes'));
      await new Promise((settled) => setTimeout(settled, 0));
      confirmed.mockRestore();
      told.mockRestore();
      return removed;
    };
    const answered = (edit: Record<string, unknown>) => async () => ({ edits: [{ tool: 'story.remove', position: 7, failure: '', refusal: '', told: {}, made: [], changed: [], ...edit }], failed: !!(edit.failure || edit.refusal) });

    it('should tell the node removed once the graph answers the remove', async () => {
      expect((await removedWith(answered({}))).mock.calls.map(([node]) => node.node_id)).toEqual(['sell/checkout']);
    });

    it('should tell the node removed when the remove answers nothing', async () => {
      expect((await removedWith(async () => null)).mock.calls.map(([node]) => node.node_id)).toEqual(['sell/checkout']);
    });

    it('should tell nothing of a remove the graph refused', async () => {
      const refusal = 'sell/checkout is the only root of sell, which still holds sell/line';
      expect((await removedWith(answered({ failure: `AggregateRuleBroken: ${refusal}`, refusal }))).mock.calls).toEqual([]);
    });

    it('should tell nothing of a remove that failed', async () => {
      expect((await removedWith(async () => { throw new Error('graph.batch did not answer'); })).mock.calls).toEqual([]);
    });

    // From the review of card 087f5bcfa356 (card c2edf049b896): a refusal is written for the person, so the pane says it
    // once, as Not saved beside the edits; the failure pane is for what went wrong, and sends the chat a failure to fix.
    describe('by a remove the graph refuses, sent through graph.batch', () => {
      const refusal = 'sell/checkout is the only root of sell, which still holds sell/line';
      const refusedRemove = async () => {
        const said: string[] = [];
        const sending = new DrawnEdits(ExplorerTrees.NONE, (_trees, saving) => { if (saving.state === 'failed') said.push(`Not saved: ${saving.reason}`); });
        const confirmed = vi.spyOn(window, 'confirm').mockReturnValue(false);
        const told = vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
        const editing = { ...EDITING, sending, api: { post: answered({ failure: `AggregateRuleBroken: ${refusal}`, refusal }) as never } };
        render(<NodeGraphView node={nodeOf('Story', 'sell/checkout')} editing={editing} />);
        fireEvent.click(screen.getByTestId('node-remove'));
        fireEvent.click(screen.getByTestId('node-remove-yes'));
        await new Promise((settled) => setTimeout(settled, 0));
        const failuresTold = told.mock.calls.length;
        confirmed.mockRestore();
        told.mockRestore();
        return { said, failuresTold };
      };

      it('should say Not saved with why, once', async () => {
        expect((await refusedRemove()).said).toEqual([`Not saved: ${refusal}`]);
      });

      it('should send nothing to the failure pane', async () => {
        expect((await refusedRemove()).failuresTold).toEqual(0);
      });
    });
  });

  // Card 8b9213ee7496: the entry sent an increment's tools the thin slice it is written in, which they refuse.
  describe('that shows an increment, which the thin slice holds and its tools find by the story map', () => {
    it("should remove it by the story map's file", async () => {
      const posted = posts();
      const confirmed = vi.spyOn(window, 'confirm').mockReturnValue(false);
      render(<NodeGraphView node={incrementOf('first-sale')} editing={editingThatKeeps(posted)} />);
      fireEvent.click(screen.getByTestId('node-remove'));
      fireEvent.click(screen.getByTestId('node-remove-yes'));
      await new Promise((settled) => setTimeout(settled, 0));
      confirmed.mockRestore();
      expect(posted).toEqual([{ path: '/graph/batch', body: { edits: [{ tool: 'increment.remove', arguments: { file: MAP, read_path: 'first-sale' } }] } }]);
    });

    it("should move another increment before it by the story map's file", () => {
      const posted = posts();
      dropped(incrementOf('quantities'), incrementOf('first-sale'), editingThatKeeps(posted), 0.1);
      expect(posted).toEqual([batchOf(moveOf('increment', 'quantities', 'before', 'first-sale', MAP))]);
    });

    // Its whole view reads the increment (increment.show) before drawing its values, by the story map's file too.
    it("should be renamed in the Node Editor by the story map's file", async () => {
      const posted = posts();
      render(<NodeEditorView node={incrementOf('first-sale')} editing={editingThatKeeps(posted)} />);
      fireEvent.change(screen.getByLabelText('Rename'), { target: { value: 'First Gift' } });
      fireEvent.keyDown(screen.getByLabelText('Rename'), { key: 'Enter' });
      await new Promise((settled) => setTimeout(settled, 0));
      expect(posted).toEqual([
        { path: `/increment/${encodeURIComponent(MAP)}/first-sale/show`, body: {} },
        { path: '/graph/batch', body: { edits: [{ tool: 'increment.rename', arguments: { file: MAP, read_path: 'first-sale', name: 'First Gift' } }] } },
      ]);
    });
  });

  describe('that shows a step, whose client moves it before another', () => {
    it('should be dragged to move its step', () => {
      expect(nodeDragging(nodeOf('Given', 'sell/checkout/pay/given-a-cart'), EDITING)).toHaveProperty('draggable', true);
    });
  });

  describe('that shows an outline example, which keeps the place its table gives it', () => {
    it('should not be dragged', () => {
      expect(nodeDragging(nodeOf('Example', 'sell/checkout/pay/1'), EDITING)).not.toHaveProperty('draggable');
    });
  });

  describe('that shows a story another story is dropped on near its top edge', () => {
    it('should move the dropped story before it', () => {
      const posted = posts();
      dropped(nodeOf('Story', 'sell/fill-cart/change-quantity'), nodeOf('Story', 'sell/fill-cart/add-book'), editingThatKeeps(posted), 0.1);
      expect(posted).toEqual([batchOf(moveOf('story', 'sell/fill-cart/change-quantity', 'before', 'sell/fill-cart/add-book'))]);
    });
  });

  // The person, 2026-12-16: "drag epic one before epic 3 it drops there".
  describe('that shows the second of three epics, the first dropped near its bottom edge', () => {
    it('should move the first epic before the third, between the two', () => {
      const posted = posts();
      dropped(nodeOf('Epic', 'one'), nodeOf('Epic', 'two'), editingThatKeeps(posted), 0.9, { next: nodeOf('Epic', 'three') });
      expect(posted).toEqual([batchOf(moveOf('epic', 'one', 'before', 'three'))]);
    });

    it('should show a line under the entry while the epic is dragged over it', () => {
      expect(dragOver(nodeOf('Epic', 'one'), nodeOf('Epic', 'two'), EDITING, 0.9, { next: nodeOf('Epic', 'three') }).shown).toEqual(['after']);
    });
  });

  describe('that shows the third of three epics, the first dropped near its top edge', () => {
    it('should move the first epic before it', () => {
      const posted = posts();
      dropped(nodeOf('Epic', 'one'), nodeOf('Epic', 'three'), editingThatKeeps(posted), 0.1);
      expect(posted).toEqual([batchOf(moveOf('epic', 'one', 'before', 'three'))]);
    });

    it('should show a line over the entry while the epic is dragged over it', () => {
      const over = dragOver(nodeOf('Epic', 'one'), nodeOf('Epic', 'three'), EDITING, 0.1);
      expect([over.shown, over.takenOver]).toEqual([['before'], true]);
    });
  });

  describe('that shows an epic another epic is dropped in the middle of', () => {
    it('should move the dropped epic inside it', () => {
      const posted = posts();
      dropped(nodeOf('Epic', 'one'), nodeOf('Epic', 'three'), editingThatKeeps(posted), 0.5);
      expect(posted).toEqual([batchOf(moveOf('epic', 'one', 'under', 'three'))]);
    });

    it('should show a dashed border round the entry while the epic is dragged over it', () => {
      expect(dragOver(nodeOf('Epic', 'one'), nodeOf('Epic', 'three'), EDITING, 0.5).shown).toEqual(['inside']);
    });
  });

  // From the review of card 625e2e930783: the last epic sits under the Story Map area, which has no path to move under.
  describe('that shows the last epic, another epic dropped near its bottom edge', () => {
    it('should move the dropped epic to the end, after it', async () => {
      const posted = posts();
      dropped(nodeOf('Epic', 'one'), nodeOf('Epic', 'three'), editingThatKeeps(posted), 0.9, { parent: nodeOf('RootArea', '') });
      await new Promise((settled) => setTimeout(settled, 0));
      expect(posted).toEqual([batchOf(moveOf('epic', 'one', 'before', 'three'), moveOf('epic', 'three', 'before', 'one'))]);
    });

    it('should show a line under the entry while the epic is dragged over it', () => {
      expect(dragOver(nodeOf('Epic', 'one'), nodeOf('Epic', 'three'), EDITING, 0.9, { parent: nodeOf('RootArea', '') }).shown).toEqual(['after']);
    });

    // From the review of card 8a9da626cc14: the move to the end is two moves, and the second can fail on its own.
    describe('whose second move, of the last epic back before it, fails', () => {
      it('should say in the failure that the dropped epic stands before the last one, not after it', async () => {
        const failed = vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
        const secondFailed = { edits: [{ tool: 'epic.move_before', position: 4, failure: '', refusal: '', told: {}, made: [], changed: [] }, { tool: 'epic.move_before', position: 4, failure: 'NodeNotMovable: refused', refusal: '', told: {}, made: [], changed: [] }], failed: true };
        const refusing: NodeEditing = { ...EDITING, api: { post: async () => secondFailed as never } };
        dropped(nodeOf('Epic', 'one'), nodeOf('Epic', 'three'), refusing, 0.9, { parent: nodeOf('RootArea', '') });
        await new Promise((settled) => setTimeout(settled, 0));
        const failure = failed.mock.calls[0]?.[0] as Error | undefined;
        failed.mockRestore();
        expect(String(failure?.message)).toMatch(/^one was moved before three, but three could not then be moved before it, so one stands before three, not after it: .*refused/);
      });
    });
  });

  describe('that shows an area of the tree, which has no path', () => {
    it('should take no drop and show nothing', () => {
      const posted = posts();
      const over = dragOver(nodeOf('Epic', 'one'), nodeOf('Epic', ''), editingThatKeeps(posted), 0.5);
      expect([over.takenOver, over.shown.filter(Boolean), over.drop(), posted]).toEqual([false, [], false, []]);
    });
  });

  describe('that shows a drop whose drag carries no node of the tree, such as a file dragged in', () => {
    it('should take no drop', () => {
      const posted = posts();
      nodeDragging(nodeOf('Epic', 'one'), EDITING).onDragStart?.({ dataTransfer: { setData: () => undefined } } as unknown as DragEvent);
      const event = { dataTransfer: { types: ['Files'], getData: () => '' }, clientY: 110, currentTarget: { getBoundingClientRect: () => ({ top: 100, height: 20 }) }, preventDefault: () => undefined } as unknown as DragEvent;
      let taken = false;
      nodeDragging(nodeOf('Epic', 'three'), editingThatKeeps(posted)).onDrop?.({ ...event, preventDefault: () => { taken = true; } } as unknown as DragEvent);
      expect([taken, posted]).toEqual([false, []]);
    });
  });

  describe('that shows where a dragged epic would go, then the drag ends without a drop', () => {
    it('should show nothing once the drag ends', () => {
      const over = dragOver(nodeOf('Epic', 'one'), nodeOf('Epic', 'three'), EDITING, 0.1);
      nodeDragging(nodeOf('Epic', 'one'), EDITING).onDragEnd?.();
      expect(over.shown).toEqual(['before', null]);
    });
  });

  describe('that shows the last story of its sub-epic, another story dropped near its bottom edge', () => {
    it('should move the dropped story last under that sub-epic', () => {
      const posted = posts();
      dropped(nodeOf('Story', 'sell/fill-cart/change-quantity'), nodeOf('Story', 'sell/check-out/pay'), editingThatKeeps(posted), 0.9, { parent: nodeOf('SubEpic', 'sell/check-out') });
      expect(posted).toEqual([batchOf(moveOf('story', 'sell/fill-cart/change-quantity', 'under', 'sell/check-out'))]);
    });
  });

  describe('that shows an epic dropped near the bottom edge of the one before it', () => {
    it('should take no drop, since the epic is there already', () => {
      const posted = posts();
      expect(dropped(nodeOf('Epic', 'two'), nodeOf('Epic', 'one'), editingThatKeeps(posted), 0.9, { next: nodeOf('Epic', 'two') })).toBe(false);
      expect(posted).toEqual([]);
    });
  });

  describe('that shows a story under the epic dragged over it', () => {
    it('should take no drop, since an epic cannot go inside itself', () => {
      expect(dragOver(nodeOf('Epic', 'sell'), nodeOf('SubEpic', 'sell/fill-cart'), EDITING, 0.5).shown).toEqual([null]);
    });
  });

  describe('that shows a sub-epic a story is dropped on', () => {
    it('should move the story under it', () => {
      const posted: { path: string; body: Record<string, unknown> }[] = [];
      dropped(nodeOf('Story', 'sell/fill-cart/change-quantity'), nodeOf('SubEpic', 'sell/check-out'), editingThatKeeps(posted));
      expect(posted).toEqual([batchOf(moveOf('story', 'sell/fill-cart/change-quantity', 'under', 'sell/check-out'))]);
    });

    // Card dd2a52877138: the story kept its old path in the tree's entry and in the Node Editor, so its next edit, such as
    // a rename, named a path that was gone.
    describe('once the graph answers the story where it stands now', () => {
      const STORY = nodeOf('Story', 'sell/fill-cart/change-quantity');
      const NOW = { ...nodeOf('Story', 'sell/check-out/change-quantity'), node_id: 'stories:Story:change-quantity' };
      const ANSWER = { edits: [{ tool: 'story.move_under', position: 5, failure: '', refusal: '', told: {}, made: [], changed: [{ entry: entryOf(NOW), under: 'sell/check-out', after: '' }] }], failed: false };
      const droppedAnswered = async () => {
        const changed = vi.fn();
        let answeredDrawing: ((trees: ExplorerTrees) => ExplorerTrees) | undefined;
        const sending: NodeEditing['sending'] = { sent: async (_drawing, send, answered) => { const answer = await send(); answeredDrawing = answered?.(answer as never); return answer; } };
        dropped(STORY, nodeOf('SubEpic', 'sell/check-out'), { ...EDITING, api: { post: async () => ANSWER as never }, sending, changed });
        await new Promise((settled) => setTimeout(settled, 0));
        return { changed, answeredDrawing };
      };

      it('should tell the story changed, so the Node Editor and the chosen nodes take its new path', async () => {
        expect((await droppedAnswered()).changed.mock.calls).toEqual([['sell/fill-cart/change-quantity', NOW]]);
      });

      it('should draw the story as the graph answered it, under the sub-epic it was dropped on', async () => {
        const trees = new ExplorerTrees([entryOf(nodeOf('SubEpic', 'sell/fill-cart'), [entryOf(STORY)]), entryOf(nodeOf('SubEpic', 'sell/check-out'))]);
        const drawn = (await droppedAnswered()).answeredDrawing?.(trees);
        expect([drawn?.nodeOf('sell/fill-cart/change-quantity'), drawn?.nodeOf(NOW.node_id)?.path]).toEqual([null, 'sell/check-out/change-quantity']);
      });
    });
  });

  describe('that shows a story a scenario of another story is dropped on', () => {
    it('should move the scenario under it', () => {
      const posted: { path: string; body: Record<string, unknown> }[] = [];
      dropped(nodeOf('Scenario', 'sell/fill-cart/add-book/add-one-book'), nodeOf('Story', 'sell/fill-cart/change-quantity'), editingThatKeeps(posted));
      expect(posted).toEqual([batchOf(moveOf('scenario', 'sell/fill-cart/add-book/add-one-book', 'under', 'sell/fill-cart/change-quantity'))]);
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
