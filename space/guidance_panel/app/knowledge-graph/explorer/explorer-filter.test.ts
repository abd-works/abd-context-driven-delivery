import { afterEach, describe, expect, it, vi } from 'vitest';
import type { ExplorerEntryData } from '@cdd/harness/graph/graph';
import type { ChangedNodeData, SessionClientGenerated } from '@cdd/space/session/session';
import { ExplorerTrees } from '../../shared/graph/explorer-trees';
import { DrawnEdits, carryFirstIds } from '../../shared/graph/drawn-edits';
import { failures } from '../graph/graph-page';
import { ExplorerFilter } from './explorer-filter';
import type { LoadStatus } from './load-status';

// An entry of the stories practice at path, as the explorer sends it, with the entries below it.
function entry(path: string, children: ExplorerEntryData[] = []): ExplorerEntryData {
  const name = path.split('/').pop() || 'stories';
  return { node: { node_id: `id:${path}`, name, type: 'Node', type_label: 'Node', source: null, practice: 'stories', path, file_named_by_tools: '' }, label: name, children, rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], is_unread: false, has_unread_links: false, unread_files_naming_it: null, files_changed_since_check: 0, edge: null, children_left_out: 0, creations: [], violation_total: 0 };
}

// The stories tree: the epic sell-books with the story add-book holding the scenario add-one.
const TREES = new ExplorerTrees([entry('', [entry('sell-books', [entry('sell-books/add-book', [entry('sell-books/add-book/add-one')])])])]);

const REMOVED: ChangedNodeData[] = [{ practice: 'stories', path: 'sell-books/add-book/add-one', path_after: null }];

// The pane's filter over trees, whose session reads each branch with read.
function filterReading(read: (nodeId: string) => Promise<ExplorerEntryData | null>): ExplorerFilter {
  const session = { graphBranch: read } as unknown as SessionClientGenerated;
  const shown = { filter: { stories: ['sell-books'] }, paths: ['.context/story-map.md'] };
  return new ExplorerFilter({
    trees: [TREES, () => undefined],
    saving: [{ state: 'idle' }, () => undefined],
    drawn: new DrawnEdits(TREES, () => undefined, carryFirstIds),
    shown: { current: shown },
    panelFilter: { current: JSON.stringify(shown.filter) },
    source: { current: { session, paths: shown.paths } },
    hasRead: { current: true },
    branchReadsFailing: new Set(),
    status: { failed: () => undefined } as unknown as LoadStatus,
  });
}

describe('a Knowledge Graph reading again the entries an edit of the graph changed', () => {
  afterEach(() => vi.restoreAllMocks());

  // Card 3f0cc373d03d: a branch read that failed was told on every change, so a server that kept failing sent the person
  // and the chat one failure for each edit any chat made.
  it('should tell a branch read that keeps failing once for the run of failures', async () => {
    const told = vi.spyOn(failures, 'fail').mockImplementation(() => undefined);
    const filter = filterReading(async () => { throw new Error('The server answered 500 to /session/graph_branch.'); });
    await filter.changedAt(REMOVED);
    await filter.changedAt(REMOVED);
    expect(told).toHaveBeenCalledTimes(1);
  });

  it('should tell a failure again once a branch read between answered', async () => {
    const told = vi.spyOn(failures, 'fail').mockImplementation(() => undefined);
    const answers = [Promise.reject(new Error('The server answered 500.')), Promise.resolve(entry('sell-books/add-book')), Promise.reject(new Error('The server answered 500.'))];
    answers[0].catch(() => undefined);
    answers[2].catch(() => undefined);
    const filter = filterReading(() => answers.shift()!);
    for (let change = 0; change < 3; change += 1) await filter.changedAt(REMOVED);
    expect(told).toHaveBeenCalledTimes(2);
  });

  // From the review of card 3f0cc373d03d: one flag for every entry hid a second entry's failure behind the first's, and
  // another entry's read answering told the first entry's run of failures again.
  describe('with two entries edited where they stand', () => {
    const editedAt = (path: string): ChangedNodeData => ({ practice: 'stories', path, path_after: path });
    const EPIC = editedAt('sell-books');
    const STORY = editedAt('sell-books/add-book');

    it("should tell each entry's run of failing reads once", async () => {
      const told = vi.spyOn(failures, 'fail').mockImplementation(() => undefined);
      const filter = filterReading(async () => { throw new Error('The server answered 500 to /session/graph_branch.'); });
      await filter.changedAt([EPIC, STORY]);
      await filter.changedAt([EPIC, STORY]);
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
      for (const changed of [EPIC, STORY, EPIC]) await filter.changedAt([changed]);
      expect(told).toHaveBeenCalledTimes(1);
    });
  });
});

// Card dd2a52877138: every edit read the whole trees again once it answered, 10-18 s on this repository's graph, though
// its answer says where the node stands now and the call that follows the session's edits reads the entries it changed.
describe('a Knowledge Graph an edit is sent through', () => {
  it('should not read the trees again once the edit answers', async () => {
    const graphTrees = vi.fn(async () => null);
    const filter = filterReading(async () => null);
    (filter as unknown as { state: { source: { current: { session: unknown } } } }).state.source.current.session = { graphTrees, graphBranch: async () => null };
    await filter.sent((trees) => trees.withRenamed('id:sell-books', 'Sell Books Online'), async () => ({ edits: [] }));
    await new Promise((settled) => setTimeout(settled, 0));
    expect(graphTrees).not.toHaveBeenCalled();
  });
});
