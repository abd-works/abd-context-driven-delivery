import { useEffect, useRef } from 'react';

import type { ChosenNodes } from '../../shared/files/chosen-nodes';
import type { FilterSelection } from '../../shared/filter/filter-selection';
import type { GraphSelection } from '../../shared/graph/graph-selection';
import { sync } from '../graph/graph-page';
import { isPaneOfThisPage } from '../../shared/sync/window-sync';
import type { ExplorerFilter } from './explorer-filter';

// What a person does in the Knowledge Graph app, said to the other windows: the nodes chosen, with the lines of the
// files they sit in, and the filter set.
export type WindowFollowing = {
  choose(selection: GraphSelection, also: boolean): Promise<void>;
  filter(next: FilterSelection): Promise<void>;
};

// Joins the project's windows while the page is open, and follows them: the nodes another window selected are
// chosen here, and a filter another window set is applied here.
export function useWindowFollowing(filter: ExplorerFilter, nodes: ChosenNodes): WindowFollowing {
  const latest = useRef({ filter, nodes });
  latest.current = { filter, nodes };
  useEffect(() => {
    const stopSelection = sync.onSelection(async (selected, window) => {
      if (selected.nodeIds.length && !isPaneOfThisPage(window)) await latest.current.nodes.follow(selected);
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
    async choose({ nodeId, rule }, also) {
      const { trees } = latest.current.filter;
      await nodes.choose({ nodeId, name: trees.nodeOf(nodeId)?.name ?? '', rules: trees.rulesOf(nodeId), rule }, also);
      sync.selected(nodes.selection);
    },
    async filter(next) {
      sync.filtered(next);
      await latest.current.filter.apply(next);
    },
  };
}
