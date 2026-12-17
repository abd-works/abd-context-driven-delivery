import { describe, expect, it } from 'vitest';
import type { ExplorerEntryData } from '@cdd/harness/graph/graph';
import type { ChangedNodeData, GraphChangesData, SessionClientGenerated } from '@cdd/space/session/session';
import { ExplorerTrees } from '../../shared/graph/explorer-trees';
import { GraphChangesFollowed, entriesToReadAgain, type ChangesShown } from './graph-changes';

// An entry of the stories practice at path, as the explorer sends it, with the entries below it.
function entry(path: string, children: ExplorerEntryData[] = [], edge: ExplorerEntryData['edge'] = null): ExplorerEntryData {
  const name = path.split('/').pop() || 'stories';
  return { node: { node_id: `id:${path}`, name, type: 'Node', type_label: 'Node', source: null, practice: 'stories', path, file_named_by_tools: '' }, label: name, children, rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], is_unread: false, has_unread_links: false, unread_files_naming_it: null, files_changed_since_check: 0, edge, children_left_out: 0, creations: [], violation_total: 0 };
}

// The stories tree: the epic sell-books, its sub-epic fill-cart with the story add-book holding the scenario add-one, and
// the sub-epic check-out, which a relationship also shows under add-book.
const TREES = new ExplorerTrees([
  entry('', [
    entry('sell-books', [
      entry('sell-books/fill-cart', [entry('sell-books/fill-cart/add-book', [entry('sell-books/fill-cart/add-book/add-one'), entry('sell-books/check-out', [], { kind: 'uses', display: 'relationship', parent: '', child: '', facts: {} })])]),
      entry('sell-books/check-out'),
    ]),
  ]),
]);

function changed(path: string, path_after: string | null, practice = 'stories'): ChangedNodeData {
  return { practice, path, path_after };
}

describe('the entries an edit of the graph has read again', () => {
  it('should read the entry above a node removed', () => {
    expect(entriesToReadAgain(TREES, [changed('sell-books/fill-cart/add-book/add-one', null)])).toEqual(['id:sell-books/fill-cart/add-book']);
  });

  it('should read the entry of a node edited where it stands, which may hold a new child', () => {
    expect(entriesToReadAgain(TREES, [changed('sell-books/fill-cart', 'sell-books/fill-cart')])).toEqual(['id:sell-books/fill-cart']);
  });

  it('should read the entries above a node moved, where it was and where it is now', () => {
    expect(entriesToReadAgain(TREES, [changed('sell-books/fill-cart/add-book', 'sell-books/check-out/add-book')])).toEqual(['id:sell-books/fill-cart', 'id:sell-books/check-out']);
  });

  it('should read none for a node the trees do not show', () => {
    expect(entriesToReadAgain(TREES, [changed('return-books/refund', null)])).toEqual([]);
  });

  it('should read none for a node of another practice at the same path', () => {
    expect(entriesToReadAgain(TREES, [changed('sell-books/fill-cart/add-book/add-one', null, 'ux')])).toEqual([]);
  });

  // The person, 2026-12-17: "why does KG keep refreshing": a node at the top of a practice read the whole trees again,
  // closing every open entry, where the practice's root shows it (card ad6c6621f2ec).
  it("should read the root of its practice for a node at the top of a practice", () => {
    expect(entriesToReadAgain(TREES, [changed('sell-books', null)])).toEqual(['id:']);
  });

  it('should read none for a node at the top of a practice the trees do not show', () => {
    expect(entriesToReadAgain(TREES, [changed('checkout', null, 'ux')])).toEqual([]);
  });
});

// A session whose graph_changes_after answers each answer given in turn, then holds the call open.
function sessionAnswering(answers: GraphChangesData[], asked: number[]): SessionClientGenerated {
  return {
    graphChangesAfter: async (position: number) => {
      asked.push(position);
      return answers.shift() ?? new Promise<never>(() => undefined);
    },
  } as unknown as SessionClientGenerated;
}

// The pane, recording what it was told.
function shownRecorded(told: string[]): ChangesShown {
  return {
    changedAt: async (nodes) => void told.push(nodes.map((node) => node.path).join(',')),
    showAgain: async () => void told.push('whole'),
  };
}

async function settled(): Promise<void> {
  for (let turn = 0; turn < 5; turn += 1) await Promise.resolve();
}

describe('a Knowledge Graph following the edits of its session\'s graph', () => {
  it('should ask where the change log stands, then wait past it', async () => {
    const asked: number[] = [];
    const followed = new GraphChangesFollowed(sessionAnswering([{ position: 7, changed: [] }], asked), () => shownRecorded([]));
    void followed.follow();
    await settled();
    followed.stop();
    expect(asked).toEqual([-1, 7]);
  });

  it('should tell the pane each node an edit past that position changed', async () => {
    const told: string[] = [];
    const followed = new GraphChangesFollowed(sessionAnswering([{ position: 7, changed: [] }, { position: 8, changed: [changed('sell-books/fill-cart/add-book/add-one', null)] }], []), () => shownRecorded(told));
    void followed.follow();
    await settled();
    followed.stop();
    expect(told).toEqual(['sell-books/fill-cart/add-book/add-one']);
  });

  it('should read the whole trees once the log no longer holds the edits past that position', async () => {
    const told: string[] = [];
    const followed = new GraphChangesFollowed(sessionAnswering([{ position: 7, changed: [] }, { position: 9, changed: [] }], []), () => shownRecorded(told));
    void followed.follow();
    await settled();
    followed.stop();
    expect(told).toEqual(['whole']);
  });
});
