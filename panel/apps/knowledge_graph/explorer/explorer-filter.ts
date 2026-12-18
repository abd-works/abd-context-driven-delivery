import { useEffect, useRef, useState, type MutableRefObject } from 'react';
import type { Held } from './held';
import type { ChangedNodeData, SessionClientGenerated } from '@cdd/space/session/session';
import { failures } from '@guidance-panel/shared/page-failures';
import type { ExplorerTrees } from '@cdd/harness/graph/explorer-trees';
import type { DrawnEdits, Saving } from '@cdd/harness/graph/drawn-edits';
import type { NodeTree } from '@cdd/harness/graph/node-tree';
import type { TreePane } from '@cdd/harness/graph/tree-panes';
import { OpenNodesShown, type OpenNodesSent, type OpenNodesTree } from '@cdd/harness/graph/open-nodes';
import type { TreeReadSaid, TreeReadWith } from '@cdd/harness/graph/tree-reading';
import type { LoadStatus } from './load-status';
import { sync } from '../graph/graph-page';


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
  // What the pane says of the edits sent: Saving, Saved, or why one failed.
  saving: Held<Saving>;
  // The page's tree as the base reads it: whole on opening, a branch when opened, only what an edit changed after it; it
  // holds the trees shown, those last read with every edit sent since drawn on them, and lives on in the page while the
  // pane is off (FilesPage.tree).
  tree: NodeTree<ChangedNodeData>;
  // The panel's filter as one text.
  panelFilter: MutableRefObject<string>;
  // The session and the files the page has now.
  source: MutableRefObject<SessionFiles>;
  // The practices the guidance panel has on, by key; null until it has read them, so every practice's tree shows.
  practicesOn: MutableRefObject<string[] | null>;
  // The patterns the guidance panel lays over the graph; null until it has read them.
  patternsOn: MutableRefObject<string | null>;
  // What the guidance panel counts on the trees (GuidancePanel.graphCounted).
  rulesCounted: MutableRefObject<string>;
  // The trees as the panel shows them, kept for the trees held, the node types and the practices they were kept to, so
  // the tree is handed the same trees until one of them changes.
  view: MutableRefObject<{ held: ExplorerTrees; key: string; shown: ExplorerTrees } | null>;
  // The entries the pane shows open, kept by the session for the Knowledge Graph's page (OpenNodesShown).
  openNodes: OpenNodesShown;
  status: LoadStatus;
}

// The page the session keeps the Knowledge Graph's open nodes for (OpenNodes, harness/graph/open_nodes.py).
const KNOWLEDGE_GRAPH_PAGE = 'knowledge-graph';

// The trees the pane keeps and the filter they are read with: what the guidance panel has chosen, its only filter (the
// person, 2026-12-15: "you can kill this we dont need connectors any more").
export class ExplorerFilter {
  constructor(private readonly state: ExplorerFilterState) {}

  // The trees as the base reads them, and decides when: whole on opening and for a filter they do not hold, a branch
  // when opened, only what an edit changed after it, the counts once the trees out land.
  get tree(): NodeTree<ChangedNodeData> {
    return this.state.tree;
  }

  // What the trees are wanted read with: what the guidance panel has chosen, for the files the page lists, holding the
  // practices it has on, with the patterns it lays over the graph; none until the panel has read its practices and
  // patterns, so nothing is read before it answers, and none while no file is listed.
  get wanted(): TreeReadWith | null {
    const wanted = this.#wanted;
    const { paths } = this.state.source.current;
    const practices = this.state.practicesOn.current;
    const patterns = this.state.patternsOn.current;
    if (!paths.length || practices === null || patterns === null) return null;
    // Nothing chosen keeps the trees as they were read, under the pane's word that nothing is chosen, reading none.
    if (!wanted) return this.state.tree.shown;
    return { filter: wanted, paths, answeredFor: patterns, practices };
  }

  // The trees held: those last read, with the widest node types read since, and every edit sent since drawn on them.
  get trees(): ExplorerTrees {
    return this.state.tree.trees;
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
    return this.state.tree.drawn;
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
  async show(reading: Promise<TreeReadSaid> = this.state.tree.readWanted()): Promise<string> {
    const said = await reading;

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

  // A whole read of the trees the base makes (reading), for a change of the filter or of the graph, shown as the pane
  // reading until it answers (the person, 2026-12-16: "need some kind of indication when a ui is loading"); what the read
  // said, such as that the graph holds no node for the choice, or its failure is shown in the pane.
  async showAgain(reading: Promise<TreeReadSaid>): Promise<void> {
    this.state.status.begin(this.readingLabel);
    try {
      this.state.status.say(await this.show(reading));
    } catch (cause) {
      this.state.status.failed(cause, 'Reading the trees of the Knowledge Graph app');
    } finally {
      this.state.status.end();
    }
  }

  // The entries the pane shows open (OpenNodesShown), which open, close and read their branches themselves.
  get openNodes(): OpenNodesShown {
    return this.state.openNodes;
  }
}

// How many files, in words.
function filesNamed(count: number): string {
  return `${count} ${count === 1 ? 'file' : 'files'}`;
}

// The entries the Knowledge Graph's pane shows open, kept by the session for its page; those a person opens and closes
// are handed to the Knowledge Graph's window, which hands them to the windows synced with it (card 1a0d457442ba).
export function knowledgeGraphOpenNodes(tree: () => OpenNodesTree, session: () => OpenNodesSent): OpenNodesShown {
  return new OpenNodesShown(KNOWLEDGE_GRAPH_PAGE, tree, session, (reason, doing) => failures.fail(reason, doing), undefined, () => sync);
}

// panelFilter is the panel's filter as one text, null until the panel has read it, rulesCounted what the panel counts
// with it (GuidancePanel.graphCounted), source the page's session and the files it lists, tree the page's tree
// (FilesPage.tree), practicesOn the practices the panel has on, by key, and patternsOn the patterns it lays over the
// graph, each null until it has read them. The pane joins the page's tree while it is drawn, which PanesView does only
// while it is on, saying what it wants and counts at each render, and the base decides what to read
// (NodeTree.wantChecked): nothing before the panel answered; a change the trees held already answer, such as a stage or a
// practice turned off, or turned on again, is shown by keeping them to it in the page, with no read; any other change of
// the filter, the practices, the patterns or the files reads the trees again in place; a change of what the panel counts
// alone reads the counts again, never the trees (card 23e0d20ab2a5). A change while trees are read has them read again
// once the read lands, unless they hold what is wanted then. Turned off, the pane leaves the tree, which lives on in the
// page and keeps the edits it misses; turned on again, it reads only what they changed.
export function useExplorerFilter(status: LoadStatus, panelFilter: string | null, source: SessionFiles, tree: NodeTree<ChangedNodeData>, rulesCounted = '', practicesOn: string[] | null = null, patternsOn: string | null = null): ExplorerFilter {
  const latest = useRef('null');
  const filesKey = source.paths.join('\n');
  const sourceNow = useRef(source);
  latest.current = panelFilter ?? 'null';
  if (sourceNow.current.session !== source.session || sourceNow.current.paths.join('\n') !== filesKey) sourceNow.current = source;
  const saving = useState<Saving>(() => tree.drawn.saving);
  const [, showTrees] = useState<ExplorerTrees>(() => tree.trees);
  const [, showSaving] = saving;
  const practices = useRef<string[] | null>(null);
  practices.current = practicesOn;
  const patterns = useRef<string | null>(null);
  patterns.current = patternsOn;
  const counted = useRef(rulesCounted);
  counted.current = rulesCounted;
  const treeNow = useRef(tree);
  treeNow.current = tree;
  // The pane as it joins the page's tree, made once, with the entries it shows open, kept for the Knowledge Graph's page.
  const pane = useRef<TreePane | null>(null);
  pane.current ??= {
    wanted: () => filterNow.current.wanted,
    counted: () => counted.current,
    readsWhole: (reading) => filterNow.current.showAgain(reading),
    shows: (trees, said) => {
      showTrees(trees);
      showSaving(said);
    },
    failed: (reason, doing) => failures.fail(reason, doing),
    openNodes: knowledgeGraphOpenNodes(() => treeNow.current, () => sourceNow.current.session),
  };
  const filter: ExplorerFilter = new ExplorerFilter({
    saving,
    tree,
    panelFilter: latest,
    source: sourceNow,
    practicesOn: practices,
    patternsOn: patterns,
    rulesCounted: counted,
    view: useRef(null),
    openNodes: pane.current.openNodes!,
    status,
  });
  const filterNow = useRef<ExplorerFilter>(filter);
  filterNow.current = filter;
  const joined = pane.current;
  useEffect(() => tree.joinedBy(joined).leave, [tree, joined]);
  useEffect(() => tree.wantChecked());
  return filter;
}
