import { useEffect, useRef } from 'react';

import type { FilterSelection } from '../../shared/filter/filter-selection';
import type { GraphSelection } from '../../shared/graph/graph-selection';
import { sync } from '../graph/graph-page';
import type { SyncedSelection } from '../../shared/sync/window-sync';
import type { ExplorerFilter } from './explorer-filter';
import type { SourcePane } from './source-pane';

// What a person does in the Knowledge Graph app, said to the other windows: the node chosen, with the lines of the file
// it sits in, and the filter set.
export type WindowFollowing = {
  choose(selection: GraphSelection): Promise<void>;
  filter(next: FilterSelection): Promise<void>;
};

// Joins the project's windows while the page is open, and follows them: a node another window selected is chosen in
// the tree and its source shown, and a filter another window set is applied here.
export function useWindowFollowing(filter: ExplorerFilter, pane: SourcePane): WindowFollowing {
  const latest = useRef({ filter, pane });
  latest.current = { filter, pane };
  useEffect(() => {
    const stopSelection = sync.onSelection(async (selected) => {
      const nodeId = selected.nodeIds[0];
      if (nodeId) await latest.current.pane.choose({ nodeId });
    });
    const stopFilter = sync.onFilter((next) => latest.current.filter.apply(next));
    const leave = sync.start();
    return () => {
      stopSelection();
      stopFilter();
      leave();
    };
  }, []);
  return {
    async choose(selection) {
      const shown = await latest.current.pane.choose(selection);
      sync.selected(syncedOf(selection.nodeId, shown?.node.source ?? null));
    },
    async filter(next) {
      sync.filtered(next);
      await latest.current.filter.apply(next);
    },
  };
}

function syncedOf(nodeId: string, source: { file: string; start_line: number; end_line: number } | null): SyncedSelection {
  return { nodeIds: [nodeId], files: source ? [{ path: source.file, start: source.start_line, end: source.end_line, nodeId }] : [] };
}
