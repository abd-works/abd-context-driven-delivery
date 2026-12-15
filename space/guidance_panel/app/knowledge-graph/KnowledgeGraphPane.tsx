import { useEffect, useState } from 'react';
import { useExplorerFilter, type ExplorerFilter } from './explorer/explorer-filter';
import { useGraphLoad, type GraphLoad } from './explorer/graph-load';
import { useLoadStatus, useServerProgress, type LoadStatus } from './explorer/load-status';
import { useOverlays, type Overlays } from './explorer/overlays';
import { useWindowFollowing, type WindowFollowing } from './explorer/window-following';
import { FilterBar } from './filter/FilterBar';
import { FilterView } from './filter/FilterView';
import { GraphView } from './graph/GraphView';
import type { NodeEditing } from './graph/node-graph-view';
import { NodeGraphViews } from './graph/node-graph-views';
import { NodeEditorView } from './graph/node-editor-view';
import { registerStoriesNodeViews } from '@stories-client/stories-node-views';
import { SiteNav } from './SiteNav';
import { useChosenNodes, type ChosenNodes } from '../shared/files/chosen-nodes';
import { WindowSyncBar } from '../shared/sync/WindowSyncBar';
import { api, sync } from './graph/graph-page';

// The node views each practice registers, so the explorer draws and edits a node with its practice's generated parts.
const NODE_VIEWS = registerStoriesNodeViews(new NodeGraphViews());

// The Knowledge Graph pane: the graph of the session open in the page, its filter, the tree, and the chosen node's fields.
// The node chosen is the page's (nodes), which the Content Viewer shows, so this pane draws no source.
// It loads the graph as it is made, and again when the practices the panel has on change; nodeFilter is what the
// panel's selection narrows the trees to, read again as it changes. Every failure goes through
// failures.fail: shown on the page and sent once to the chat that opened it (?chat=).
export function KnowledgeGraphPane({ practicesOn, nodeFilter, nodes }: { practicesOn: string | null; nodeFilter: string | null; nodes: ChosenNodes }) {
  const status = useLoadStatus();
  useServerProgress(status);
  const filter = useExplorerFilter(status, nodeFilter);
  const overlays = useOverlays(filter, status);
  const graph = useGraphLoad(filter, overlays, status, practicesOn);
  const following = useWindowFollowing(filter, nodes);
  return (
    <div className="explore-knowledge-graph">
      <div className="knowledge-graph-explorer">
        <SiteNav canReload={!status.loading} onReload={() => void graph.load()} />
        <WindowSyncBar sync={sync} />
        <ExplorerToolbar filter={filter} overlays={overlays} graph={graph} following={following} />
        {status.said && !status.loading ? <p className="load-said" role="status">{status.said}</p> : null}
        <ExplorerSplit status={status} filter={filter} nodes={nodes} following={following} editing={{ views: NODE_VIEWS, api, onEdited: () => readEdited(filter, nodes) }} />
      </div>
    </div>
  );
}

// An edit changes the tree and the lines of the nodes chosen.
async function readEdited(filter: ExplorerFilter, nodes: ChosenNodes): Promise<void> {
  await Promise.all([filter.apply(filter.selection), nodes.readAgain()]);
}

// The bar above the tree: the filter, which the person can fold away.
function ExplorerToolbar({ filter, overlays, graph, following }: { filter: ExplorerFilter; overlays: Overlays; graph: GraphLoad; following: WindowFollowing }) {
  const [filtersOpen, setFiltersOpen] = useState(true);
  return (
    <div className="toolbar">
      <FilterBar open={filtersOpen} onToggle={() => setFiltersOpen((open) => !open)} />
      <FilterView
        open={filtersOpen}
        selection={filter.selection}
        practices={graph.practices}
        nodeTypes={filter.offered.offered_node_types}
        relationships={filter.offered.relationships}
        rules={filter.offered.rules}
        onChange={(next) => void following.filter(next)}
        availableOverlays={overlays.available}
        overlayApplying={overlays.applying}
        onAddOverlay={() => void overlays.addFolder()}
        onAddNamedOverlay={(name) => overlays.addNamed(name)}
        onRemoveOverlay={(overlay) => overlays.remove(overlay)}
      />
    </div>
  );
}

// The tree of the graph, under the fields of the node chosen last.
function ExplorerSplit({ status, filter, nodes, following, editing }: { status: LoadStatus; filter: ExplorerFilter; nodes: ChosenNodes; following: WindowFollowing; editing: NodeEditing }) {
  const { ids, rule } = useChosenNodes(nodes);
  const { trees } = filter;
  // Another window names a node without its rules, and a tree read again may hold others.
  useEffect(() => nodes.acceptRules((nodeId) => trees.rulesHeldBy(nodeId)), [nodes, trees, ids.join('\n')]);
  return (
    <div className="split">
      <NodeEditorView node={trees.nodeOf(ids.at(-1) ?? '')} editing={editing} />
      <GraphView
        trees={trees}
        loading={status.loading}
        loadingLabel={status.label}
        loadingLog={status.log}
        error={status.error}
        selectedIds={ids}
        activeRule={rule}
        onSelect={(selection, also) => void following.choose(selection, also)}
        onOpenBranch={(nodeId) => filter.openBranch(nodeId)}
        editing={editing}
      />
    </div>
  );
}
