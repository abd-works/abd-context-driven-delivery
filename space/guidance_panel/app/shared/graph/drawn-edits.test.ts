import { describe, expect, it } from 'vitest';
import type { ExplorerEntryData, NodeData } from '@cdd/harness/graph/graph';
import { DrawnEdits, type Saving } from './drawn-edits';
import { ExplorerTrees } from './explorer-trees';

// Card a3baa9fdbf12, from the review of card 283f5dc7c4af: every edit sent reads the trees again, and a read takes
// seconds on a real graph, so reads answer out of order and edits answer while others still wait.

function entry(id: string, children: ExplorerEntryData[] = []): ExplorerEntryData {
  const node = { node_id: id, name: id, type: 'Epic', type_label: 'Epic', practice: 'stories', source: null, path: id, file_named_by_tools: '' } as NodeData;
  return { node, label: id, children, rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], edge: null, children_left_out: 0 } as unknown as ExplorerEntryData;
}

// The Story Map area holding the epics named, in order, as a read of the graph answers it.
function mapOf(...epics: string[]): ExplorerTrees {
  return new ExplorerTrees([entry('map', epics.map((each) => entry(each)))]);
}

// Edits drawn on a map of two epics, keeping what the pane is told to show each time.
function editsOnTwoEpics() {
  const shown: { trees: ExplorerTrees; saving: Saving } = { trees: ExplorerTrees.NONE, saving: { state: 'idle' } };
  const drawn = new DrawnEdits(mapOf('sell', 'ship'), (trees, saving) => { shown.trees = trees; shown.saving = saving; });
  const epics = () => shown.trees.entries[0]?.children.map((each) => each.node.node_id) ?? [];
  return { drawn, shown, epics };
}

// A send the test answers, or fails, when it chooses.
function held<T>() {
  let answer: (value: T) => void = () => undefined;
  let fail: (reason: Error) => void = () => undefined;
  const sent = new Promise<T>((resolve, reject) => { answer = resolve; fail = reject; });
  return { send: () => sent, answer, fail };
}

const settled = () => new Promise((done) => setTimeout(done));

describe('Edits drawn on the Knowledge Graph trees', () => {
  describe('with a read started before an edit answered, finishing after a read started once it had', () => {
    it('should keep the newer read shown, the epic added on it', async () => {
      const { drawn, epics } = editsOnTwoEpics();
      const older = drawn.reading();
      await drawn.sent((trees) => trees.withAdded('map', entry('gift'), null), async () => null);
      const newer = drawn.reading();
      drawn.read(mapOf('sell', 'ship', 'gift'), newer);
      drawn.read(mapOf('sell', 'ship'), older);
      expect(epics()).toEqual(['sell', 'ship', 'gift']);
    });
  });

  // Card bb0bf9742c04: a branch read is numbered as a whole read is, so one that started before the read shown now
  // never puts its older children over the node an answered edit added.
  describe('with a branch read started before the read shown now, answering after it', () => {
    it('should keep the epic the newer read shows', async () => {
      const { drawn, epics } = editsOnTwoEpics();
      const branch = drawn.reading();
      await drawn.sent((trees) => trees.withAdded('map', entry('gift'), null), async () => null);
      drawn.read(mapOf('sell', 'ship', 'gift'), drawn.reading());
      drawn.readInto(() => mapOf('sell', 'ship'), branch);
      expect(epics()).toEqual(['sell', 'ship', 'gift']);
    });
  });

  describe('with a branch read started after the read shown now', () => {
    it('should draw the branch it read', async () => {
      const { drawn, epics } = editsOnTwoEpics();
      drawn.read(mapOf('sell', 'ship'), drawn.reading());
      const branch = drawn.reading();
      drawn.readInto(() => mapOf('ship', 'sell'), branch);
      expect(epics()).toEqual(['ship', 'sell']);
    });
  });

  describe('with two edits sent quickly, the second answering first', () => {
    it('should draw both until a read shows them', async () => {
      const { drawn, epics } = editsOnTwoEpics();
      const first = held<null>();
      const second = held<null>();
      void drawn.sent((trees) => trees.withAdded('map', entry('gift'), null), first.send);
      void drawn.sent((trees) => trees.withMoved('ship', { before: 'sell' }), second.send);
      second.answer(null);
      await settled();
      drawn.read(mapOf('ship', 'sell'), drawn.reading());
      expect(epics()).toEqual(['ship', 'sell', 'gift']);
    });

    it('should say Saving until the first answers too', async () => {
      const { drawn, shown } = editsOnTwoEpics();
      const first = held<null>();
      void drawn.sent((trees) => trees.withAdded('map', entry('gift'), null), first.send);
      await drawn.sent((trees) => trees.withMoved('ship', { before: 'sell' }), async () => null);
      expect(shown.saving).toEqual({ state: 'saving' });
    });
  });

  describe('with an edit that fails while another is saving', () => {
    async function failedBeside() {
      const edits = editsOnTwoEpics();
      const other = held<null>();
      void edits.drawn.sent((trees) => trees.withAdded('map', entry('gift'), null), other.send);
      await edits.drawn.sent((trees) => trees.withRenamed('sell', 'Sell Books'), async () => { throw new Error('refused'); }).catch(() => undefined);
      other.answer(null);
      await settled();
      return edits;
    }

    it('should still say Not saved once the other answers', async () => {
      const { shown } = await failedBeside();
      expect(shown.saving).toEqual({ state: 'failed', reason: 'refused' });
    });

    it('should say Saving again once the next edit is sent', async () => {
      const { drawn, shown } = await failedBeside();
      void drawn.sent((trees) => trees, held<null>().send);
      expect(shown.saving).toEqual({ state: 'saving' });
    });
  });

  describe('with a remove that fails', () => {
    it('should show the epic again where it was', async () => {
      const { drawn, epics } = editsOnTwoEpics();
      await drawn.sent((trees) => trees.withRemoved('sell'), async () => { throw new Error('refused'); }).catch(() => undefined);
      expect(epics()).toEqual(['sell', 'ship']);
    });
  });

  describe('with a move that fails', () => {
    it('should show the epic again where it was', async () => {
      const { drawn, epics } = editsOnTwoEpics();
      await drawn.sent((trees) => trees.withMoved('ship', { before: 'sell' }), async () => { throw new Error('refused'); }).catch(() => undefined);
      expect(epics()).toEqual(['sell', 'ship']);
    });
  });
});
