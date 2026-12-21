import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { ExplorerEntryData, NodeData } from '../../../../../graph/web/generated/graph';
import { DrawnEdits, EDIT_ANSWER_WAIT_MS, EditNotAnswered, PageSending, type Saving } from '@cdd/harness/graph/drawn-edits';
import { ExplorerTrees } from '@cdd/harness/graph/explorer-trees';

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

  // Card 38c7226e5cc5: no whole read comes after an edit any more, only reads of the entries it changed, so a branch
  // read begun before an edit answered and landing after it put the older entry back over the edit, and the drawings of
  // answered edits stayed kept until a whole read that never came.
  describe('with a branch read started before an edit answered, landing after it', () => {
    it('should keep the edit drawn over the older branch', async () => {
      const { drawn, epics } = editsOnTwoEpics();
      drawn.read(mapOf('sell', 'ship'), drawn.reading());
      const branch = drawn.reading();
      await drawn.sent((trees) => trees.withAdded('map', entry('gift'), null), async () => null);
      drawn.readInto(() => mapOf('sell', 'ship'), branch);
      expect(epics()).toEqual(['sell', 'ship', 'gift']);
    });

    it('should let the edit go once that branch read has landed', async () => {
      const { drawn } = editsOnTwoEpics();
      drawn.read(mapOf('sell', 'ship'), drawn.reading());
      const branch = drawn.reading();
      await drawn.sent((trees) => trees.withAdded('map', entry('gift'), null), async () => null);
      drawn.readInto(() => mapOf('sell', 'ship'), branch);
      expect(drawn.editsDrawn).toBe(0);
    });
  });

  describe('with a whole read started before an edit answered, landing after it', () => {
    it('should keep the edit drawn over the older read', async () => {
      const { drawn, epics } = editsOnTwoEpics();
      const whole = drawn.reading();
      await drawn.sent((trees) => trees.withAdded('map', entry('gift'), null), async () => null);
      drawn.read(mapOf('sell', 'ship'), whole);
      expect(epics()).toEqual(['sell', 'ship', 'gift']);
    });
  });

  describe('with an edit answered and a branch read started after it shown', () => {
    it('should let the edit go', async () => {
      const { drawn } = editsOnTwoEpics();
      drawn.read(mapOf('sell', 'ship'), drawn.reading());
      await drawn.sent((trees) => trees.withAdded('map', entry('gift'), null), async () => null);
      drawn.readInto(() => mapOf('sell', 'ship', 'gift'), drawn.reading());
      expect(drawn.editsDrawn).toBe(0);
    });
  });

  describe('with an edit answered and a whole read started after it shown', () => {
    it('should let the edit go', async () => {
      const { drawn } = editsOnTwoEpics();
      await drawn.sent((trees) => trees.withAdded('map', entry('gift'), null), async () => null);
      drawn.read(mapOf('sell', 'ship', 'gift'), drawn.reading());
      expect(drawn.editsDrawn).toBe(0);
    });
  });

  describe('with a branch read begun before an edit answered still out when a newer branch read shows the edit', () => {
    it('should keep the edit until the older branch read lands', async () => {
      const { drawn } = editsOnTwoEpics();
      drawn.read(mapOf('sell', 'ship'), drawn.reading());
      drawn.reading();
      await drawn.sent((trees) => trees.withAdded('map', entry('gift'), null), async () => null);
      drawn.readInto(() => mapOf('sell', 'ship', 'gift'), drawn.reading());
      expect(drawn.editsDrawn).toBe(1);
    });

    it('should still show the edit once the older branch read lands', async () => {
      const { drawn, epics } = editsOnTwoEpics();
      drawn.read(mapOf('sell', 'ship'), drawn.reading());
      const older = drawn.reading();
      await drawn.sent((trees) => trees.withAdded('map', entry('gift'), null), async () => null);
      drawn.readInto(() => mapOf('sell', 'ship', 'gift'), drawn.reading());
      drawn.readInto(() => mapOf('sell', 'ship'), older);
      expect(epics()).toEqual(['sell', 'ship', 'gift']);
    });
  });

  // Card 60dfd59f4774, from the review of card 38c7226e5cc5: a read that failed, or that its view dropped for a filter
  // changed while it was out, never landed, so every edit answered after it started stayed kept for good.
  describe('with a read begun before an edit answered that ends without landing', () => {
    it('should let the edit go', async () => {
      const { drawn } = editsOnTwoEpics();
      drawn.read(mapOf('sell', 'ship'), drawn.reading());
      const failed = drawn.reading();
      await drawn.sent((trees) => trees.withAdded('map', entry('gift'), null), async () => null);
      drawn.abandoned(failed);
      expect(drawn.editsDrawn).toBe(0);
    });

    it('should still show the edit', async () => {
      const { drawn, epics } = editsOnTwoEpics();
      drawn.read(mapOf('sell', 'ship'), drawn.reading());
      const failed = drawn.reading();
      await drawn.sent((trees) => trees.withAdded('map', entry('gift'), null), async () => null);
      drawn.abandoned(failed);
      expect(epics()).toEqual(['sell', 'ship', 'gift']);
    });

    it('should keep the edit while another read begun before its answer is still out', async () => {
      const { drawn } = editsOnTwoEpics();
      drawn.read(mapOf('sell', 'ship'), drawn.reading());
      const failed = drawn.reading();
      drawn.reading();
      await drawn.sent((trees) => trees.withAdded('map', entry('gift'), null), async () => null);
      drawn.abandoned(failed);
      expect(drawn.editsDrawn).toBe(1);
    });

    it('should change nothing once the read has landed', async () => {
      const { drawn, epics } = editsOnTwoEpics();
      const whole = drawn.reading();
      await drawn.sent((trees) => trees.withAdded('map', entry('gift'), null), async () => null);
      drawn.read(mapOf('sell', 'ship'), whole);
      drawn.abandoned(whole);
      expect(epics()).toEqual(['sell', 'ship', 'gift']);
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

  // Card 087f5bcfa356: a remove whose answer says why the node stays, such as a story test in a language the session
  // did not choose still holding the scenario, said only Saved, so the node stayed with no word why.
  describe('with edits whose answers say something beside Saved', () => {
    const said = (answer: string) => answer;

    it('should say Saved with what each answer said, once every edit answered', async () => {
      const { drawn, shown } = editsOnTwoEpics();
      const first = held<string>();
      void drawn.sent((trees) => trees.withRemoved('sell'), first.send, undefined, said);
      await drawn.sent((trees) => trees.withRemoved('ship'), async () => 'ship.ts still holds it', undefined, said);
      first.answer('sell.ts still holds it');
      await settled();
      expect(shown.saving).toEqual({ state: 'saved', note: 'ship.ts still holds it\nsell.ts still holds it' });
    });

    it('should say Saving alone while one is unanswered', async () => {
      const { drawn, shown } = editsOnTwoEpics();
      void drawn.sent((trees) => trees.withRemoved('sell'), held<string>().send, undefined, said);
      await drawn.sent((trees) => trees.withRemoved('ship'), async () => 'ship.ts still holds it', undefined, said);
      expect(shown.saving).toEqual({ state: 'saving' });
    });

    it('should say Saved alone for the next edit, whose answer says nothing', async () => {
      const { drawn, shown } = editsOnTwoEpics();
      await drawn.sent((trees) => trees.withRemoved('sell'), async () => 'sell.ts still holds it', undefined, said);
      await drawn.sent((trees) => trees.withRemoved('ship'), async () => '', undefined, said);
      expect(shown.saving).toEqual({ state: 'saved' });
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

// Card d0a4d2f67de2, 2026-12-19: the person's rename of a sub-epic in the Knowledge Graph said Saving for minutes, its
// graph.batch never answering, until the page was reloaded. An edit the server does not answer within its wait is told
// as a failure, never left saying Saving.
describe('Edits the server does not answer', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  function unanswered() {
    const { drawn, shown, epics } = editsOnTwoEpics();
    const failure = drawn.sent((trees) => trees.withRemoved('sell'), held<null>().send).catch((thrown: unknown) => thrown);
    return { shown, epics, failure };
  }

  it('should say Saving until the wait is over', async () => {
    const { shown } = unanswered();
    await vi.advanceTimersByTimeAsync(EDIT_ANSWER_WAIT_MS - 1);
    expect(shown.saving).toEqual({ state: 'saving' });
  });

  it('should fail, saying the edit was not saved, once the wait is over', async () => {
    const { failure } = unanswered();
    await vi.advanceTimersByTimeAsync(EDIT_ANSWER_WAIT_MS);
    const thrown = await failure;
    expect({ isNotAnswered: thrown instanceof EditNotAnswered, said: (thrown as Error).message }).toEqual({ isNotAnswered: true, said: `The cdd server did not answer the edit within ${EDIT_ANSWER_WAIT_MS / 1000} s, so it is not saved yet: the server may still make it once it is free, so read the node again before you edit it again.` });
  });

  it('should say Not saved in place of Saving', async () => {
    const { shown, failure } = unanswered();
    await vi.advanceTimersByTimeAsync(EDIT_ANSWER_WAIT_MS);
    await failure;
    expect(shown.saving.state).toEqual('failed');
  });

  it('should take the edit back off the trees', async () => {
    const { epics, failure } = unanswered();
    await vi.advanceTimersByTimeAsync(EDIT_ANSWER_WAIT_MS);
    await failure;
    expect(epics()).toEqual(['sell', 'ship']);
  });
});

// Card c64cc3923513: the Story UI kept a queue of its own, because the shared sending sent every edit at once, and an
// edit made on a node still being added has to go out after the add, under the path the add's answer gives it.
describe('Edits sent in order', () => {
  function editsInOrder() {
    const shown: { trees: ExplorerTrees; saving: Saving } = { trees: ExplorerTrees.NONE, saving: { state: 'idle' } };
    const drawn = new DrawnEdits(mapOf('sell', 'ship'), (trees, saving) => { shown.trees = trees; shown.saving = saving; }, (read) => read, 'in order');
    const epics = () => shown.trees.entries[0]?.children.map((each) => each.node.node_id) ?? [];
    return { drawn, epics };
  }

  describe('with an edit sent while the one before it is unanswered', () => {
    it('should draw the second edit at once', async () => {
      const { drawn, epics } = editsInOrder();
      void drawn.sent((trees) => trees.withRemoved('sell'), held<null>().send);
      void drawn.sent((trees) => trees.withRemoved('ship'), async () => null);
      await settled();
      expect(epics()).toEqual([]);
    });

    it('should send the second edit only once the first has answered', async () => {
      const { drawn } = editsInOrder();
      const first = held<null>();
      const sentSoFar: string[] = [];
      void drawn.sent((trees) => trees.withRemoved('sell'), () => { sentSoFar.push('sell'); return first.send(); });
      const second = drawn.sent((trees) => trees.withRemoved('ship'), async () => { sentSoFar.push('ship'); return null; });
      await settled();
      expect(sentSoFar).toEqual(['sell']);
      first.answer(null);
      await second;
      expect(sentSoFar).toEqual(['sell', 'ship']);
    });
  });

  describe('with the edit before it failing', () => {
    it('should still send the next edit', async () => {
      const { drawn, epics } = editsInOrder();
      const first = held<null>();
      const failed = drawn.sent((trees) => trees.withRemoved('sell'), first.send).catch(() => undefined);
      const second = drawn.sent((trees) => trees.withRemoved('ship'), async () => null);
      first.fail(new Error('refused'));
      await failed;
      await second;
      expect(epics()).toEqual(['sell']);
    });
  });
});

describe('Edits sent at once', () => {
  it('should send the second edit while the first is unanswered', async () => {
    const { drawn } = editsOnTwoEpics();
    const sentSoFar: string[] = [];
    void drawn.sent((trees) => trees.withRemoved('sell'), () => { sentSoFar.push('sell'); return held<null>().send(); });
    void drawn.sent((trees) => trees.withRemoved('ship'), async () => { sentSoFar.push('ship'); return null; });
    await settled();
    expect(sentSoFar).toEqual(['sell', 'ship']);
  });
});

// Fault 2 of the second judge of card 5257b958bc64: the Story UI kept the paths of the nodes saving itself, by the path
// each edit was made at, so a node renamed or moved while its edit saved no longer showed it saving. The page's sending
// keeps which nodes are saving, named through its record of places.
describe('the nodes a page has edits saving on', () => {
  const savingUnderRenamedEpic = () => {
    const page = new PageSending<string>();
    let answer: (value: string) => void = () => undefined;
    const saved = page.savingOn('sell-books/add-book', () => new Promise<string>((resolve) => { answer = resolve; }));
    page.places.movedTo('sell-books', { file: '.context/story-map.md', read_path: 'shop-books' });
    return { page, saved, answer: () => answer('saved') };
  };

  it('should say a node is saving at the path the graph names it by now', () => {
    expect(savingUnderRenamedEpic().page.isSaving('shop-books/add-book')).toBe(true);
  });

  it('should say it is saving no longer once its edit answers', async () => {
    const { page, saved, answer } = savingUnderRenamedEpic();
    answer();
    await saved;
    expect([page.isSaving('shop-books/add-book'), page.isSavingAny]).toEqual([false, false]);
  });
});

// Fault 4 of the second judge of card 5257b958bc64: a view made in a render that never mounts stayed joined to its page
// for the page's life. A view joins the page it is given when it is put on the page (joined), and leaves when taken off.
describe('a view made on a page and never put on it', () => {
  it('should draw none of the edits the page sends', async () => {
    const page = new PageSending<string>();
    const drawings: string[] = [];
    new DrawnEdits<string>('read', (shown) => drawings.push(shown), undefined, page);
    await page.drawnAndSent(() => 'drawn', async () => null);
    expect(drawings).toEqual([]);
  });
});
