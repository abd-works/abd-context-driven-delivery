import { useEffect, useRef, useState, type MutableRefObject } from 'react';
import type { Held } from './held';
import { reasonOf } from '@cdd/cdd-page-failures';
import type { ChangedNodeData, SessionClientGenerated } from '@cdd/space/session/session';
import { failures } from '../graph/graph-page';
import { ExplorerTrees, carryFirstIds, type TreeDrawing, type TreeSending } from '../../shared/graph/explorer-trees';
import { DrawnEdits, type AnswerSaid, type Saving } from '@cdd/harness/graph/drawn-edits';
import { treesAnswered } from '../../shared/files/files-graph';
import type { LoadStatus } from './load-status';
import { entriesToReadAgain, entryAbove, practiceRoots, type ChangesShown } from './graph-changes';

// What the guidance panel's selection narrows every view of the graph to (session.graph_filter); null when no
// node is in it.
type PanelFilter = Record<string, string[]> | null;

// Where the trees are read from: the session open in the page, named in every call, so a call never reads the session
// another page or chat opened on the same checkout, and the files the page lists, the only ones whose nodes it shows.
export interface SessionFiles {
  session: SessionClientGenerated;
  paths: string[];
}

// What the trees on the page were read with, which a branch opened later is read with too.
type ReadWith = { filter: Record<string, unknown>; paths: string[] };

interface ExplorerFilterState {
  // The trees shown: those last read, with every edit sent since drawn on them.
  trees: Held<ExplorerTrees>;
  // What the pane says of the edits sent: Saving, Saved, or why one failed.
  saving: Held<Saving>;
  drawn: DrawnEdits<ExplorerTrees>;
  // The filter and the files the trees on the page were read with; null with no trees.
  shown: MutableRefObject<ReadWith | null>;
  // The panel's filter as one text.
  panelFilter: MutableRefObject<string>;
  // The session and the files the page has now.
  source: MutableRefObject<SessionFiles>;
  // Whether a load has read the trees yet, so a filter the panel answers after it is read on its own.
  hasRead: MutableRefObject<boolean>;
  // The entries whose last read again after an edit failed: each is read again at the next edit, though that edit does
  // not name it, until a read of it answers or the trees are read whole, and each entry's run of failures is told once,
  // as the call that follows the edits tells its own (GraphChangesFollowed).
  staleEntries: Set<string>;
  // The read again of each entry under way, so two entries that walk up to the same entry above them read it once.
  readsUnderWay: Map<string, Promise<boolean>>;
  status: LoadStatus;
}

// The trees the pane keeps and the filter they are read with: what the guidance panel has chosen, its only filter (the
// person, 2026-12-15: "you can kill this we dont need connectors any more").
export class ExplorerFilter implements TreeSending, ChangesShown {
  constructor(private readonly state: ExplorerFilterState) {}

  get trees(): ExplorerTrees {
    return this.state.trees[0];
  }

  get saving(): Saving {
    return this.state.saving[0];
  }

  // Draws the edit on the trees at once and sends it; once it answers, draws it as its answer says the graph holds it
  // (DrawnEdits), and what the answer said is said beside Saved. The trees are not read again: the answer names the nodes
  // the edit made and changed, and the call that follows the session's edits reads the entries any edit changed
  // (GraphChangesFollowed), where a whole read after every edit took 10-18 s on this repository's graph (card dd2a52877138).
  sent<T>(drawing: TreeDrawing, send: () => Promise<T>, answered?: (answer: T) => TreeDrawing, said?: AnswerSaid<T>): Promise<T> {
    return this.state.drawn.sent(drawing, send, answered, said);
  }

  // Whether no node is in what the guidance panel has chosen.
  get isNothingChosen(): boolean {
    return this.state.panelFilter.current === 'null';
  }

  // Reads the trees the filter keeps, of the page's session for the files the page lists, again when either changed while
  // they were read. Answers what the read said of the session's graph: why it was read whole again, or how many of the
  // files listed it has not read yet, empty when neither.
  async show(): Promise<string> {
    this.state.hasRead.current = true;
    for (;;) {
      const started = this.state.drawn.reading();
      try {
        const asked = this.state.panelFilter.current;
        const { session, paths } = this.state.source.current;
        const wanted = JSON.parse(asked) as PanelFilter;
        const answered = wanted && paths.length ? await session.graphTrees(paths, wanted) : null;
        const { trees, rebuiltBecause } = treesAnswered(answered);
        if (asked !== this.state.panelFilter.current || paths !== this.state.source.current.paths) continue;
        this.state.shown.current = wanted && { filter: wanted, paths };
        this.state.drawn.read(new ExplorerTrees(trees), started);
        this.state.staleEntries.clear();
        const waiting = answered?.files_waiting?.length ?? 0;
        if (rebuiltBecause) return `The session's graph was read whole again: ${rebuiltBecause}`;
        if (waiting) return `${waiting} files are not read yet`;
        return wanted && !trees.length ? `The session's graph holds no node of the chosen stages, practices and formats in the ${filesNamed(paths.length)} the page lists.` : '';
      } finally {
        this.state.drawn.abandoned(started);
      }
    }
  }

  // Whether the trees were read for a load: until then the load reads them with the newest filter.
  get hasRead(): boolean {
    return this.state.hasRead.current;
  }

  // What the pane says while it reads the trees: the session's graph, for the files the page lists.
  get readingLabel(): string {
    return `Reading the session's graph for ${filesNamed(this.state.source.current.paths.length)}…`;
  }

  // Reads the trees again for a change of the filter or of the graph, showing the pane reads them until they answer
  // (the person, 2026-12-16: "need some kind of indication when a ui is loading"); what the read said, such as that the
  // graph holds no node for the choice, or its failure is shown in the pane.
  async showAgain(): Promise<void> {
    this.state.status.begin(this.readingLabel);
    try {
      this.state.status.say(await this.show());
    } catch (cause) {
      this.state.status.failed(cause, 'Reading the trees of the Knowledge Graph app');
    } finally {
      this.state.status.end();
    }
  }

  // The entries a closed entry left out, read with the filter the trees were read with, put in its place. An answer is
  // dropped when it started before the trees shown now were read (DrawnEdits.readInto), or when the trees were read
  // with another filter or files since, though it started after that read did: it holds the old filter's children.
  // The tree asks again for each open entry of the new trees.
  async openBranch(nodeId: string): Promise<void> {
    const started = this.state.drawn.reading();
    try {
      const { current } = this.state.shown;
      const branch = current && (await this.state.source.current.session.graphBranch(nodeId, current.paths, current.filter));
      if (branch && current === this.state.shown.current) this.state.drawn.readInto((trees) => trees.withBranch(branch), started);
    } catch (cause) {
      failures.fail(reasonOf(cause), `Opening ${nodeId} in the Graph app's tree`);
    } finally {
      this.state.drawn.abandoned(started);
    }
  }

  // Reads again the entries that show the nodes an edit changed in the session's graph (session.graph_changes_after),
  // such as a node a chat removed, each put in place of the entry shown, with every entry whose read again failed
  // before: an entry open stays open, and each open below it reads its children again, so the tree keeps its open
  // entries and where it is scrolled to. An entry the graph no longer holds has the entry above it read again in its
  // place; the trees are read whole only once no entry above it is held either (card ad6c6621f2ec).
  async changedAt(changed: ChangedNodeData[]): Promise<void> {
    const stale = [...this.state.staleEntries].filter((nodeId) => this.trees.nodeOf(nodeId));
    await this.#readEachAgain([...entriesToReadAgain(this.trees, changed), ...stale]);
  }

  // Reads again the root of each practice the trees show, for a change log that cannot say which nodes changed, as one
  // that went back after the cdd server started again: the trees read whole closed every open entry (from the review of
  // card ad6c6621f2ec).
  async rootsChanged(): Promise<void> {
    await this.#readEachAgain(practiceRoots(this.trees));
  }

  // While no read has answered, as while the read the pane opened with is still out, no entry can show the edit, and
  // that read may have begun before it, so the trees are read whole again (card 99925a1a339f). Once a read has answered,
  // the entries are read again even when it answered none, as for a stage with nothing in it, where a whole read after
  // every edit took 10-18 s (card 7c6ffce8fefd).
  async #readEachAgain(nodeIds: string[]): Promise<void> {
    if (this.state.shown.current === null) {
      if (!this.isNothingChosen) await this.showAgain();
      return;
    }
    const read = await Promise.all([...new Set(nodeIds)].map((nodeId) => this.#readAgainOrAbove(nodeId)));
    if (read.includes(false)) await this.showAgain();
  }

  // Reads the entry of nodeId again, else, while the graph no longer holds it, the entry above it; false once no entry
  // above it is held either.
  async #readAgainOrAbove(nodeId: string): Promise<boolean> {
    for (let reading: string | undefined = nodeId; reading; reading = entryAbove(this.trees, reading)?.node.node_id) {
      if (await this.#readAgain(reading)) return true;
    }
    return false;
  }

  // Reads the entry of nodeId again, sharing a read of it already under way, as two entries the graph no longer holds
  // reach the same entry above them (from the review of card ad6c6621f2ec).
  #readAgain(nodeId: string): Promise<boolean> {
    const underWay = this.state.readsUnderWay.get(nodeId);
    if (underWay) return underWay;
    const reading = this.#readOnce(nodeId).finally(() => this.state.readsUnderWay.delete(nodeId));
    this.state.readsUnderWay.set(nodeId, reading);
    return reading;
  }

  // Reads the entry of nodeId again and puts it in place, dropped as openBranch drops a branch read with an older
  // filter or before the trees shown now; false when the graph no longer holds the node. A read that fails goes to the
  // page's failures and leaves the entry stale, read again at the next edit, with nothing read above it or whole; the
  // first failure of each entry's run of them is told, since every edit any chat makes reads again, and a server that
  // keeps failing would tell one each time; one entry's read answering leaves another entry's run as it was.
  async #readOnce(nodeId: string): Promise<boolean> {
    const started = this.state.drawn.reading();
    try {
      const { current } = this.state.shown;
      const branch = current && (await this.state.source.current.session.graphBranch(nodeId, current.paths, current.filter));
      this.state.staleEntries.delete(nodeId);
      if (current !== this.state.shown.current) return true;
      if (!branch) return current === null;
      this.state.drawn.readInto((trees) => trees.withReplaced(nodeId, branch), started);
      return true;
    } catch (cause) {
      if (!this.state.staleEntries.has(nodeId)) failures.fail(reasonOf(cause), `Reading ${nodeId} again in the Graph app's tree after an edit of the graph`);
      this.state.staleEntries.add(nodeId);
      return true;
    } finally {
      this.state.drawn.abandoned(started);
    }
  }
}

// How many files, in words.
function filesNamed(count: number): string {
  return `${count} ${count === 1 ? 'file' : 'files'}`;
}

// panelFilter is the panel's filter as one text, null until the panel has read it, rulesCounted what the panel counts
// with it (GuidancePanel.graphCounted), and source the page's session and the files it lists: the trees are read again
// when any of them changes, the first answer too when a load read them before it came, and a load under way or still to
// start reads them with it. A stage chosen while every file shows leaves the filter as it was but changes the rules
// counted, so the trees' counts are read again beside the panel's (card c77daee41733).
export function useExplorerFilter(status: LoadStatus, panelFilter: string | null, source: SessionFiles, rulesCounted = ''): ExplorerFilter {
  const latest = useRef('null');
  const readFor = useRef(`${panelFilter}\n${rulesCounted}\n${source.paths.join('\n')}`);
  const sourceNow = useRef(source);
  latest.current = panelFilter ?? 'null';
  const filesKey = source.paths.join('\n');
  if (sourceNow.current.session !== source.session || sourceNow.current.paths.join('\n') !== filesKey) sourceNow.current = source;
  const trees = useState<ExplorerTrees>(ExplorerTrees.NONE);
  const saving = useState<Saving>({ state: 'idle' });
  const [, showTrees] = trees;
  const [, showSaving] = saving;
  const drawn = useRef<DrawnEdits<ExplorerTrees> | null>(null);
  drawn.current ??= new DrawnEdits(ExplorerTrees.NONE, (shown, said) => { showTrees(shown); showSaving(said); }, carryFirstIds);
  const filter = new ExplorerFilter({
    trees,
    saving,
    drawn: drawn.current,
    shown: useRef<ReadWith | null>(null),
    panelFilter: latest,
    source: sourceNow,
    hasRead: useRef(false),
    staleEntries: useRef(new Set<string>()).current,
    readsUnderWay: useRef(new Map<string, Promise<boolean>>()).current,
    status,
  });
  useEffect(() => {
    const key = `${panelFilter}\n${rulesCounted}\n${filesKey}`;
    if (readFor.current === key) return;
    readFor.current = key;
    if (filter.hasRead && !status.loadingNow) void filter.showAgain();
  }, [panelFilter, rulesCounted, filesKey]);
  return filter;
}
