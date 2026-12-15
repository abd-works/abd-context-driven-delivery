import { useState } from 'react';
import { useExplorerFilter, type ExplorerFilter } from './explorer/explorer-filter';
import { useGraphLoad, type GraphLoad } from './explorer/graph-load';
import { useLoadStatus, useServerProgress, type LoadStatus } from './explorer/load-status';
import { useOverlays, type Overlays } from './explorer/overlays';
import { useSourcePane, type SourcePane } from './explorer/source-pane';
import { useWindowFollowing, type WindowFollowing } from './explorer/window-following';
import { FilterBar } from './filter/FilterBar';
import { FilterView } from './filter/FilterView';
import { GraphView } from './graph/GraphView';
import type { NodeEditing } from './graph/node-graph-view';
import { NodeGraphViews } from './graph/node-graph-views';
import { NodeEditorView } from './graph/node-editor-view';
import { registerStoriesNodeViews } from '@stories-client/stories-node-views';
import { SiteNav } from './SiteNav';
import { SourceView } from '../shared/source/SourceView';
import { WindowSyncBar } from '../shared/sync/WindowSyncBar';
import { api, failures, sync } from './graph/graph-page';

// The node views each practice registers, so the explorer draws and edits a node with its practice's generated parts.
const NODE_VIEWS = registerStoriesNodeViews(new NodeGraphViews());

// The Knowledge Graph pane: the graph of the session open in the page, its filter, the tree, and the chosen node's source.
// It loads the graph as it is made, and again when the practices the panel has on change; nodeFilter is what the
// panel's selection narrows the trees to, read again as it changes. Every failure goes through
// failures.fail: shown on the page and sent once to the chat that opened it (?chat=).
export function KnowledgeGraphPane({ practicesOn, nodeFilter }: { practicesOn: string | null; nodeFilter: string | null }) {
  const status = useLoadStatus();
  useServerProgress(status);
  const filter = useExplorerFilter(status, nodeFilter);
  const overlays = useOverlays(filter, status);
  const graph = useGraphLoad(filter, overlays, status, practicesOn);
  const pane = useSourcePane();
  const following = useWindowFollowing(filter, pane);
  return (
    <div className="explore-knowledge-graph">
      <div className="knowledge-graph-explorer">
        <SiteNav canReload={!status.loading} onReload={() => void graph.load()} />
        <WindowSyncBar sync={sync} />
        <ExplorerToolbar filter={filter} overlays={overlays} graph={graph} following={following} />
        {status.said && !status.loading ? <p className="load-said" role="status">{status.said}</p> : null}
        <ExplorerSplit status={status} filter={filter} pane={pane} following={following} editing={{ views: NODE_VIEWS, api, onEdited: () => filter.apply(filter.selection) }} />
      </div>
    </div>
  );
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

// The tree of the graph beside the source of the node chosen in it.
function ExplorerSplit({ status, filter, pane, following, editing }: { status: LoadStatus; filter: ExplorerFilter; pane: SourcePane; following: WindowFollowing; editing: NodeEditing }) {
  return (
    <div className="split">
      <GraphView
        trees={filter.trees}
        loading={status.loading}
        loadingLabel={status.label}
        loadingLog={status.log}
        error={status.error}
        selectedId={pane.selectedId}
        activeRule={pane.activeRule}
        onSelect={(selection) => void following.choose(selection)}
        onOpenBranch={(nodeId) => filter.openBranch(nodeId)}
        editing={editing}
      />
      <div className="chosen-node">
        <NodeEditorView node={filter.trees.nodeOf(pane.selectedId)} editing={editing} />
        <SourceView
          source={pane.source}
          note={pane.note}
          violation={pane.violation}
          rules={pane.rulesIn(filter.trees)}
          activeRule={pane.activeRule}
          onSelectRule={(name) => pane.chooseRule(filter.trees, name)}
          fixes={{ one: failures.fixOne }}
        />
      </div>
    </div>
  );
}
