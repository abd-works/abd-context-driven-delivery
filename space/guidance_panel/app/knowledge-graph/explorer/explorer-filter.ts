import { useEffect, useRef, useState, type MutableRefObject } from 'react';
import type { Held } from './held';
import type { ChangedNodeData, SessionClientGenerated } from '@cdd/space/session/session';
import { failures } from '../graph/graph-page';
import { ExplorerTrees, carryFirstIds, placeGiven } from '@cdd/harness/graph/explorer-trees';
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
  tree: NodeTree<ChangedNodeData>;
  // The panel's filter as one text.
  panelFilter: MutableRefObject<string>;
  // The session and the files the page has now.
  source: MutableRefObject<SessionFiles>;
  // The practices the guidance panel has on, by key; null until it has read them, so every practice's tree shows.
  practicesOn: MutableRefObject<string[] | null>;
  // The trees as the panel shows them, kept for the trees held, the node types and the practices they were kept to, so
  // the tree is handed the same trees until one of them changes.
  view: MutableRefObject<{ held: ExplorerTrees; key: string; shown: ExplorerTrees } | null>;
  status: LoadStatus;
}

// The trees the pane keeps and the filter they are read with: what the guidance panel has chosen, its only filter (the
// person, 2026-12-15: "you can kill this we dont need connectors any more").
export class ExplorerFilter implements ChangesShown<ChangedNodeData> {
  constructor(private readonly state: ExplorerFilterState) {
    state.tree.wantedBy(() => this.#readFor);
  }

  // The trees as the base reads them, and decides when: whole on opening and for a filter they do not hold, a branch
  // when opened, only what an edit changed after it, the counts once the trees out land.
  get tree(): NodeTree<ChangedNodeData> {
    return this.state.tree;
  }

  // What the trees are wanted read with: what the guidance panel has chosen, for the files the page lists; none while
  // nothing is chosen or no file is listed.
  get #readFor(): TreeReadWith | null {
    const wanted = this.#wanted;
    const { paths } = this.state.source.current;
    return wanted && paths.length ? { filter: wanted, paths } : null;
  }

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
    const said = await this.state.tree.readWanted();

    const wanted = this.#wanted;
    const { paths } = this.state.source.current;
    if (said.rebuiltBecause) return `The session's graph was read whole again: ${said.rebuiltBecause}`;
    if (said.filesWaiting) return `${said.filesWaiting} files are not read yet`;
    return wanted && !said.trees.length ? `The session's graph holds no node of the chosen stages, practices and formats in the ${filesNamed(paths.length)} the page lists.` : '';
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
  drawn.current ??= new DrawnEdits(ExplorerTrees.NONE, (shown, said) => { treesNow.current = shown; showTrees(shown); showSaving(said); }, carryFirstIds, page, placeGiven);
  const trees = drawn.current;
  useEffect(() => trees.joined(), [trees]);
  const practices = useRef<string[] | null>(null);
  practices.current = practicesOn;
  const tree = useRef<NodeTree<ChangedNodeData> | null>(null);
  const showAgain = useRef<() => Promise<void>>(async () => undefined);
  tree.current ??= new NodeTree<ChangedNodeData>(trees, () => treesNow.current, () => sourceNow.current.session, (reason, doing) => failures.fail(reason, doing), "the Graph app's tree", () => showAgain.current());
  const filter = new ExplorerFilter({
    treesNow,
    saving,
    drawn: drawn.current,
    tree: tree.current,
    panelFilter: latest,
    source: sourceNow,
    practicesOn: practices,
    view: useRef(null),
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
    const reading = filter.tree;
    if (!reading.hasRead) return void (isCountChanged && reading.owesCounts());
    if (reading.isReading) {
      if (isFilterChanged) reading.owesTrees();
      return void (isCountChanged && reading.owesCounts());
    }
    if (isFilterChanged && !reading.holdsWanted) return void filter.showAgain();
    if (isCountChanged) void reading.countAgain();
  }, [panelFilter, rulesCounted, filesKey]);
  return filter;
}
