import type { NodeKind } from '@cdd/cdd-node-kinds';
import type { NodeGraphViews } from '@cdd/harness/graph/node-graph-views';

// Every *_NODE_KINDS list the install generates for a practice, found by its file name, so a practice added in Python
// is checked here without anyone listing it (card a79996ef07d3).
export const GENERATED_KINDS = import.meta.glob<Record<string, unknown>>('@practices/*/web/generated/*-node-kinds.tsx', { eager: true });

// The kinds of each generated list that views draw no node of: a node type none of them registers, or registers as
// another kind, which the tree, the Node Editor, the File Explorer and the Content Viewer would draw as a plain row.
export function unregisteredIn(views: NodeGraphViews): string[] {
  const lists = Object.values(GENERATED_KINDS).flatMap((module) => Object.entries(module).filter(([name]) => name.endsWith('_NODE_KINDS')));
  return lists.flatMap(([name, kinds]) => (kinds as NodeKind[]).filter((kind) => kind.nodeTypes.some((nodeType) => views.ofType(nodeType) !== kind)).map((kind) => `${name} ${kind.tools}`));
}
