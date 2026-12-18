import { useEffect, useRef, useState, type MutableRefObject } from 'react';
import type { Held } from './held';
import { reasonOf } from '@cdd/cdd-page-failures';
import type { ChangedNodeData, SessionClientGenerated } from '@cdd/space/session/session';
import { failures } from '../graph/graph-page';
import { ExplorerTrees, carryFirstIds, type TreeDrawing, type TreeSending } from '../../shared/graph/explorer-trees';
import { DrawnEdits, type AnswerSaid, type NodePlaces, type Saving } from '@cdd/harness/graph/drawn-edits';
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
  // The trees shown: those last read, with every edit sent since drawn on them, as DrawnEdits last showed them, before the
  // page draws them again, so a read that ends after the render that began it reads the trees held now, not those that
  // render began with (card 5c5f30da9cce).
  treesNow: MutableRefObject<ExplorerTrees>;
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
  // The practices the guidance panel has on, by key; null until it has read them, so every practice's tree shows.
  practicesOn: MutableRefObject<string[] | null>;
  // The trees as the panel shows them, kept for the trees held, the node types and the practices they were kept to, so
  // the tree is handed the same trees until one of them changes.
  view: MutableRefObject<{ held: ExplorerTrees; key: string; shown: ExplorerTrees } | null>;
  // The entries whose last read again after an edit failed: each is read again at the next edit, though that edit does
  // not name it, until a read of it answers or the trees are read whole, and each entry's run of failures is told once,
  // as the call that follows the edits tells its own (GraphChangesFollowed).
  staleEntries: Set<string>;
  // The read again of each entry under way, so two entries that walk up to the same entry above them read it once.
  readsUnderWay: Map<string, Promise<boolean>>;
  // How many reads of the trees are out, and whether the counts are to be read again once the last of them lands: a
  // change of what is counted while trees are read may reach the server after their read did (card 5c5f30da9cce).
  treesOut: MutableRefObject<number>;
  countsOwed: MutableRefObject<boolean>;
  status: LoadStatus;
}

// The trees the pane keeps and the filter they are read with: what the guidance panel has chosen, its only filter (the
// person, 2026-12-15: "you can kill this we dont need connectors any more").
export class ExplorerFilter implements TreeSending, ChangesShown {
  constructor(private readonly state: ExplorerFilterState) {}

  // The trees held: those last read, with the widest node types read since, and every edit sent since drawn on them.
  get trees(): ExplorerTrees {
    return this.state.treesNow.current;
  }

  // The trees as the tree draws them: those held, kept to the node types the guidance panel shows and the practices it
  // has on, in the page, with no read (ExplorerTrees.keptTo).
  get shownTrees(): ExplorerTrees {
    const held = this.trees;
    const types = this.#wanted?.types ?? [];
    const practices = this.state.practicesOn.current;
    const key = `${types.join(',')};${practices?.join(',') ?? ''}`;
    const { view } = this.state;
    if (view.current?.held !== held || view.current.key !== key) view.current = { held, key, shown: held.keptTo(types, practices) };
    return view.current.shown;
  }

  // What the guidance panel has chosen; null when no node is in it.
  get #wanted(): PanelFilter {
    return JSON.parse(this.state.panelFilter.current) as PanelFilter;
  }

  // Whether the trees held already have every node the panel's choice shows, so it is shown by keeping them to it in
  // the page, with no read: read for the same files and with the same filter but for the node types, which held every
  // type or each of the types now chosen.
  get holdsWhatIsChosen(): boolean {
    const { current } = this.state.shown;
    const wanted = this.#wanted;
    if (!current || !wanted || current.paths.join('\n') !== this.state.source.current.paths.join('\n')) return false;
    if (!isSameBesideTypes(current.filter, wanted)) return false;
    const held = typesOf(current.filter);
    return held.length === 0 || (typesOf(wanted).length > 0 && typesOf(wanted).every((type) => held.includes(type)));
  }

  // Whether the trees held have the root of each practice of practices, so the panel turning practices on and off
  // shows them by keeping the trees to them in the page, with no read.
  holdsPractices(practices: string[]): boolean {
    const held = this.trees.practicesHeld;
    return this.state.shown.current !== null && practices.every((practice) => held.includes(practice));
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

  // Where the graph names each node the trees show now, kept by the trees' sending (NodePlaces).
  get places(): NodePlaces {
    return this.state.drawn.places;
  }

  // Whether no node is in what the guidance panel has chosen.
  get isNothingChosen(): boolean {
    return this.state.panelFilter.current === 'null';
  }

  // Reads the trees the filter keeps, of the page's session for the files the page lists, again when either changed while
  // they were read, in place of the trees held: the roots, and every branch the trees held is read again with them, each
  // put in its place before the trees are shown, so no entry the person opened closes or opens again one level at a
  // time (card 23e0d20ab2a5). Answers what the read said of the session's graph: why it was read whole again, or how many
  // of the files listed it has not read yet, empty when neither.
  async show(): Promise<string> {
    this.state.hasRead.current = true;
    this.state.treesOut.current += 1;
    try {
      return await this.#shown();
    } finally {
      this.state.treesOut.current -= 1;
      if (this.state.treesOut.current === 0 && this.state.countsOwed.current) void this.countAgain();
    }
  }

  async #shown(): Promise<string> {
    for (;;) {
      const started = this.state.drawn.reading();
      try {
        const asked = this.state.panelFilter.current;
        const { session, paths } = this.state.source.current;
        const wanted = JSON.parse(asked) as PanelFilter;
        const readWith = wanted && paths.length ? this.#readWith(wanted, paths) : null;
        const answered = readWith ? await session.graphTrees(paths, readWith) : null;
        const { trees, rebuiltBecause } = treesAnswered(answered);
        const branches = readWith ? await Promise.all(this.trees.branchesHeld.map((nodeId) => session.graphBranch(nodeId, paths, readWith))) : [];
        if (asked !== this.state.panelFilter.current || paths !== this.state.source.current.paths) continue;
        this.state.shown.current = readWith && { filter: readWith, paths };
        this.state.drawn.read(branches.reduce((read, branch) => (branch ? read.withBranch(branch) : read), new ExplorerTrees(trees)), started);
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

  // The filter the trees are read with for wanted: wanted itself, but for its node types while the trees held were read
  // for the same files with the same filter beside them, which become every type either read, so a stage turned off
  // and on again finds its nodes held.
  #readWith(wanted: Record<string, string[]>, paths: string[]): Record<string, string[]> {
    const { current } = this.state.shown;
    if (!current || current.paths.join('\n') !== paths.join('\n') || !isSameBesideTypes(current.filter, wanted)) return wanted;
    const held = typesOf(current.filter);
    const chosen = typesOf(wanted);
    if (!held.length || !chosen.length) {
      const { types: _types, ...beside } = wanted;
      return beside as Record<string, string[]>;
    }
    return chosen.every((type) => held.includes(type)) ? (current.filter as Record<string, string[]>) : { ...wanted, types: [...chosen, ...held.filter((type) => !chosen.includes(type))] };
  }

  // Reads again how many violations each entry held counts, and draws them on the trees held, never reading the trees:
  // what Rules turned on or off, or a check of the rules that ended, changes (the person, 2026-12-17: "it should not
  // redraw the tree just the violation counts"). While trees are read, the counts are read once the last read lands,
  // since that read may have been asked before the change; counts answered for trees another read has replaced since
  // are read again for the trees held then, never dropped with none after (card 5c5f30da9cce).
  async countAgain(): Promise<void> {
    if (this.state.treesOut.current > 0) {
      this.owesCounts();
      return;
    }
    this.state.countsOwed.current = false;
    for (;;) {
      const { current } = this.state.shown;
      const nodeIds = this.trees.nodeIds;
      if (!current || !nodeIds.length) return;
      const started = this.state.drawn.reading();
      try {
        const totals = await this.state.source.current.session.graphViolationTotals(nodeIds);
        if (this.state.treesOut.current > 0) return this.owesCounts();
        if (current !== this.state.shown.current) continue;
        this.state.drawn.readInto((trees) => trees.withTotals(totals ?? {}), started);
        return;
      } catch (cause) {
        failures.fail(reasonOf(cause), "Reading again the violations counted in the Graph app's tree");
        return;
      } finally {
        this.state.drawn.abandoned(started);
      }
    }
  }

  // The counts are to be read again once the reads of the trees out now have landed, or by the next read when none is
  // out, such as a change of what is counted while the graph loads.
  owesCounts(): void {
    this.state.countsOwed.current = true;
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

// The node types filter keeps nodes of; none, every type, when it names none.
function typesOf(filter: Record<string, unknown>): string[] {
  return (filter.types as string[] | undefined) ?? [];
}

// Whether two filters keep the same nodes but for their node types.
function isSameBesideTypes(one: Record<string, unknown>, other: Record<string, unknown>): boolean {
  const { types: _one, ...oneBeside } = one;
  const { types: _other, ...otherBeside } = other;
  return JSON.stringify(sortedKeys(oneBeside)) === JSON.stringify(sortedKeys(otherBeside));
}

function sortedKeys(filter: Record<string, unknown>): [string, unknown][] {
  return Object.entries(filter).sort(([one], [other]) => one.localeCompare(other));
}

// How many files, in words.
function filesNamed(count: number): string {
  return `${count} ${count === 1 ? 'file' : 'files'}`;
}

// panelFilter is the panel's filter as one text, null until the panel has read it, rulesCounted what the panel counts
// with it (GuidancePanel.graphCounted), source the page's session and the files it lists, and practicesOn the practices
// the panel has on, by key, null until it has read them. A change of the filter the trees held already answer, such as
// a stage turned off, or turned on again, is shown by keeping them to it in the page, with no read; any other change of
// the filter or the files reads the trees again in place; a change of what the panel counts alone reads the counts
// again, never the trees (card 23e0d20ab2a5). A load under way or still to start reads the trees with the newest filter.
export function useExplorerFilter(status: LoadStatus, panelFilter: string | null, source: SessionFiles, rulesCounted = '', practicesOn: string[] | null = null): ExplorerFilter {
  const latest = useRef('null');
  const filesKey = source.paths.join('\n');
  const readFor = useRef({ filter: `${panelFilter}\n${filesKey}`, counted: rulesCounted });
  const sourceNow = useRef(source);
  latest.current = panelFilter ?? 'null';
  if (sourceNow.current.session !== source.session || sourceNow.current.paths.join('\n') !== filesKey) sourceNow.current = source;
  const saving = useState<Saving>({ state: 'idle' });
  const [, showTrees] = useState<ExplorerTrees>(ExplorerTrees.NONE);
  const [, showSaving] = saving;
  const drawn = useRef<DrawnEdits<ExplorerTrees> | null>(null);
  const treesNow = useRef<ExplorerTrees>(ExplorerTrees.NONE);
  drawn.current ??= new DrawnEdits(ExplorerTrees.NONE, (shown, said) => { treesNow.current = shown; showTrees(shown); showSaving(said); }, carryFirstIds);
  const practices = useRef<string[] | null>(null);
  practices.current = practicesOn;
  const filter = new ExplorerFilter({
    treesNow,
    saving,
    drawn: drawn.current,
    shown: useRef<ReadWith | null>(null),
    panelFilter: latest,
    source: sourceNow,
    hasRead: useRef(false),
    practicesOn: practices,
    view: useRef(null),
    staleEntries: useRef(new Set<string>()).current,
    readsUnderWay: useRef(new Map<string, Promise<boolean>>()).current,
    treesOut: useRef(0),
    countsOwed: useRef(false),
    status,
  });
  useEffect(() => {
    const read = { filter: `${panelFilter}\n${filesKey}`, counted: rulesCounted };
    const isFilterChanged = readFor.current.filter !== read.filter;
    const isCountChanged = readFor.current.counted !== read.counted;
    readFor.current = read;
    if (!filter.hasRead || status.loadingNow) return void (isCountChanged && filter.owesCounts());
    if (isFilterChanged && !filter.holdsWhatIsChosen) return void filter.showAgain();
    if (isCountChanged) void filter.countAgain();
  }, [panelFilter, rulesCounted, filesKey]);
  return filter;
}
