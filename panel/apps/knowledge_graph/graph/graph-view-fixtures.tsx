import { useRef, useState } from 'react';
import type { ExplorerTrees } from '@cdd/harness/graph/explorer-trees';
import { OpenNodesShown } from '@cdd/harness/graph/open-nodes';
import { GraphView, type GraphViewProps } from './GraphView';

// Test support, imported only by examples: the tree of the graph as the examples of its drawing draw it, on no page: the entries a person opens open in the view
// alone, as the base keeps them while no session has said a page's open nodes, and a branch opened reads nothing.
export function PagelessGraphView(props: Omit<GraphViewProps, 'opened'>) {
  const trees = useRef<ExplorerTrees>(props.trees);
  trees.current = props.trees;
  const [opened] = useState(() => new OpenNodesShown('', () => ({ trees: trees.current, openBranch: async () => undefined }), () => ({ graphNodesShown: async () => null }), () => undefined));
  return <GraphView {...props} opened={opened} />;
}
