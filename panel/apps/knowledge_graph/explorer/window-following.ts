import { pressedOf } from '@cdd/harness/graph/chosen-nodes';
import { useEffect, useRef, useState } from 'react';

import type { SessionClientGenerated } from '../../../../space/session/web/generated/session';
import { SessionGraphReads } from '@cdd/harness/graph/session-graph-reads';

import type { ChosenInPanes } from '@guidance-panel/shared/files/chosen-nodes';
import type { GraphSelection } from '@guidance-panel/shared/graph/graph-selection';
import { reasonOf } from '@cdd/cdd-page-failures';
import { sync } from '../graph/graph-page';
import { failures } from '@guidance-panel/shared/page-failures';
import { isPaneOfThisPage, type SyncedSelection } from '@cdd/harness/windows/window-sync';
import type { ExplorerFilter } from './explorer-filter';
import type { NodePlace } from '@cdd/harness/graph/explorer-trees';

// What a person does in the Knowledge Graph app, said to the other windows: the nodes chosen, with the lines of the
// files they sit in; and the places of the nodes a file holds that a pane of this page it follows selected, which the
// tree marks and opens to (placesFollowed).
export type WindowFollowing = {
  choose(selection: GraphSelection, also: boolean): Promise<void>;
  placesFollowed: NodePlace[];
};

// Joins the project's windows while the page is open, and follows them: the nodes another window selected are chosen
// here. What a pane of this page selected shows already, since the page's panes share it, so the tree only marks it: the
// nodes it names, or the nodes the file it names holds (session.file_nodes), whose entries it opens to (card
// 9a1f2d152e84; the person, 2026-12-17: "you need to find the file from the node and vice versa").
export function useWindowFollowing(filter: ExplorerFilter, nodes: ChosenInPanes, session: SessionClientGenerated): WindowFollowing {
  const latest = useRef({ filter, nodes, session });
  latest.current = { filter, nodes, session };
  const [placesFollowed, setPlacesFollowed] = useState<NodePlace[]>([]);
  useEffect(() => {
    const stopSelection = sync.onSelection(async (selected, window) => {
      if (isPaneOfThisPage(window)) return setPlacesFollowed(await markedOf(selected, latest.current));
      if (selected.nodeIds.length) await latest.current.nodes.follow(selected);
    });
    // The nodes another window opened and closed open and close here, both ways (card 1a0d457442ba).
    const stopOpened = sync.onOpened(({ opened, closed }) => latest.current.filter.openNodes.followed(opened, closed));
    const leave = sync.start();
    return () => {
      stopSelection();
      stopOpened();
      leave();
    };
  }, []);
  return {
    placesFollowed,
    async choose({ nodeId, rule }, also) {
      setPlacesFollowed([]);
      const { trees } = latest.current.filter;
      const node = trees.nodeOf(nodeId) ?? undefined;
      const rules = trees.rulesOf(nodeId);
      await latest.current.nodes.chooseIn(sync, node ? pressedOf(node, rules, rule) : { nodeId, name: '', rules, rule }, also);
    },
  };
}

// What a pane of this page selected, marked in the tree: the nodes it names, as pressed here; else the places of the
// nodes the first file it names holds. A file the session does not read is told and marks nothing.
async function markedOf(selected: SyncedSelection, { nodes, session }: { nodes: ChosenInPanes; session: SessionClientGenerated }): Promise<NodePlace[]> {
  nodes.markIn(sync, selected.nodeIds);
  const file = selected.files[0];
  if (selected.nodeIds.length || !file) return [];
  try {
    return await new SessionGraphReads(() => session).nodesIn(file.path);
  } catch (failure) {
    failures.fail(reasonOf(failure), 'Following the File Explorer in the Knowledge Graph app');
    return [];
  }
}
