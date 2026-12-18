import type { NodeKind } from '@cdd/cdd-node-kinds';
import type { NodeGraphViews } from '@cdd/harness/graph/node-graph-views';

// How every app draws each practice's nodes, as each practice's web package says it (the *_DRAWN of its *-drawn.ts),
// found by its file name, so a practice added in Python is checked here without anyone listing it (card a79996ef07d3).
// The kinds it draws are the ones the install generates for the practice, taken through the practice's web package
// rather than from its generated folder (card cb64efdd777e).
export const PRACTICES_DRAWN = import.meta.glob<Record<string, unknown>>('@practices/*/web/*-drawn.ts', { eager: true });

// The kinds of each practice that views draw no node of: a node type none of them registers, or registers as another
// kind, which the tree, the Node Editor, the File Explorer and the Content Viewer would draw as a plain row.
export function unregisteredIn(views: NodeGraphViews): string[] {
  const drawn = Object.values(PRACTICES_DRAWN).flatMap((module) => Object.entries(module).filter(([name]) => name.endsWith('_DRAWN')));
  return drawn.flatMap(([name, practice]) => (practice as { kinds: NodeKind[] }).kinds.filter((kind) => kind.nodeTypes.some((nodeType) => views.ofType(nodeType) !== kind)).map((kind) => `${name} ${kind.tools}`));
}
