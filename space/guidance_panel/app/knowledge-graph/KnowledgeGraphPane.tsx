import { useEffect, useMemo, useRef, useState } from 'react';
import type { ExplorerEntryData, RuleOnNodeData } from '@cdd/harness/graph/graph';
import type { SessionClientGenerated } from '@cdd/space/session/session';
import { useExplorerFilter, type ExplorerFilter } from './explorer/explorer-filter';
import { useGraphLoad } from './explorer/graph-load';
import { useGraphChangesFollowed } from './explorer/graph-changes';
import { useLoadStatus, useServerProgress, type LoadStatus } from './explorer/load-status';
import { useWindowFollowing, type WindowFollowing } from './explorer/window-following';
import { idsAt, keysAbove } from './explorer/places-followed';
import { GraphView } from './graph/GraphView';
import type { NodeEditing } from './graph/node-graph-view';
import { NODE_VIEWS } from './graph/practice-node-views';
import { SiteNav } from './SiteNav';
import { PANEL_UNANSWERED, WAITING_FOR_FILES, WAITING_FOR_PANEL } from '../shared/graph/query-progress';
import { useChosenNodes, type ChosenNodes } from '../shared/files/chosen-nodes';
import type { TreeSending } from '../shared/graph/explorer-trees';
import { PanelSavingView } from '../shared/panel-saving-view';
import { useEntriesCaught } from '@cdd/harness/graph/node-view';
import { WindowSyncBar } from '../shared/sync/WindowSyncBar';
import { PaneActions, PaneSync } from '@panes-app/pane-actions';
import { api, sync } from './graph/graph-page';

// The Knowledge Graph pane: the graph of the session open in the page as a tree, whose entries offer Edit, which shows
// the node in the Node Editor pane (app/node-editor), and the tree's own edits. Every
// read names that session (session) and the files the page lists (paths), as the File Explorer's graph view does, so
// the tree shows the nodes of those files and never the session another page or chat opened on the same checkout.
// The tree follows the guidance panel: it holds the practices and patterns the panel has on (practicesOn, patternsOn), loaded
// once they are read and again when they change, and the nodes of what the panel has chosen (nodeFilter), its only filter,
// read again too when what the panel counts changes (rulesCounted), so each node's count stands beside the panel's;
// its rules and violations show only as the panel's rules are on (rulesShownOf). The node chosen is the page's (nodes), which the Content Viewer shows, so this pane draws no source.
// Every failure goes through failures.fail: shown on the page and sent once to the chat that opened it (?chat=).
// onAskPanelAgain asks the guidance panel for what it has not answered, which Retry does once the pane stopped waiting for
// it; why the panel did not answer shows on the guidance panel's error icon, never in this pane.
// onOpenViolations opens a practice's violations in the right panel, as a press on a count in the tree asks.
export function KnowledgeGraphPane({ practicesOn, patternsOn, nodeFilter, rulesCounted = '', rulesShownOf, nodes, session, paths, isListingFiles = false, onAskPanelAgain = () => undefined, onOpenViolations }: { practicesOn: string | null; patternsOn: string | null; nodeFilter: string | null; rulesCounted?: string | null; rulesShownOf: (entry: ExplorerEntryData) => RuleOnNodeData[]; nodes: ChosenNodes; session: SessionClientGenerated; paths: string[]; isListingFiles?: boolean; onAskPanelAgain?: () => void; onOpenViolations?: (practice: string) => void }) {
  const status = useLoadStatus();
  useServerProgress(status);
  const practices = practicesOn === null ? null : practicesOn.split(',').filter(Boolean);
  const filter = useExplorerFilter(status, nodeFilter, { session, paths }, rulesCounted ?? '', practices);
  const graph = useGraphLoad(filter, status, practices === null || patternsOn === null ? null : { practices, patterns: patternsOn });
  const following = useWindowFollowing(filter, nodes, session);
  // An edit made anywhere, such as by a chat, reads again the entries it changed (GraphChangesFollowed).
  useGraphChangesFollowed(session, filter);
  // The Node Editor's edits are sent as the tree's own are while this pane shows: drawn on the tree at once, with
  // Saving and Saved, then as the graph answered them (ChosenNodes.sendEditsThrough).
  // Made once for the pane and lent once, not again on every drawing of it: each edit is sent through the filter as
  // the pane last drew it.
  const drawnFilter = useRef(filter);
  drawnFilter.current = filter;
  const sending = useMemo(() => sentAndShown(drawnFilter, nodes), [nodes]);
  useEffect(() => nodes.sendEditsThrough(sending), [nodes, sending]);
  // What the person enters in the tree goes to the one place the page catches it, as what they enter in a node's view does.
  const caught = useEntriesCaught();
  const panelWait = usePanelWait(practicesOn === null || patternsOn === null || nodeFilter === null, onAskPanelAgain);
  const waitingFor = waitOf(panelWait.isWaiting, isListingFiles);
  return (
    <div className="explore-knowledge-graph">
      <div className="knowledge-graph-explorer">
        <PaneSync>
          <WindowSyncBar sync={sync} />
        </PaneSync>
        <PaneActions>
          <SiteNav canReload={!status.loading} onReload={() => void graph.load()} />
        </PaneActions>
        {panelWait.isOverdue ? (
          <p className="load-said" role="status">
            {PANEL_UNANSWERED}{' '}
            <button type="button" className="btn-refresh" onClick={panelWait.retry}>
              Retry
            </button>
          </p>
        ) : null}
        {/* Always drawn, and kept while the graph is read again, so the tree under it never moves (the person, 2026-12-17). */}
        <p className="load-said" role="status">{status.said}</p>
        {nodeFilter !== null && filter.isNothingChosen && !status.loading ? <p className="load-said" role="status">Nothing is in the chosen stages, practices and formats.</p> : null}
        <PanelSavingView saving={filter.saving} pane="Knowledge Graph" />
        <ExplorerSplit status={status} waitingFor={waitingFor} filter={filter} nodes={nodes} following={following} rulesShownOf={rulesShownOf} onOpenViolations={onOpenViolations} editing={{ views: NODE_VIEWS, api, sending, edit: (node) => void nodes.edit({ nodeId: node.node_id, name: node.name, rules: filter.trees.rulesOf(node.node_id), node }, sync), changed: (nodeId, node) => nodes.nodeChanged(nodeId, node), removed: (node) => nodes.nodeRemoved(node), caught }} />
      </div>
    </div>
  );
}

// An edit is drawn on the tree at once and as the graph answered it (ExplorerFilter.sent); the lines of the nodes chosen,
// which the Content Viewer shows and an edit may change, are read again once it answers, never the trees.
function sentAndShown(filter: { current: ExplorerFilter }, nodes: ChosenNodes): TreeSending {
  return {
    async sent(drawing, send, answered, said) {
      const answer = await filter.current.sent(drawing, send, answered, said);
      void nodes.readAgain();
      return answer;
    },
    get places() {
      return filter.current.places;
    },
  };
}

// How long the pane waits for the guidance panel's choice before it stops showing it waits: about as long as a person
// keeps their attention on a wait (Work Priority, level 3).
export const PANEL_WAIT_LIMIT_MS = 10_000;

// The pane's wait for the guidance panel's choice, while isUnanswered: overdue once it has gone on for
// PANEL_WAIT_LIMIT_MS, so a panel whose read failed or never answers leaves the pane saying so, its error shown and Retry
// offered, never waiting for good (card f85f9a81dfdc). Each wait is timed from its own start: one that ends clears the
// mark, so the next, as when another session opens, gets its whole time, and Retry asks the panel again and starts a new
// one (card c7d58f31ef90).
function usePanelWait(isUnanswered: boolean, askAgain: () => void): { isWaiting: boolean; isOverdue: boolean; retry: () => void } {
  const [round, setRound] = useState(0);
  const [isPastLimit, setPastLimit] = useState(false);
  useEffect(() => {
    setPastLimit(false);
    if (!isUnanswered) return;
    const timer = setTimeout(() => setPastLimit(true), PANEL_WAIT_LIMIT_MS);
    return () => clearTimeout(timer);
  }, [isUnanswered, round]);
  const isOverdue = isUnanswered && isPastLimit;
  const retry = () => {
    askAgain();
    setPastLimit(false);
    setRound((count) => count + 1);
  };
  return { isWaiting: isUnanswered && !isOverdue, isOverdue, retry };
}

// What the pane waits on before it can read its trees, said while it waits; empty once it waits on nothing but the read
// itself. The guidance panel's choice comes first, as the trees hold only what it chose, then the files the page lists,
// as the trees hold only their nodes (the person, 2026-12-16: "need some kind of indication when a ui is loading").
function waitOf(isPanelUnanswered: boolean, isListingFiles: boolean): string {
  if (isPanelUnanswered) return WAITING_FOR_PANEL;
  return isListingFiles ? WAITING_FOR_FILES : '';
}

// The tree of the graph, and the load view while the pane waits or reads it.
function ExplorerSplit({ status, waitingFor, filter, nodes, following, rulesShownOf, editing, onOpenViolations }: { status: LoadStatus; waitingFor: string; filter: ExplorerFilter; nodes: ChosenNodes; following: WindowFollowing; rulesShownOf: (entry: ExplorerEntryData) => RuleOnNodeData[]; editing: NodeEditing; onOpenViolations?: (practice: string) => void }) {
  const { ids, rule } = useChosenNodes(nodes, sync);
  // The trees held, which hold every node's rules, and the trees as the guidance panel shows them, which the tree draws.
  const { trees: held } = filter;
  const trees = filter.shownTrees;
  // Another window names a node without its rules, and a tree read again may hold others.
  useEffect(() => nodes.acceptRules((nodeId) => held.rulesHeldBy(nodeId)), [nodes, held, ids.join('\n')]);
  // The nodes a file holds that a pane of this page this one follows selected: marked, and the entries above them opened.
  const { placesFollowed } = following;
  const marked = [...ids, ...idsAt(trees.entries, placesFollowed)];
  const opening = keysAbove(trees.entries, placesFollowed);
  return (
    <div className="split">
      <GraphView
        trees={trees}
        loading={status.loading || waitingFor !== ''}
        loadingLabel={waitingFor || status.label}
        loadingLog={status.log}
        selectedIds={marked}
        openedFor={opening}
        activeRule={rule}
        rulesShownOf={rulesShownOf}
        onSelect={(selection, also) => void following.choose(selection, also)}
        onOpenBranch={(nodeId) => filter.openBranch(nodeId)}
        editing={editing}
        onOpenViolations={onOpenViolations}
      />
    </div>
  );
}
