import { useEffect, useRef } from 'react';

import type { ChosenNodes } from '../../shared/files/chosen-nodes';
import type { GraphSelection } from '../../shared/graph/graph-selection';
import { sync } from '../graph/graph-page';
import { isPaneOfThisPage } from '../../shared/sync/window-sync';
import type { ExplorerFilter } from './explorer-filter';

// What a person does in the Knowledge Graph app, said to the other windows: the nodes chosen, with the lines of the
// files they sit in.
export type WindowFollowing = {
  choose(selection: GraphSelection, also: boolean): Promise<void>;
};

// Joins the project's windows while the page is open, and follows them: the nodes another window selected are chosen here.
export function useWindowFollowing(filter: ExplorerFilter, nodes: ChosenNodes): WindowFollowing {
  const latest = useRef({ filter, nodes });
  latest.current = { filter, nodes };
  useEffect(() => {
    const stopSelection = sync.onSelection(async (selected, window) => {
      if (selected.nodeIds.length && !isPaneOfThisPage(window)) await latest.current.nodes.follow(selected);
    });
    const leave = sync.start();
    return () => {
      stopSelection();
      leave();
    };
  }, []);
  return {
    async choose({ nodeId, rule }, also) {
      const { trees } = latest.current.filter;
      const node = trees.nodeOf(nodeId) ?? undefined;
      await latest.current.nodes.chooseIn(sync, { nodeId, name: node?.name ?? '', rules: trees.rulesOf(nodeId), rule, node }, also);
    },
  };
}
