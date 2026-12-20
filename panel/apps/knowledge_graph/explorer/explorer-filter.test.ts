import { afterEach, describe, expect, it, vi } from 'vitest';
import type { ExplorerEntryData } from '../../../../harness/graph/web/generated/graph';
import type { ChangedNodeData, SessionClientGenerated } from '../../../../space/session/web/generated/session';
import { ExplorerTrees, TreesKept, carryFirstIds } from '@cdd/harness/graph/explorer-trees';
import { DrawnEdits } from '@cdd/harness/graph/drawn-edits';
import { NodeTree } from '@cdd/harness/graph/node-tree';
import { OpenNodesShown } from '@cdd/harness/graph/open-nodes';
import { failures } from '@guidance-panel/shared/page-failures';
import { sync } from '../graph/graph-page';
import { ExplorerFilter, knowledgeGraphOpenNodes } from './explorer-filter';
import { TreeReadsShown } from '@cdd/harness/graph/tree-read-shown';

// An entry of the stories practice at path, as the explorer sends it, with the entries below it.
function entry(path: string, children: ExplorerEntryData[] = []): ExplorerEntryData {
  const name = path.split('/').pop() || 'stories';
  return { node: { node_id: `id:${path}`, name, type: 'Node', type_label: 'Node', removal_question: '', source: null, practice: 'stories', path, file_named_by_tools: '' }, label: name, children, rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], is_unread: false, has_unread_links: false, unread_files_naming_it: null, files_changed_since_check: 0, edge: null, children_left_out: 0, creations: [], violation_total: 0, files: [], format_groups: [], below: null };
}

// The stories tree: the epic sell-books with the story add-book holding the scenario add-one.
const TREES = new ExplorerTrees([entry('', [entry('sell-books', [entry('sell-books/add-book', [entry('sell-books/add-book/add-one')])])])]);

const REMOVED: ChangedNodeData[] = [{ practice: 'stories', path: 'sell-books/add-book/add-one', path_after: null, files: [] }];

// What the trees on the page were read for: the session's answer with no pattern laid; and what the guidance panel
// chose, sell-books's stories.
const SHOWN = { answeredFor: '' };
const CHOSEN = { stories: ['sell-books'] };

// The pane's filter over trees, whose session reads each branch with read, and the whole trees with readTrees; drawn
// keeps the edits drawn on them. shown is what the trees on the page were read with, null while no read has answered,
// and chosen what the guidance panel has chosen, null when nothing is.
function filterReading(read: (nodeId: string) => Promise<ExplorerEntryData | null>, drawn = new DrawnEdits(TREES, () => undefined, carryFirstIds), readTrees: () => Promise<unknown> = async () => null, trees = TREES, { shown = SHOWN as typeof SHOWN | null, chosen = CHOSEN as Record<string, string[]> | null, practices = [] as string[] | null } = {}): ExplorerFilter {
  const session = { graphBranch: read, graphTrees: readTrees } as unknown as SessionClientGenerated;
  const treesNow = { current: trees };
  const kept = new TreesKept();
  kept.practicesShown(practices === null ? null : practices.join(','));
  const tree = new NodeTree<ChangedNodeData>(drawn, () => treesNow.current, () => session, (reason, doing) => failures.fail(reason, doing), "the Graph app's tree", shown);
  const filter = new ExplorerFilter({
    saving: [{ state: 'idle' }, () => undefined],
    tree,
    panelFilter: { current: JSON.stringify(chosen) },
    source: { current: { session, paths: ['.context/story-map.md'] } },
    patternsOn: { current: '' },
    rulesCounted: { current: '' },
    kept,
    openNodes: new OpenNodesShown('knowledge-graph', () => tree, () => session, (reason, doing) => failures.fail(reason, doing)),
    reads: new TreeReadsShown({ begin: () => undefined, say: () => undefined, end: () => undefined, failed: () => undefined }, () => ({ isChosen: chosen !== null })),
  });
  // The pane shown, joined to its tree as useExplorerFilter joins it.
  tree.joinedBy({ wanted: () => filter.wanted, readsWhole: (reading) => filter.reads.shown(reading), failed: (reason, doing) => failures.fail(reason, doing) });
  return filter;
}

describe('a Knowledge Graph reading again the entries an edit of the graph changed', () => {
  afterEach(() => vi.restoreAllMocks());

  // Card 3f0cc373d03d: a branch read that failed was told on every change, so a server that kept failing sent the person
  // and the chat one failure for each edit any chat made.
  it('should tell a branch read that keeps failing once for the run of failures', async () => {
    const told = vi.spyOn(failures, 'fail').mockImplementation(() => undefined);
    const filter = filterReading(async () => { throw new Error('The server answered 500 to /session/graph_branch.'); });
    await filter.tree.changedAt(REMOVED);
    await filter.tree.changedAt(REMOVED);
    expect(told).toHaveBeenCalledTimes(1);
  });

  it('should tell a failure again once a branch read between answered', async () => {
    const told = vi.spyOn(failures, 'fail').mockImplementation(() => undefined);
    const answers = [Promise.reject(new Error('The server answered 500.')), Promise.resolve(entry('sell-books/add-book')), Promise.reject(new Error('The server answered 500.'))];
    answers[0].catch(() => undefined);
    answers[2].catch(() => undefined);
    const filter = filterReading(() => answers.shift()!);
    for (let change = 0; change < 3; change += 1) await filter.tree.changedAt(REMOVED);
    expect(told).toHaveBeenCalledTimes(2);
  });

  // From the review of card 3f0cc373d03d: one flag for every entry hid a second entry's failure behind the first's, and
  // another entry's read answering told the first entry's run of failures again.
  describe('with two entries edited where they stand', () => {
    const editedAt = (path: string): ChangedNodeData => ({ practice: 'stories', path, path_after: path, files: [] });
    const EPIC = editedAt('sell-books');
    const STORY = editedAt('sell-books/add-book');

    it("should tell each entry's run of failing reads once", async () => {
      const told = vi.spyOn(failures, 'fail').mockImplementation(() => undefined);
      const filter = filterReading(async () => { throw new Error('The server answered 500 to /session/graph_branch.'); });
      await filter.tree.changedAt([EPIC, STORY]);
      await filter.tree.changedAt([EPIC, STORY]);
      expect(told.mock.calls.map(([, what]) => what)).toEqual([
        "Reading id:sell-books again in the Graph app's tree after an edit of the graph",
        "Reading id:sell-books/add-book again in the Graph app's tree after an edit of the graph",
      ]);
    });

    it("should keep one entry's run of failures told once while the other entry's read answers between", async () => {
      const told = vi.spyOn(failures, 'fail').mockImplementation(() => undefined);
      const filter = filterReading(async (nodeId: string) => {
        if (nodeId === 'id:sell-books') throw new Error('The server answered 500.');
        return entry('sell-books/add-book');
      });
      for (const changed of [EPIC, STORY, EPIC]) await filter.tree.changedAt([changed]);
      expect(told).toHaveBeenCalledTimes(1);
    });
  });
});

// The person, 2026-12-17: "why does KG keep refreshing": an entry an edit changed that the graph no longer held, such as
// one a chat removed or moved meanwhile, had the whole trees read again, closing every open entry (card ad6c6621f2ec).
describe('a Knowledge Graph reading again an entry the graph no longer holds', () => {
  const STORY_EDITED: ChangedNodeData[] = [{ practice: 'stories', path: 'sell-books/add-book', path_after: 'sell-books/add-book', files: [] }];

  it('should read the entry above it again, and not the whole trees', async () => {
    const asked: string[] = [];
    let treesRead = 0;
    const filter = filterReading(async (nodeId) => {
      asked.push(nodeId);
      return nodeId === 'id:sell-books' ? entry('sell-books') : null;
    }, undefined, async () => { treesRead += 1; return null; });
    await filter.tree.changedAt(STORY_EDITED);
    expect([asked, treesRead]).toEqual([['id:sell-books/add-book', 'id:sell-books'], 0]);
  });

  it('should read the whole trees once the graph holds no entry above it either', async () => {
    let treesRead = 0;
    const filter = filterReading(async () => null, undefined, async () => { treesRead += 1; return null; });
    await filter.tree.changedAt(STORY_EDITED);
    expect(treesRead).toBe(1);
  });
});

// From the review of card ad6c6621f2ec: two entries a chat removed walked up to the entry above them each, and read it
// twice at once.
describe('a Knowledge Graph reading again two entries the graph no longer holds', () => {
  const SIBLINGS = new ExplorerTrees([entry('', [entry('fill-cart', [entry('fill-cart/add-book'), entry('fill-cart/change-quantity')])])]);
  const BOTH_EDITED: ChangedNodeData[] = ['fill-cart/add-book', 'fill-cart/change-quantity'].map((path) => ({ practice: 'stories', path, path_after: path, files: [] }));

  it('should read the entry above them once', async () => {
    const asked: string[] = [];
    const filter = filterReading(async (nodeId) => {
      asked.push(nodeId);
      return nodeId === 'id:fill-cart' ? entry('fill-cart') : null;
    }, undefined, undefined, SIBLINGS);
    await filter.tree.changedAt(BOTH_EDITED);
    expect(asked.filter((nodeId) => nodeId === 'id:fill-cart')).toHaveLength(1);
  });
});

// From the review of card ad6c6621f2ec: a change log that went back, or named no node, had the whole trees read again,
// closing every open entry.
describe('a Knowledge Graph whose change log cannot say which nodes changed', () => {
  it("should read each practice's root again, and not the whole trees", async () => {
    const asked: string[] = [];
    let treesRead = 0;
    const filter = filterReading(async (nodeId) => { asked.push(nodeId); return entry(''); }, undefined, async () => { treesRead += 1; return null; });
    await filter.tree.rootsChanged();
    expect([asked, treesRead]).toEqual([['id:'], 0]);
  });
});

// Card 99925a1a339f: an edit made while the read the pane opened with was still out read no entry, since none was shown,
// so the pane showed what that read answered, begun before the edit ('A read answered after a newer one never shows its
// trees', Render Practice Graph In Practice Explorer).
describe('a Knowledge Graph whose first read has not answered yet', () => {
  it('should read the whole trees again for a change log that cannot say which nodes changed', async () => {
    let treesRead = 0;
    const filter = filterReading(async () => null, undefined, async () => { treesRead += 1; return null; }, ExplorerTrees.NONE, { shown: null });
    await filter.tree.rootsChanged();
    expect(treesRead).toBe(1);
  });

  it('should read the whole trees again for an edit it names', async () => {
    let treesRead = 0;
    const filter = filterReading(async () => null, undefined, async () => { treesRead += 1; return null; }, ExplorerTrees.NONE, { shown: null });
    await filter.tree.changedAt(REMOVED);
    expect(treesRead).toBe(1);
  });
});

// Card 7c6ffce8fefd: a read that answered no tree, as for a chosen stage with nothing in it, left the pane with no entry,
// so every edit any chat made read the whole trees again, 10 to 18 s on this repository's graph ('An edit while the pane
// shows no node of the choice asks for no trees again', Render Practice Graph In Practice Explorer).
describe('a Knowledge Graph whose read answered no tree', () => {
  it('should read no trees whole again for an edit it names', async () => {
    let treesRead = 0;
    const filter = filterReading(async () => null, undefined, async () => { treesRead += 1; return null; }, ExplorerTrees.NONE);
    await filter.tree.changedAt(REMOVED);
    expect(treesRead).toBe(0);
  });

  it('should read no trees whole again for a change log that cannot say which nodes changed', async () => {
    let treesRead = 0;
    const filter = filterReading(async () => null, undefined, async () => { treesRead += 1; return null; }, ExplorerTrees.NONE);
    await filter.tree.rootsChanged();
    expect(treesRead).toBe(0);
  });
});

describe('a Knowledge Graph with nothing chosen in the guidance panel', () => {
  it('should read no trees for an edit', async () => {
    let treesRead = 0;
    const filter = filterReading(async () => null, undefined, async () => { treesRead += 1; return null; }, ExplorerTrees.NONE, { shown: null, chosen: null });
    await filter.tree.changedAt(REMOVED);
    expect(treesRead).toBe(0);
  });

  // Walk of Show Only Chosen Stages And Fidelities In Every Open UI, 2026-12-19: Changes chosen with no node in the
  // changed files drew the trees read before beside "Nothing is in the chosen stages, practices and formats."
  it('should draw no tree, though it keeps the trees read before for when something is chosen again', () => {
    const filter = filterReading(async () => null, undefined, undefined, TREES, { chosen: null, practices: ['stories'] });
    expect(filter.shownTrees.entries).toEqual([]);
  });
});

// From the review of card ad6c6621f2ec: a read again that failed was taken as read, so the entry kept what it showed
// before the edit until some later edit named it.
describe('a Knowledge Graph whose read again of an entry fails', () => {
  afterEach(() => vi.restoreAllMocks());
  const STORY_EDITED: ChangedNodeData[] = [{ practice: 'stories', path: 'sell-books/add-book', path_after: 'sell-books/add-book', files: [] }];
  const EPIC_EDITED: ChangedNodeData[] = [{ practice: 'stories', path: 'sell-books', path_after: 'sell-books', files: [] }];

  it('should read the entry again at the next edit, though that edit does not name it', async () => {
    vi.spyOn(failures, 'fail').mockImplementation(() => undefined);
    const asked: string[] = [];
    let failing = true;
    const filter = filterReading(async (nodeId) => {
      asked.push(nodeId);
      if (failing) throw new Error('The server answered 500 to /session/graph_branch.');
      return entry(nodeId.slice('id:'.length));
    });
    await filter.tree.changedAt(STORY_EDITED);
    failing = false;
    await filter.tree.changedAt(EPIC_EDITED);
    expect(asked).toEqual(['id:sell-books/add-book', 'id:sell-books', 'id:sell-books/add-book']);
  });

  it('should not read the whole trees for it', async () => {
    vi.spyOn(failures, 'fail').mockImplementation(() => undefined);
    let treesRead = 0;
    const filter = filterReading(async () => { throw new Error('The server answered 500.'); }, undefined, async () => { treesRead += 1; return null; });
    await filter.tree.changedAt(STORY_EDITED);
    expect(treesRead).toBe(0);
  });

  it('should not read it again at a later edit once its read answered', async () => {
    vi.spyOn(failures, 'fail').mockImplementation(() => undefined);
    const asked: string[] = [];
    const answers = [Promise.reject(new Error('The server answered 500.')), Promise.resolve(entry('sell-books/add-book'))];
    answers[0].catch(() => undefined);
    const filter = filterReading((nodeId) => { asked.push(nodeId); return answers.shift() ?? Promise.resolve(entry('sell-books')); });
    await filter.tree.changedAt(STORY_EDITED);
    await filter.tree.changedAt(STORY_EDITED);
    await filter.tree.changedAt(EPIC_EDITED);
    expect(asked).toEqual(['id:sell-books/add-book', 'id:sell-books/add-book', 'id:sell-books']);
  });
});

// Card dd2a52877138: every edit read the whole trees again once it answered, 10-18 s on this repository's graph, though
// its answer says where the node stands now and the call that follows the session's edits reads the entries it changed.
describe('a Knowledge Graph an edit is sent through', () => {
  it('should not read the trees again once the edit answers', async () => {
    const graphTrees = vi.fn(async () => null);
    const filter = filterReading(async () => null);
    (filter as unknown as { state: { source: { current: { session: unknown } } } }).state.source.current.session = { graphTrees, graphBranch: async () => null };
    await filter.sending.sent((trees) => trees.withRenamed('id:sell-books', 'Sell Books Online'), async () => ({ edits: [] }));
    await new Promise((settled) => setTimeout(settled, 0));
    expect(graphTrees).not.toHaveBeenCalled();
  });
});

// A read the test answers, or fails, when it chooses.
function held<T>() {
  let answer: (value: T) => void = () => undefined;
  let fail: (reason: Error) => void = () => undefined;
  const asked = new Promise<T>((resolve, reject) => { answer = resolve; fail = reject; });
  return { asked, answer, fail };
}

const RENAMED = (trees: ExplorerTrees) => trees.withRenamed('id:sell-books', 'Sell Books Online');

// Card 60dfd59f4774, from the review of card 38c7226e5cc5: a read of the trees that failed, answered nothing, or was
// dropped for a filter changed while it was out never landed, so each edit answered after it started stayed kept for good
// and was drawn again on every later read.
describe('a Knowledge Graph whose read begun before an edit answered ends without landing', () => {
  afterEach(() => vi.restoreAllMocks());

  it('should let the edit go once a branch read fails', async () => {
    vi.spyOn(failures, 'fail').mockImplementation(() => undefined);
    const drawn = new DrawnEdits(TREES, () => undefined, carryFirstIds);
    const branch = held<ExplorerEntryData | null>();
    const filter = filterReading(() => branch.asked, drawn);
    const opened = filter.tree.openBranch('id:sell-books');
    await filter.sending.sent(RENAMED, async () => null);
    branch.fail(new Error('The server answered 500 to /session/graph_branch.'));
    await opened;
    expect(drawn.editsDrawn).toBe(0);
  });

  it('should let the edit go once a branch read answers that the graph no longer holds the node', async () => {
    const drawn = new DrawnEdits(TREES, () => undefined, carryFirstIds);
    const branch = held<ExplorerEntryData | null>();
    const filter = filterReading(() => branch.asked, drawn);
    const opened = filter.tree.openBranch('id:sell-books');
    await filter.sending.sent(RENAMED, async () => null);
    branch.answer(null);
    await opened;
    expect(drawn.editsDrawn).toBe(0);
  });

  it('should let the edit go once a read of the trees fails', async () => {
    const drawn = new DrawnEdits(TREES, () => undefined, carryFirstIds);
    const trees = held<unknown>();
    const filter = filterReading(async () => null, drawn, () => trees.asked);
    const shown = filter.tree.readWanted();
    shown.catch(() => undefined);
    await filter.sending.sent(RENAMED, async () => null);
    trees.fail(new Error('The server answered 500 to /session/graph_trees.'));
    await expect(shown).rejects.toThrow('500');
    expect(drawn.editsDrawn).toBe(0);
  });

  // The read made again for the new filter lands, and no read older than the one shown holds an edit, so this one lets
  // the edit go already; kept so a change to how show() reads again does not bring the leak back.
  it('should let the edit go once a read of the trees is dropped for a filter changed while it was out', async () => {
    const drawn = new DrawnEdits(TREES, () => undefined, carryFirstIds);
    const reads = [held<unknown>(), held<unknown>()];
    const asked = [...reads];
    const filter = filterReading(async () => null, drawn, () => asked.shift()!.asked);
    const shown = filter.tree.readWanted();
    await filter.sending.sent(RENAMED, async () => null);
    (filter as unknown as { state: { patternsOn: { current: string } } }).state.patternsOn.current = 'cdd_architecture';
    reads[0].answer({ trees: [] });
    await new Promise((settled) => setTimeout(settled, 0));
    reads[1].answer({ trees: [] });
    await shown;
    expect(drawn.editsDrawn).toBe(0);
  });
});

// Card d43554867841, from the review of card 60dfd59f4774: the paths of that fix no example held. Each read again of an
// entry an edit changed, and each read of the trees made again for a filter changed while one was out, ends without
// landing when it fails, answers that the graph no longer holds the node, or answers after the trees were read with
// another filter; each example fails with its finally taken out of ExplorerFilter.
describe('a Knowledge Graph whose read again of an entry, begun before an edit answered, ends without landing', () => {
  afterEach(() => vi.restoreAllMocks());
  const EDITED: ChangedNodeData[] = [{ practice: 'stories', path: 'sell-books', path_after: 'sell-books', files: [] }];
  const settled = () => new Promise((done) => setTimeout(done, 0));

  it('should let the edit go once the entry read again fails', async () => {
    vi.spyOn(failures, 'fail').mockImplementation(() => undefined);
    const drawn = new DrawnEdits(TREES, () => undefined, carryFirstIds);
    const branch = held<ExplorerEntryData | null>();
    const changed = filterReading(() => branch.asked, drawn);
    const readAgain = changed.tree.changedAt(EDITED);
    await changed.sending.sent(RENAMED, async () => null);
    branch.fail(new Error('The server answered 500 to /session/graph_branch.'));
    await readAgain;
    expect(drawn.editsDrawn).toBe(0);
  });

  // The whole read that follows starts after the edit answered and is held out, so only the read again's own end lets
  // the edit go.
  it('should let the edit go once the entry read again answers that the graph no longer holds the node', async () => {
    const drawn = new DrawnEdits(TREES, () => undefined, carryFirstIds);
    const branch = held<ExplorerEntryData | null>();
    const changed = filterReading(() => branch.asked, drawn, () => held<unknown>().asked);
    void changed.tree.changedAt(EDITED);
    await changed.sending.sent(RENAMED, async () => null);
    branch.answer(null);
    await settled();
    expect(drawn.editsDrawn).toBe(0);
  });

  it('should let the edit go once the entry read again answers after the trees were read with another filter', async () => {
    const drawn = new DrawnEdits(TREES, () => undefined, carryFirstIds);
    const branch = held<ExplorerEntryData | null>();
    const changed = filterReading(() => branch.asked, drawn);
    const readAgain = changed.tree.changedAt(EDITED);
    await changed.sending.sent(RENAMED, async () => null);
    changed.tree.readNothing();
    branch.answer(entry('sell-books'));
    await readAgain;
    expect(drawn.editsDrawn).toBe(0);
  });

  // The read made again for the new patterns fails, so nothing lands to let the first read go: only show()'s end of each
  // read it starts again does, which a catch of the failure alone would not.
  it('should let the edit go once the read of the trees made again for patterns changed while it was out fails', async () => {
    const drawn = new DrawnEdits(TREES, () => undefined, carryFirstIds);
    const reads = [held<unknown>(), held<unknown>()];
    const asked = [...reads];
    const filter = filterReading(async () => null, drawn, () => asked.shift()!.asked);
    const shown = filter.tree.readWanted();
    shown.catch(() => undefined);
    await filter.sending.sent(RENAMED, async () => null);
    (filter as unknown as { state: { patternsOn: { current: string } } }).state.patternsOn.current = 'cdd_architecture';
    reads[0].answer({ trees: [] });
    await settled();
    reads[1].fail(new Error('The server answered 500 to /session/graph_trees.'));
    await expect(shown).rejects.toThrow('500');
    expect(drawn.editsDrawn).toBe(0);
  });
});

// The judge's fault 5 on card 1fdf43015170: the Knowledge Graph's pane hands the nodes a person opens and closes to its
// window, so wiring that shares nothing fails here.
describe("the entries a person opens in the Knowledge Graph's pane", () => {
  afterEach(() => vi.useRealTimers());

  it('should be handed to its window after the short pause of the sharing', async () => {
    vi.useFakeTimers();
    const handed: [string[], string[]][] = [];
    vi.spyOn(sync, 'opened').mockImplementation((opened, closed) => void handed.push([opened, closed]));
    const openNodes = knowledgeGraphOpenNodes(() => ({ trees: TREES, openBranch: async () => undefined }), () => ({ graphNodesShown: async () => null }));
    openNodes.answered({ trees: [], rebuiltBecause: '', page: 'knowledge-graph', openNodeIds: [] });
    await openNodes.open(['id:sell-books']);
    vi.advanceTimersByTime(300);
    expect(handed).toEqual([[['id:sell-books'], []]]);
  });
});
