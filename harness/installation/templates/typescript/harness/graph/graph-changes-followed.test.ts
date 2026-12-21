import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { ExplorerEntryData, NodeData, NodeSourceData } from '../../../../../graph/web/generated/graph';
import { ReadFailed } from '@cdd/cdd-browser-api';
import type { ChangedNodeData, GraphChangesData, SessionClientGenerated } from '../../../../../../space/session/web/generated/session';
import { NodePlaces } from '@cdd/harness/graph/drawn-edits';
import { ExplorerTrees } from '@cdd/harness/graph/explorer-trees';
import { ChangesMadeHere, EditsMadeElsewhere, GraphChangesFollowed, ShownNodesFollowed, pathAfter, type ChangesShown, type ChangesSpan, type PaneReadAgain, type ShownNode } from '@cdd/harness/graph/graph-changes-followed';
import { entriesToReadAgain, practiceRoots } from '@cdd/harness/graph/tree-reading';

// An entry of the stories practice at path, as the explorer sends it, with the entries below it.
function entry(path: string, children: ExplorerEntryData[] = [], edge: ExplorerEntryData['edge'] = null): ExplorerEntryData {
  const name = path.split('/').pop() || 'stories';
  return { node: { node_id: `id:${path}`, name, type: 'Node', type_label: 'Node', removal_question: '', source: null, practice: 'stories', path, file_named_by_tools: '' }, label: name, children, rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], is_unread: false, has_unread_links: false, unread_files_naming_it: null, files_changed_since_check: 0, edge, children_left_out: 0, creations: [], violation_total: 0 };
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
  return { practice, path, path_after, files: [] };
}

describe('the entries an edit of the graph has read again', () => {
  // Fault 1 of the second judge of card 5257b958bc64: the trees draw a renamed node's children as they were read, so the
  // change log, naming a node at the path the graph gives it now, finds its entry through the page's record of places.
  it('should read the entry above a node the change log names under a sub-epic renamed since the tree read it', () => {
    const places = new NodePlaces();
    places.movedTo('sell-books/fill-cart', { file: '', read_path: 'sell-books/choose-books' });
    expect(entriesToReadAgain(TREES, [changed('sell-books/choose-books/add-book/add-one', null)], places)).toEqual(['id:sell-books/fill-cart/add-book']);
  });

  it('should read the entry above a node removed', () => {
    expect(entriesToReadAgain(TREES, [changed('sell-books/fill-cart/add-book/add-one', null)], new NodePlaces())).toEqual(['id:sell-books/fill-cart/add-book']);
  });

  it('should read the entry of a node edited where it stands, which may hold a new child', () => {
    expect(entriesToReadAgain(TREES, [changed('sell-books/fill-cart', 'sell-books/fill-cart')], new NodePlaces())).toEqual(['id:sell-books/fill-cart']);
  });

  it('should read the entries above a node moved, where it was and where it is now', () => {
    expect(entriesToReadAgain(TREES, [changed('sell-books/fill-cart/add-book', 'sell-books/check-out/add-book')], new NodePlaces())).toEqual(['id:sell-books/fill-cart', 'id:sell-books/check-out']);
  });

  it('should read none for a node the trees do not show', () => {
    expect(entriesToReadAgain(TREES, [changed('return-books/refund', null)], new NodePlaces())).toEqual([]);
  });

  it('should read none for a node of another practice at the same path', () => {
    expect(entriesToReadAgain(TREES, [changed('sell-books/fill-cart/add-book/add-one', null, 'ux')], new NodePlaces())).toEqual([]);
  });

  // The person, 2026-12-17: "why does KG keep refreshing": a node at the top of a practice read the whole trees again,
  // closing every open entry, where the practice's root shows it (card ad6c6621f2ec).
  it("should read the root of its practice for a node at the top of a practice", () => {
    expect(entriesToReadAgain(TREES, [changed('sell-books', null)], new NodePlaces())).toEqual(['id:']);
  });

  it('should read none for a node at the top of a practice the trees do not show', () => {
    expect(entriesToReadAgain(TREES, [changed('checkout', null, 'ux')], new NodePlaces())).toEqual([]);
  });
});

// From the review of card ad6c6621f2ec: a change log that cannot say which nodes changed had the trees read whole.
describe('the roots of the practices the trees show', () => {
  it('should be the top entry of each practice, never an entry a relationship shows', () => {
    const trees = new ExplorerTrees([...TREES.entries, { ...entry('checkout'), node: { ...entry('checkout').node, practice: 'ux', node_id: 'ux:' } }, entry('sell-books/check-out', [], { kind: 'uses', display: 'relationship', parent: '', child: '', facts: {} })]);
    expect(practiceRoots(trees)).toEqual(['id:', 'ux:']);
  });
});

// The calls the fakes below held open, which a test waits on instead of a number of turns: each is counted as it is held,
// and each wait is for the next one past those already waited for.
const heldCalls = { held: 0, waitedFor: 0 };
beforeEach(() => {
  heldCalls.held = 0;
  heldCalls.waitedFor = 0;
});
const heldOpen = <Answer>(): Promise<Answer> => {
  heldCalls.held += 1;
  return new Promise<Answer>(() => undefined);
};

// A session whose graph_changes_after answers each answer given in turn, then holds the call open.
function sessionAnswering(answers: GraphChangesData[], asked: number[]): SessionClientGenerated {
  return {
    graphChangesAfter: async (position: number) => {
      asked.push(position);
      return answers.shift() ?? heldOpen<never>();
    },
  } as unknown as SessionClientGenerated;
}

// The page's session, the same at every call, answering answers in turn.
function sessionGiven(answers: GraphChangesData[], asked: number[]): () => SessionClientGenerated {
  const session = sessionAnswering(answers, asked);
  return () => session;
}

// The pane, recording what it was told: the roots read again with each edit known, as its path before and after.
function shownRecorded(told: string[]): ChangesShown<ChangedNodeData> {
  return {
    changedAt: async (nodes) => void told.push(nodes.map((node) => node.path).join(',')),
    rootsChanged: async (known = []) => void told.push(['roots', ...known.map((node) => `${node.path}>${node.path_after}`)].join(' ')),
  };
}

// The next call the page holds open is held: what it was told before that is told.
async function settled(): Promise<void> {
  heldCalls.waitedFor += 1;
  await vi.waitFor(() => expect(heldCalls.held).toBeGreaterThanOrEqual(heldCalls.waitedFor), { interval: 1 });
}

// Longer than any wait a following makes before its next call, after an answer or after a failure, so an example that
// moves the faked clock past it and finds no further call knows none is coming.
const PAST_EVERY_WAIT_MS = 60_000;

// An example run on faked timers, so it moves the clock past every wait and counts the calls exactly.
async function onFakeTimers(example: () => Promise<void>): Promise<void> {
  vi.useFakeTimers();
  try {
    await example();
  } finally {
    vi.useRealTimers();
  }
}

function heldByHand(held: { answer: (answer: GraphChangesData) => void }[]): Promise<GraphChangesData> {
  heldCalls.held += 1;
  return new Promise<GraphChangesData>((resolve) => void held.push({ answer: resolve }));
}

describe("a page following the edits of its session's graph", () => {
  // Card 17d7688e8ff0, B2: the File Explorer's graph list followed no edit of the graph, so a node a chat renamed changed
  // in the Knowledge Graph's tree and stayed as it was in the graph list beside it.
  it('should tell every pane joined each node an edit changed, through one call', async () => {
    const asked: number[] = [];
    const tree: string[] = [];
    const list: string[] = [];
    const followed = new GraphChangesFollowed(sessionGiven([{ position: 7, changed: [] }, { position: 8, changed: [changed('sell-books/fill-cart', 'sell-books/fill-basket')] }], asked), () => undefined, 'the Graph app');
    const treeJoined = followed.join(shownRecorded(tree));
    const listJoined = followed.join(shownRecorded(list));
    await settled();
    treeJoined.leave();
    listJoined.leave();
    expect({ tree, list, asked }).toEqual({ tree: ['sell-books/fill-cart'], list: ['sell-books/fill-cart'], asked: [-1, 7, 8] });
  });

  it('should ask where the change log stands, then wait past it', async () => {
    const asked: number[] = [];
    const followed = new GraphChangesFollowed(sessionGiven([{ position: 7, changed: [] }], asked), () => undefined, 'the Graph app');
    const joined = followed.join(shownRecorded([]));
    await settled();
    joined.leave();
    expect(asked).toEqual([-1, 7]);
  });

  it('should tell the pane each node an edit past that position changed', async () => {
    const told: string[] = [];
    const followed = new GraphChangesFollowed(sessionGiven([{ position: 7, changed: [] }, { position: 8, changed: [changed('sell-books/fill-cart/add-book/add-one', null)] }], []), () => undefined, 'the Graph app');
    const joined = followed.join(shownRecorded(told));
    await settled();
    joined.leave();
    expect(told).toEqual(['sell-books/fill-cart/add-book/add-one']);
  });

  // From the review of card ad6c6621f2ec: the whole trees read again closed every open entry.
  it("should read each practice's root again once the log names no node past that position", async () => {
    const told: string[] = [];
    const followed = new GraphChangesFollowed(sessionGiven([{ position: 7, changed: [] }, { position: 9, changed: [] }], []), () => undefined, 'the Graph app');
    const joined = followed.join(shownRecorded(told));
    await settled();
    joined.leave();
    expect(told).toEqual(['roots']);
  });

  // Card db4eb3ba1918: after the cdd server started again, an epic renamed in the Story UI stayed in the Node Editor and
  // the Content Viewer under its old name, since the log began anew below the position the page knew and the edit was
  // never named; the log names it from its start.
  it("should read each practice's root again once the log went back before that position, as after the cdd server started again, with the edits the log names since it began anew", async () => {
    const asked: number[] = [];
    const told: string[] = [];
    const followed = new GraphChangesFollowed(sessionGiven([{ position: 7, changed: [] }, { position: 3, changed: [] }, { position: 3, changed: [changed('browse-books', 'browse-many-books')] }], asked), () => undefined, 'the Graph app');
    const joined = followed.join(shownRecorded(told));
    await settled();
    joined.leave();
    expect({ told, asked }).toEqual({ told: ['roots browse-books>browse-many-books'], asked: [-1, 7, 0, 3] });
  });

  it("should ask nothing more of a log that went back to its start, as after the cdd server started again with no edit", async () => {
    const asked: number[] = [];
    const told: string[] = [];
    const followed = new GraphChangesFollowed(sessionGiven([{ position: 7, changed: [] }, { position: 0, changed: [] }], asked), () => undefined, 'the Graph app');
    const joined = followed.join(shownRecorded(told));
    await settled();
    joined.leave();
    expect({ told, asked }).toEqual({ told: ['roots'], asked: [-1, 7, 0] });
  });

  // F1 of the seventh judge of card 17d7688e8ff0: the Story UI joins after its map's read answered, and the following
  // took the position it first learned as where to start, so a chat's edit between the read and that answer was never
  // told, and showed only at the minute's read.
  it('should start from the position a pane joining says its content was read at, telling each edit past it', async () => {
    const asked: number[] = [];
    const told: string[] = [];
    const followed = new GraphChangesFollowed(sessionGiven([{ position: 8, changed: [changed('sell-books', 'sell-books')] }], asked), () => undefined, 'the Story UI');
    const joined = followed.join(shownRecorded(told), 7);
    await settled();
    joined.leave();
    expect({ told, asked }).toEqual({ told: ['sell-books'], asked: [7, 8] });
  });

  it('should have a pane joining a following that stands past the position its content was read at read its roots again', () => onFakeTimers(async () => {
    const asked: number[] = [];
    const told: string[] = [];
    const followed = new GraphChangesFollowed(sessionGiven([{ position: 9, changed: [] }], asked), () => undefined, 'the Graph app');
    const first = followed.join(shownRecorded([]));
    await vi.runAllTimersAsync();
    const joined = followed.join(shownRecorded(told), 7);
    await vi.advanceTimersByTimeAsync(PAST_EVERY_WAIT_MS);
    first.leave();
    joined.leave();
    expect({ told, asked }).toEqual({ told: ['roots'], asked: [-1, 9] });
  }));

  it('should have a pane that joined before the following knew where the log stands read its roots again once the log stands past its position', async () => {
    const told: string[] = [];
    const followed = new GraphChangesFollowed(sessionGiven([{ position: 9, changed: [] }], []), () => undefined, 'the Graph app');
    const first = followed.join(shownRecorded([]));
    const joined = followed.join(shownRecorded(told), 7);
    await settled();
    first.leave();
    joined.leave();
    expect(told).toEqual(['roots']);
  });

  it('should tell a pane joining at the position the log stands at nothing', async () => {
    const told: string[] = [];
    const followed = new GraphChangesFollowed(sessionGiven([{ position: 9, changed: [] }], []), () => undefined, 'the Graph app');
    const first = followed.join(shownRecorded([]));
    const joined = followed.join(shownRecorded(told), 9);
    await settled();
    first.leave();
    joined.leave();
    expect(told).toEqual([]);
  });

  // Fault 9 of the fourth judge of card 5257b958bc64: cee31ab4b changed the failure's words from naming the Graph app to
  // "the session's graph" alone, so the chat that is told could not tell which page failed.
  it('should tell the first failure of the call, naming the app the page is in', async () => {
    const failed: string[] = [];
    const session = { graphChangesAfter: async () => { throw new Error('the cdd server is not running'); } } as unknown as SessionClientGenerated;
    const followed = new GraphChangesFollowed(() => session, (reason, doing) => void failed.push(`${doing}: ${reason}`), 'the Graph app');
    const joined = followed.join(shownRecorded([]));
    await vi.waitFor(() => expect(failed).toHaveLength(1), { interval: 1 });
    joined.leave();
    expect(failed).toEqual(["Following the edits of the session's graph in the Graph app: the cdd server is not running"]);
  });
});

// Card b4ff53a63098, second judge, finding 2: the following of the graph kept its own loop of held calls, apart from
// every other read of the page, so it went on asking on a page nobody could see.
describe('a following on a page that is hidden', () => {
  // A page hidden until shown is called.
  const hiddenPage = () => {
    const page = { isHidden: true, shownAgain: [] as (() => void)[], onShown: (shown: () => void) => { page.shownAgain.push(shown); return () => undefined; }, shown: () => { page.isHidden = false; for (const shown of page.shownAgain.splice(0)) shown(); } };
    return page;
  };

  it('should hold no next call until the page is shown again, then hold it at once', () => onFakeTimers(async () => {
    const asked: number[] = [];
    const page = hiddenPage();
    const followed = new GraphChangesFollowed(sessionGiven([{ position: 7, changed: [] }], asked), () => undefined, 'the Graph app', undefined, page);
    const joined = followed.join(shownRecorded([]));
    await vi.advanceTimersByTimeAsync(PAST_EVERY_WAIT_MS);
    const whileHidden = [...asked];
    page.shown();
    await vi.advanceTimersByTimeAsync(0);
    joined.leave();
    expect({ whileHidden, asked }).toEqual({ whileHidden: [-1], asked: [-1, 7] });
  }));
});

// Card 17d7688e8ff0: a cdd server restart while the Story UI's following was open told the chat bar twice, once that
// nothing was saved and once that session.graph_changes_after "answered no position and no nodes changed: null", though
// the call was a read, made again by itself once the server was back.
// A session whose graph_changes_after meets each of met in turn, a failure thrown, then holds the call open.
function sessionMeeting(met: (GraphChangesData | null | Error)[], asked: number[]): () => SessionClientGenerated {
  const session = {
    graphChangesAfter: async (position: number) => {
      asked.push(position);
      const next = met.shift();
      if (next instanceof Error) throw next;
      return next === undefined ? heldOpen<never>() : next;
    },
  } as unknown as SessionClientGenerated;
  return () => session;
}

const cutOff = (): ReadFailed => new ReadFailed('ToolCallStopped', 'session.graph_changes_after was cut off before it finished, because the cdd server restarted');
// The longest wait between two failed calls, past the last of the waits the following is given: the base's for every
// call a page holds open (HeldCall), the last of READ_AGAIN_AFTER_FAILURES_MS.
const LONGEST_FAILED_WAIT_MS = 32_000;

describe('a following whose read the cdd server failed as it restarted', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('should tell nothing while it reads again after its waits, and follow on once the server answers', async () => {
    const asked: number[] = [];
    const failed: string[] = [];
    const told: string[] = [];
    const followed = new GraphChangesFollowed(sessionMeeting([cutOff(), { position: 7, changed: [] }, { position: 8, changed: [changed('sell-books', 'sell-books')] }], asked), (reason) => void failed.push(reason), 'the Story UI', [0, 0]);
    const joined = followed.join(shownRecorded(told));
    await vi.runAllTimersAsync();
    joined.leave();
    expect({ failed, told, asked }).toEqual({ failed: [], told: ['sell-books'], asked: [-1, -1, 7, 8] });
  });

  // Card b4ff53a63098, second judge, finding 2: past the last of its waits, the following waits as long as every call a
  // page holds open waits once it keeps failing (HeldCall), where it once asked again after the last of its own waits.
  it('should tell it once its waits are used up, and only once, asking again as long apart as every held call does', async () => {
    const asked: number[] = [];
    const failed: string[] = [];
    const followed = new GraphChangesFollowed(sessionMeeting([cutOff(), cutOff(), cutOff(), cutOff()], asked), (reason) => void failed.push(reason), 'the Story UI', [0, 0]);
    const start = Date.now();
    const joined = followed.join(shownRecorded([]));
    // Each call cut off, then the fifth held open: two waits of none, then two of the longest.
    await vi.runAllTimersAsync();
    joined.leave();
    expect({ failed, asked: asked.length, waited: Date.now() - start }).toEqual({ failed: ['session.graph_changes_after was cut off before it finished, because the cdd server restarted'], asked: 5, waited: 2 * LONGEST_FAILED_WAIT_MS });
  });

  it("should tell nothing more of a read the page's api refused and told itself, and read again", async () => {
    const asked: number[] = [];
    const failed: string[] = [];
    const followed = new GraphChangesFollowed(sessionMeeting([null, { position: 7, changed: [] }], asked), (reason) => void failed.push(reason), 'the Story UI', [0]);
    const joined = followed.join(shownRecorded([]));
    await vi.runAllTimersAsync();
    joined.leave();
    expect({ failed, asked }).toEqual({ failed: [], asked: [-1, -1, 7] });
  });
});

// Card b4ff53a63098, the judge's first fault: a file the Content Viewer shows whole that a chat's editor or the person's
// wrote, outside the node tools, never reaches the change log, so the page waited past it for ever.
describe('a page showing a file whole that is written outside the node tools', () => {
  // A session answering each answer in turn, recording each call's position and the files it was sent, then holding the
  // call open until it is answered by hand (held).
  function sessionSent(answers: GraphChangesData[], sent: { position: number; shownWhole: Record<string, unknown> | null | undefined }[], held: { answer: (answer: GraphChangesData) => void }[]): () => SessionClientGenerated {
    const session = {
      graphChangesAfter: async (position: number, shownWhole?: Record<string, unknown> | null) => {
        sent.push({ position, shownWhole });
        return answers.shift() ?? heldByHand(held);
      },
    } as unknown as SessionClientGenerated;
    return () => session;
  }

  // A pane showing files whole by the version it read, recording the files it was told changed.
  function paneShowing(versions: Record<string, string>, told: string[][]): ChangesShown<ChangedNodeData> {
    return { ...shownRecorded([]), shownWhole: () => versions, filesChanged: async (files) => void told.push(files) };
  }

  it('should send each file a pane shows whole with the version it read, and tell the pane each file the answer names', async () => {
    const sent: { position: number; shownWhole: Record<string, unknown> | null | undefined }[] = [];
    const told: string[][] = [];
    const followed = new GraphChangesFollowed(sessionSent([{ position: 7, changed: [], files_changed: [] }, { position: 7, changed: [], files_changed: ['notes.md'] }], sent, []), () => undefined, 'the Graph app');
    const joined = followed.join(paneShowing({ 'notes.md': 'v1' }, told));
    await settled();
    joined.leave();
    expect({ told, sent: sent.slice(1, 2) }).toEqual({ told: [['notes.md']], sent: [{ position: 7, shownWhole: { 'notes.md': 'v1' } }] });
  });

  it('should send a file told changed no more until the pane holds another version of it', async () => {
    const sent: { position: number; shownWhole: Record<string, unknown> | null | undefined }[] = [];
    const versions: Record<string, string> = { 'notes.md': 'v1' };
    const followed = new GraphChangesFollowed(sessionSent([{ position: 7, changed: [], files_changed: [] }, { position: 7, changed: [], files_changed: ['notes.md'] }], sent, []), () => undefined, 'the Graph app');
    const joined = followed.join(paneShowing(versions, []));
    await settled();
    const whileStale = sent[2]?.shownWhole;
    versions['notes.md'] = 'v2';
    followed.shownWholeChanged();
    await settled();
    joined.leave();
    expect({ whileStale, readAgain: sent[3]?.shownWhole }).toEqual({ whileStale: {}, readAgain: { 'notes.md': 'v2' } });
  });

  it('should ask again at once with a file the pane opened while a call was held, from the same position', async () => {
    const sent: { position: number; shownWhole: Record<string, unknown> | null | undefined }[] = [];
    const versions: Record<string, string> = {};
    const followed = new GraphChangesFollowed(sessionSent([{ position: 7, changed: [], files_changed: [] }], sent, []), () => undefined, 'the Graph app');
    const joined = followed.join(paneShowing(versions, []));
    await settled();
    versions['notes.md'] = 'v1';
    followed.shownWholeChanged();
    await settled();
    joined.leave();
    expect(sent.slice(1)).toEqual([{ position: 7, shownWhole: {} }, { position: 7, shownWhole: { 'notes.md': 'v1' } }]);
  });

  it('should ask nothing again while the files shown are those the held call carries', () => onFakeTimers(async () => {
    const sent: { position: number; shownWhole: Record<string, unknown> | null | undefined }[] = [];
    const followed = new GraphChangesFollowed(sessionSent([{ position: 7, changed: [], files_changed: [] }], sent, []), () => undefined, 'the Graph app');
    const joined = followed.join(paneShowing({ 'notes.md': 'v1' }, []));
    await vi.runAllTimersAsync();
    followed.shownWholeChanged();
    await vi.advanceTimersByTimeAsync(PAST_EVERY_WAIT_MS);
    joined.leave();
    expect(sent.length).toBe(2);
  }));

  it('should tell the edits a held call answered after it was asked again, when the next call names them', () => onFakeTimers(async () => {
    const sent: { position: number; shownWhole: Record<string, unknown> | null | undefined }[] = [];
    const held: { answer: (answer: GraphChangesData) => void }[] = [];
    const told: string[] = [];
    const versions: Record<string, string> = {};
    const followed = new GraphChangesFollowed(sessionSent([{ position: 7, changed: [], files_changed: [] }], sent, held), () => undefined, 'the Graph app');
    const joined = followed.join({ ...paneShowing(versions, []), changedAt: async (nodes) => void told.push(nodes.map((node) => node.path).join(',')) });
    await vi.runAllTimersAsync();
    versions['notes.md'] = 'v1';
    followed.shownWholeChanged();
    await vi.runAllTimersAsync();
    held[0]!.answer({ position: 8, changed: [changed('sell-books', 'sell-books')], files_changed: [] });
    await vi.advanceTimersByTimeAsync(PAST_EVERY_WAIT_MS);
    // The answer of the call let go of is told nothing, and holds no call of its own.
    const afterTheLetGo = { told: [...told], sent: sent.length };
    held[1]!.answer({ position: 8, changed: [changed('sell-books', 'sell-books')], files_changed: [] });
    await vi.runAllTimersAsync();
    joined.leave();
    expect({ afterTheLetGo, told, sent: sent.length }).toEqual({ afterTheLetGo: { told: [], sent: 3 }, told: ['sell-books'], sent: 4 });
  }));
});

// Card 17d7688e8ff0, B2 for the Story UI: the Story UI read its whole map (1.11 MB) every two seconds to find a chat's
// edits, its own edits among them, which it had drawn at once already.
describe('a pane told the positions of the change log its edits were made at', () => {
  it('should be told the positions past the one it waited past, up to the last', async () => {
    const spans: ChangesSpan[] = [];
    const followed = new GraphChangesFollowed(sessionGiven([{ position: 7, changed: [] }, { position: 9, changed: [changed('sell-books', 'sell-books')] }], []), () => undefined, 'the Story UI');
    const joined = followed.join({ changedAt: async (_nodes, span) => void spans.push(span), rootsChanged: async () => undefined });
    await settled();
    joined.leave();
    expect(spans).toEqual([{ after: 7, upTo: 9 }]);
  });

  it('should find a span wholly its own edits, made by its batches', () => {
    const made = new ChangesMadeHere();
    made.made({ first_position: 8, last_position: 8 });
    made.made({ first_position: 9, last_position: 10 });
    expect(made.holdsAll({ after: 7, upTo: 10 })).toBe(true);
  });

  it('should not find a span its own when another edit came between its batches', () => {
    const made = new ChangesMadeHere();
    made.made({ first_position: 8, last_position: 8 });
    made.made({ first_position: 10, last_position: 10 });
    expect(made.holdsAll({ after: 7, upTo: 10 })).toBe(false);
  });

  it('should not count a batch that kept no change', () => {
    const made = new ChangesMadeHere();
    made.made({ first_position: 0, last_position: 0 });
    expect(made.holdsAll({ after: 7, upTo: 8 })).toBe(false);
  });

  // F3 of the seventh judge of card 17d7688e8ff0: after the cdd server started again the log's positions began low, and a
  // span the page wrote before it counted another chat's edit at the same positions as the page's own, so no read was made.
  it('should hold none of its batches once told the log went back', () => {
    const made = new ChangesMadeHere();
    made.made({ first_position: 500, last_position: 501 });
    made.forget();
    expect(made.holdsAll({ after: 499, upTo: 500 })).toBe(false);
  });

  it('should let go of its batches once a span past them is told', () => {
    const made = new ChangesMadeHere();
    made.made({ first_position: 8, last_position: 8 });
    made.holdsAll({ after: 7, upTo: 8 });
    expect(made.holdsAll({ after: 7, upTo: 8 })).toBe(false);
  });
});

// Card 17d7688e8ff0: a chat renamed the epic chosen in the Content Viewer, and the viewer kept the old epic, since it held
// the node by an id that names it as it was. A pane follows a node it shows by its path, as the change log tells it.
describe('a node a pane shows, followed through the edits the change log tells', () => {
  it('should stand where a rename of it put it', () => {
    expect(pathAfter([changed('customize-board', 'customise-board')], 'stories', 'customize-board')).toBe('customise-board');
  });

  it('should stand under the new path of a node above it that was renamed', () => {
    expect(pathAfter([changed('sell-books', 'sell-online')], 'stories', 'sell-books/fill-cart')).toBe('sell-online/fill-cart');
  });

  it('should stand where the last of several edits put it, each taken in turn', () => {
    expect(pathAfter([changed('sell-books', 'sell-online'), changed('sell-online/fill-cart', 'sell-online/fill-basket')], 'stories', 'sell-books/fill-cart')).toBe('sell-online/fill-basket');
  });

  it('should stand nowhere once it was removed', () => {
    expect(pathAfter([changed('sell-books/fill-cart', null)], 'stories', 'sell-books/fill-cart')).toBeNull();
  });

  it('should stand nowhere once a node above it was removed', () => {
    expect(pathAfter([changed('sell-books', null)], 'stories', 'sell-books/fill-cart')).toBeNull();
  });

  it('should stay where it is for an edit of a node beside it whose name starts the same', () => {
    expect(pathAfter([changed('sell-books/fill', 'sell-books/empty')], 'stories', 'sell-books/fill-cart')).toBe('sell-books/fill-cart');
  });

  it('should stay where it is for an edit of a node of another practice at the same path', () => {
    expect(pathAfter([changed('sell-books', null, 'ux')], 'stories', 'sell-books')).toBe('sell-books');
  });

  it('should be handed, with the read again, the edits made elsewhere that changed what the pane shows', async () => {
    const asked: { upTo: number; changes: ChangedNodeData[] | null }[] = [];
    const renamed = changed('customize-board', 'customise-board');
    const pane: PaneReadAgain<ChangedNodeData> = { shows: (each) => each.path === 'customize-board', madeHere: new ChangesMadeHere(), isSaving: false, readAgain: (upTo, changes) => void asked.push({ upTo, changes }) };
    await new EditsMadeElsewhere(pane).changedAt([renamed, changed('check-out', 'check-out')], { after: 7, upTo: 8 });
    await new Promise((weighed) => setTimeout(weighed, 0));
    expect(asked).toEqual([{ upTo: 8, changes: [renamed, changed('check-out', 'check-out')] }]);
  });

  it('should be handed no edits with the read again when the change log could not say which nodes changed', async () => {
    const asked: (ChangedNodeData[] | null)[] = [];
    const pane: PaneReadAgain<ChangedNodeData> = { shows: () => true, madeHere: new ChangesMadeHere(), isSaving: false, readAgain: (_upTo, changes) => void asked.push(changes) };
    await new EditsMadeElsewhere(pane).rootsChanged();
    await new Promise((weighed) => setTimeout(weighed, 0));
    expect(asked).toEqual([null]);
  });

  it('should be handed, when the change log could not say which nodes changed, the edits it still named, in the order made', async () => {
    const asked: { changes: ChangedNodeData[] | null; known: ChangedNodeData[] | undefined }[] = [];
    const pane: PaneReadAgain<ChangedNodeData> = { shows: () => true, madeHere: new ChangesMadeHere(), isSaving: false, readAgain: (_upTo, changes, known) => void asked.push({ changes, known }) };
    const elsewhere = new EditsMadeElsewhere(pane);
    await elsewhere.rootsChanged([changed('browse-books', 'browse-many-books')]);
    await elsewhere.changedAt([changed('browse-many-books', 'browse-all-books')], { after: 3, upTo: 4 });
    await new Promise((weighed) => setTimeout(weighed, 0));
    expect(asked).toEqual([{ changes: null, known: [changed('browse-books', 'browse-many-books'), changed('browse-many-books', 'browse-all-books')] }]);
  });
});

// The judge of card 17d7688e8ff0, F2: the Content Viewer followed a chosen node renamed, moved or removed elsewhere in the
// app (ChosenNodes.followed, readMoved), though every pane that shows a node by its path needs it; the base does it once
// (ShownNodesFollowed), and the pane is only told the node moved, with the node the graph holds there, or removed.
describe('the nodes a pane shows, followed through edits made elsewhere (ShownNodesFollowed)', () => {
  const sourceOf = (practice: string, path: string): NodeSourceData => ({ node: { ...entry(path).node, practice, node_id: `id:${path}` } }) as unknown as NodeSourceData;
  function following(held: Record<string, NodeSourceData | null | Error> = {}) {
    const asked: string[] = [];
    const told: string[] = [];
    const sources = {
      async sourceAt(practice: string, path: string): Promise<NodeSourceData | null> {
        asked.push(`${practice}:${path}`);
        const answer = held[path];
        if (answer instanceof Error) throw answer;
        return answer === undefined ? sourceOf(practice, path) : answer;
      },
    };
    const pane = {
      moved: (nodeId: string, node: NodeData) => void told.push(`moved ${nodeId} to ${node.node_id}`),
      removed: (nodeId: string, path: string) => void told.push(`removed ${nodeId} at ${path}`),
      failed: (nodeId: string, failure: unknown) => void told.push(`failed ${nodeId}: ${(failure as Error).message}`),
    };
    return { followed: new ShownNodesFollowed(sources, pane), asked, told };
  }
  const shown = (path: string, practice = 'stories'): ShownNode => ({ nodeId: `id:${path}`, practice, path });

  it('should read a node renamed where it stands now and tell the pane the node the graph holds there', async () => {
    const { followed, asked, told } = following();
    await followed.followed([shown('customize-board')], [changed('customize-board', 'customise-board')]);
    expect([asked, told]).toEqual([['stories:customise-board'], ['moved id:customize-board to id:customise-board']]);
  });

  it('should tell the pane a node under one removed is removed, reading nothing', async () => {
    const { followed, asked, told } = following();
    await followed.followed([shown('sell-books/fill-cart')], [changed('sell-books', null)]);
    expect([asked, told]).toEqual([[], ['removed id:sell-books/fill-cart at sell-books/fill-cart']]);
  });

  it('should tell the pane a node removed once the graph holds none where the edits put it', async () => {
    const { followed, told } = following({ 'sell-online': null });
    await followed.followed([shown('sell-books')], [changed('sell-books', 'sell-online')]);
    expect(told).toEqual(['removed id:sell-books at sell-books']);
  });

  it('should read nothing and tell nothing for a node the edits left where it was', async () => {
    const { followed, asked, told } = following();
    await followed.followed([shown('sell-books'), { nodeId: 'ux:sell-books', practice: 'ux', path: 'sell-books' }], [changed('sell-books/fill', 'sell-books/empty'), changed('sell-books', 'sell-online', 'ux')]);
    expect([asked, told]).toEqual([['ux:sell-online'], ['moved ux:sell-books to id:sell-online']]);
  });

  it('should read a node shown twice once', async () => {
    const { followed, asked } = following();
    await followed.followed([shown('sell-books'), shown('sell-books')], [changed('sell-books', 'sell-online')]);
    expect(asked).toEqual(['stories:sell-online']);
  });

  it('should tell the pane a read that failed, letting nothing go', async () => {
    const { followed, told } = following({ 'sell-online': new Error('the cdd server is restarting') });
    await followed.followed([shown('sell-books')], [changed('sell-books', 'sell-online')]);
    expect(told).toEqual(['failed id:sell-books: the cdd server is restarting']);
  });

  // Card db4eb3ba1918: after the cdd server started again the Node Editor read its epic at the path a rename had left.
  it('should tell the pane a node the edits left where it was removed, when the places are unsure and the graph holds none there', async () => {
    const { followed, asked, told } = following({ 'browse-books': null });
    await followed.followed([shown('browse-books')], [], true);
    expect([asked, told]).toEqual([['stories:browse-books'], ['removed id:browse-books at browse-books']]);
  });

  it('should tell the pane the node the graph holds where a node the edits left stands, when the places are unsure and it is another', async () => {
    const { followed, told } = following({ 'browse-books': { node: { ...entry('browse-books').node, node_id: 'id:browse-books:2' } } as unknown as NodeSourceData });
    await followed.followed([shown('browse-books')], [], true);
    expect(told).toEqual(['moved id:browse-books to id:browse-books:2']);
  });

  it('should tell the pane nothing of a node the graph holds where it was shown, when the places are unsure', async () => {
    const { followed, asked, told } = following();
    await followed.followed([shown('browse-books')], [], true);
    expect([asked, told]).toEqual([['stories:browse-books'], []]);
  });

  it('should leave out a node shown with no practice or no path', async () => {
    const { followed, asked, told } = following();
    await followed.followed([{ nodeId: 'id:a', practice: '', path: 'sell-books' }, { nodeId: 'id:b', practice: 'stories', path: '' }], [changed('sell-books', null), changed('', null)]);
    expect([asked, told]).toEqual([[], []]);
  });
});
