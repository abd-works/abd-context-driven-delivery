import { useEffect, useRef, useState, type MutableRefObject } from 'react';
import type { Held } from './held';
import { reasonOf } from '@cdd/cdd-page-failures';
import type { ChangedNodeData, SessionClientGenerated } from '@cdd/space/session/session';
import { failures } from '../graph/graph-page';
import { ExplorerTrees, carryFirstIds } from '@cdd/harness/graph/explorer-trees';
import { DrawnEdits, type PageSending, type Saving } from '@cdd/harness/graph/drawn-edits';
import { NodeTree, type TreeReadWith } from '@cdd/harness/graph/node-tree';
import type { ChangesShown } from '@cdd/harness/graph/graph-changes-followed';
import type { LoadStatus } from './load-status';

// What the guidance panel's selection narrows every view of the graph to (session.graph_filter); null when no
// node is in it.
type PanelFilter = Record<string, string[]> | null;

// Where the trees are read from: the session open in the page, named in every call, so a call never reads the session
// another page or chat opened on the same checkout, and the files the page lists, the only ones whose nodes it shows.
export interface SessionFiles {
  session: SessionClientGenerated;
  paths: string[];
}

interface ExplorerFilterState {
  // The trees shown: those last read, with every edit sent since drawn on them, as DrawnEdits last showed them, before the
  // page draws them again, so a read that ends after the render that began it reads the trees held now, not those that
  // render began with (card 5c5f30da9cce).
  treesNow: MutableRefObject<ExplorerTrees>;
  // What the pane says of the edits sent: Saving, Saved, or why one failed.
  saving: Held<Saving>;
  drawn: DrawnEdits<ExplorerTrees>;
  // The trees as the base reads them: whole on opening, a branch when opened, only what an edit changed after it.
  tree: NodeTree;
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
  // How many reads of the trees are out, and whether the counts are to be read again once the last of them lands: a
  // change of what is counted while trees are read may reach the server after their read did (card 5c5f30da9cce).
  treesOut: MutableRefObject<number>;
  countsOwed: MutableRefObject<boolean>;
  // Whether the filter or the files changed while trees were read: that read may have asked before the change, so once
  // the last read lands the trees are read again unless they hold what is chosen then.
  treesOwed: MutableRefObject<boolean>;
  status: LoadStatus;
}

// The trees the pane keeps and the filter they are read with: what the guidance panel has chosen, its only filter (the
// person, 2026-12-15: "you can kill this we dont need connectors any more").
export class ExplorerFilter implements ChangesShown {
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
    const current = this.state.tree.shown;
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
    return this.state.tree.shown !== null && practices.every((practice) => held.includes(practice));
  }

  get saving(): Saving {
    return this.state.saving[0];
  }

  // How the tree sends an edit: drawn on the trees at once, and on every other pane of the page, then as its answer says
  // the graph holds it (DrawnEdits), with what the answer said beside Saved. The trees are not read again: the answer
  // names the nodes the edit made and changed, and the call that follows the session's edits reads the entries any edit
  // changed (GraphChangesFollowed), where a whole read after every edit took 10-18 s on this repository's graph (card
  // dd2a52877138).
  get sending(): DrawnEdits<ExplorerTrees> {
    return this.state.drawn;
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
      if (this.state.treesOut.current === 0) this.#readOwed();
    }
  }

  async #shown(): Promise<string> {
    for (;;) {
      const asked = this.state.panelFilter.current;
      const { paths } = this.state.source.current;
      const wanted = JSON.parse(asked) as PanelFilter;
      const readWith: TreeReadWith | null = wanted && paths.length ? { filter: this.#readWith(wanted, paths), paths } : null;
      const said = await this.state.tree.read(readWith, () => asked === this.state.panelFilter.current && paths === this.state.source.current.paths);
      if (!said) continue;
      if (said.rebuiltBecause) return `The session's graph was read whole again: ${said.rebuiltBecause}`;
      if (said.filesWaiting) return `${said.filesWaiting} files are not read yet`;
      return wanted && !said.trees.length ? `The session's graph holds no node of the chosen stages, practices and formats in the ${filesNamed(paths.length)} the page lists.` : '';
    }
  }

  // The filter the trees are read with for wanted: wanted itself, but for its node types while the trees held were read
  // for the same files with the same filter beside them, which become every type either read, so a stage turned off
  // and on again finds its nodes held.
  #readWith(wanted: Record<string, string[]>, paths: string[]): Record<string, string[]> {
    const current = this.state.tree.shown;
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
      const current = this.state.tree.shown;
      const nodeIds = this.trees.nodeIds;
      if (!current || !nodeIds.length) return;
      const started = this.state.drawn.reading();
      try {
        const totals = await this.state.source.current.session.graphViolationTotals(nodeIds);
        if (this.state.treesOut.current > 0) return this.owesCounts();
        if (current !== this.state.tree.shown) continue;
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
  // Whether trees are being read now.
  get isReadingTrees(): boolean {
    return this.state.treesOut.current > 0;
  }

  // Asks for the trees to be read again once the reads out land, unless they hold what is chosen then.
  owesTrees(): void {
    this.state.treesOwed.current = true;
  }

  // Once the last read of the trees lands: the trees owed, else the counts owed, since a read of the trees reads the
  // counts after it.
  #readOwed(): void {
    const isTreesOwed = this.state.treesOwed.current;
    this.state.treesOwed.current = false;
    if (isTreesOwed && !this.holdsWhatIsChosen) void this.showAgain();
    else if (this.state.countsOwed.current) void this.countAgain();
  }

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

  // A node opened for the first time: its branch, read by the base tree.
  async openBranch(nodeId: string): Promise<void> {
    await this.state.tree.openBranch(nodeId);
  }

  // The entries showing the nodes an edit changed are read again by the base tree, never the trees whole.
  async changedAt(changed: ChangedNodeData[]): Promise<void> {
    await this.state.tree.changedAt(changed);
  }

  async rootsChanged(): Promise<void> {
    await this.state.tree.rootsChanged();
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
// again, never the trees (card 23e0d20ab2a5). A load still to start reads the trees with the newest filter; a change while
// trees are read has them read again once the read lands, unless they hold what is chosen then.
// The trees join the page's sending (page) while the pane shows, so an edit made in any pane of the page is drawn on them.
export function useExplorerFilter(status: LoadStatus, panelFilter: string | null, source: SessionFiles, page: PageSending<ExplorerTrees>, rulesCounted = '', practicesOn: string[] | null = null): ExplorerFilter {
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
  drawn.current ??= new DrawnEdits(ExplorerTrees.NONE, (shown, said) => { treesNow.current = shown; showTrees(shown); showSaving(said); }, carryFirstIds, page);
  const trees = drawn.current;
  useEffect(() => trees.joined(), [trees]);
  const practices = useRef<string[] | null>(null);
  practices.current = practicesOn;
  const tree = useRef<NodeTree | null>(null);
  const showAgain = useRef<() => Promise<void>>(async () => undefined);
  tree.current ??= new NodeTree(trees, () => treesNow.current, () => sourceNow.current.session, (reason, doing) => failures.fail(reason, doing), "the Graph app's tree", () => showAgain.current());
  const filter = new ExplorerFilter({
    treesNow,
    saving,
    drawn: drawn.current,
    tree: tree.current,
    panelFilter: latest,
    source: sourceNow,
    hasRead: useRef(false),
    practicesOn: practices,
    view: useRef(null),
    treesOut: useRef(0),
    countsOwed: useRef(false),
    treesOwed: useRef(false),
    status,
  });
  showAgain.current = async () => {
    if (!filter.isNothingChosen) await filter.showAgain();
  };
  useEffect(() => {
    const read = { filter: `${panelFilter}\n${filesKey}`, counted: rulesCounted };
    const isFilterChanged = readFor.current.filter !== read.filter;
    const isCountChanged = readFor.current.counted !== read.counted;
    readFor.current = read;
    if (!filter.hasRead) return void (isCountChanged && filter.owesCounts());
    if (filter.isReadingTrees) {
      if (isFilterChanged) filter.owesTrees();
      return void (isCountChanged && filter.owesCounts());
    }
    if (isFilterChanged && !filter.holdsWhatIsChosen) return void filter.showAgain();
    if (isCountChanged) void filter.countAgain();
  }, [panelFilter, rulesCounted, filesKey]);
  return filter;
}
