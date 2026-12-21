import { useEffect, useRef, useState, type MutableRefObject } from 'react';
import type { Held } from './held';
import type { ChangedNodeData, SessionClientGenerated } from '../../../../space/session/web/generated/session';
import { failures } from '@guidance-panel/shared/page-failures';
import { TreesKept, type ExplorerTrees } from '@cdd/harness/graph/explorer-trees';
import type { DrawnEdits, Saving } from '@cdd/harness/graph/drawn-edits';
import type { NodeTree } from '@cdd/harness/graph/node-tree';
import type { TreePane } from '@cdd/harness/graph/tree-panes';
import { OpenNodesShown, type OpenNodesSent, type OpenNodesTree } from '@cdd/harness/graph/open-nodes';
import type { TreeReadWith } from '@cdd/harness/graph/tree-reading';
import { PanelFilter, TreeReadsShown, treesWantedWith } from '@cdd/harness/graph/tree-read-shown';
import { readStatusOf, type LoadStatus } from './load-status';
import { sync } from '../graph/graph-page';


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
  // The patterns the guidance panel lays over the graph; null until it has read them.
  patternsOn: MutableRefObject<string | null>;
  // What the guidance panel counts on the trees (GuidancePanel.graphCounted).
  rulesCounted: MutableRefObject<string>;
  // The trees as the panel shows them, kept to its node types and the practices it has on (TreesKept), which the
  // practices are said to as the panel draws them.
  kept: TreesKept;
  // The entries the pane shows open, kept by the session for the Knowledge Graph's page (OpenNodesShown).
  openNodes: OpenNodesShown;
  // The whole reads of the trees as the pane shows them: reading, then what each said or its failure (TreeReadsShown).
  reads: TreeReadsShown;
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

  // What the trees are wanted read for: the practices the panel has on, with the patterns it lays over the graph; none
  // until the panel has read its practices and patterns, so nothing is read before it answers, and the trees as they
  // were read while nothing is chosen. What it chose of stages, formats and files is kept to in the page (shownTrees),
  // so pressing one reads nothing (card 9b39e3b56078).
  get wanted(): TreeReadWith | null {
    const chosen = { patterns: this.state.patternsOn.current, practices: this.state.kept.practices, isNothingChosen: this.#panelFilter.isNothingChosen };
    return treesWantedWith(chosen, this.state.tree.shown);
  }

  // The trees held: those last read, with the widest node types read since, and every edit sent since drawn on them.
  get trees(): ExplorerTrees {
    return this.state.tree.trees;
  }

  // The trees as the tree draws them: those held, kept to what the guidance panel chose and the practices it has on, in
  // the base, with no read (TreesKept); none while nothing is chosen.
  get shownTrees(): ExplorerTrees {
    return this.state.kept.of(this.trees, this.#panelFilter.chosen);
  }

  get #panelFilter(): PanelFilter {
    return new PanelFilter(this.state.panelFilter.current);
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
    return this.#panelFilter.isNothingChosen;
  }

  // The whole reads of the trees as the pane shows them (TreeReadsShown): the base's, for a change of the filter or of the
  // graph, and the person's Force reload.
  get reads(): TreeReadsShown {
    return this.state.reads;
  }

  // The pane's Force reload: the trees read whole again when the person asks, each branch the trees held read again with
  // them and put in its place before the trees are shown, so no entry the person opened closes (card 23e0d20ab2a5). When
  // else they are read, the base decides (NodeTree.wantChecked); a return to the window reads nothing (card e7d15976627e).
  reload(): Promise<void> {
    return this.state.reads.shown(this.state.tree.readWanted());
  }

  // The entries the pane shows open (OpenNodesShown), which open, close and read their branches themselves.
  get openNodes(): OpenNodesShown {
    return this.state.openNodes;
  }
}

// The entries the Knowledge Graph's pane shows open, kept by the session for its page; those a person opens and closes
// are handed to the Knowledge Graph's window, which hands them to the windows synced with it (card 1a0d457442ba).
export function knowledgeGraphOpenNodes(tree: () => OpenNodesTree, session: () => OpenNodesSent): OpenNodesShown {
  return new OpenNodesShown(KNOWLEDGE_GRAPH_PAGE, tree, session, (reason, doing) => failures.fail(reason, doing), undefined, () => sync);
}

// panelFilter is the panel's filter as one text, null until the panel has read it, rulesCounted what the panel counts
// with it (GuidancePanel.graphCounted), source the page's session and the files it lists, tree the page's tree
// (FilesPage.tree), practicesOn the practices the panel has on, as the one text it keeps them as, and patternsOn the patterns it lays over the
// graph, each null until it has read them. The pane joins the page's tree while it is drawn, which PanesView does only
// while it is on, saying what it wants and counts at each render, and the base decides what to read
// (NodeTree.wantChecked): nothing before the panel answered; a change the trees held already answer, such as a stage or a
// practice turned off, or turned on again, is shown by keeping them to it in the page, with no read; any other change of
// the filter, the practices, the patterns or the files reads the trees again in place; a change of what the panel counts
// alone reads the counts again, never the trees (card 23e0d20ab2a5). A change while trees are read has them read again
// once the read lands, unless they hold what is wanted then. Turned off, the pane leaves the tree, which lives on in the
// page and keeps the edits it misses; turned on again, it reads only what they changed.
export function useExplorerFilter(status: LoadStatus, panelFilter: string | null, source: SessionFiles, tree: NodeTree<ChangedNodeData>, rulesCounted = '', practicesOn: string | null = null, patternsOn: string | null = null): ExplorerFilter {
  const latest = useRef('null');
  const filesKey = source.paths.join('\n');
  const sourceNow = useRef(source);
  latest.current = panelFilter ?? 'null';
  if (sourceNow.current.session !== source.session || sourceNow.current.paths.join('\n') !== filesKey) sourceNow.current = source;
  const saving = useState<Saving>(() => tree.drawn.saving);
  const [, showTrees] = useState<ExplorerTrees>(() => tree.trees);
  const [, showSaving] = saving;
  const patterns = useRef<string | null>(null);
  patterns.current = patternsOn;
  const counted = useRef(rulesCounted);
  counted.current = rulesCounted;
  const treeNow = useRef(tree);
  treeNow.current = tree;
  // The pane as it joins the page's tree, made once, with the entries it shows open, kept for the Knowledge Graph's page.
  const pane = useRef<TreePane | null>(null);
  const statusNow = useRef(status);
  statusNow.current = status;
  const reads = useRef<TreeReadsShown | null>(null);
  const kept = useRef<TreesKept | null>(null);
  (kept.current ??= new TreesKept()).practicesShown(practicesOn);
  reads.current ??= new TreeReadsShown(readStatusOf(() => statusNow.current), () => ({ isChosen: latest.current !== 'null' }));
  pane.current ??= {
    wanted: () => filterNow.current.wanted,
    counted: () => counted.current,
    readsWhole: (reading) => filterNow.current.reads.shown(reading),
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
    patternsOn: patterns,
    rulesCounted: counted,
    kept: kept.current,
    openNodes: pane.current.openNodes!,
    reads: reads.current,
  });
  const filterNow = useRef<ExplorerFilter>(filter);
  filterNow.current = filter;
  const joined = pane.current;
  useEffect(() => tree.joinedBy(joined).leave, [tree, joined]);
  useEffect(() => tree.wantChecked());
  return filter;
}
