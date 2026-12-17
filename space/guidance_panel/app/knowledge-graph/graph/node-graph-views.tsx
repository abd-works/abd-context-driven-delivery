import type { ReactNode } from 'react';

import type { NodeKind, NodePlace } from '@cdd/cdd-node-kinds';
import type { NodeData } from '@cdd/harness/graph/graph';
import type { PracticeNodeViewProps } from '@cdd/harness/graph/node-view';

// A practice's generated base view ({Practice}NodeViewGenerated), which every node view of the practice is built on:
// base node view, then the practice's base view, then the application's view.
export type PracticeBaseView = (props: PracticeNodeViewProps) => ReactNode;

// The kind of each node type, as each practice's node classes declare it in Python and the generator writes it
// ({practice}-node-kinds.tsx), with its practice's generated base view, so the Knowledge Graph Explorer, the Node
// Editor, the File Explorer and the Content Viewer draw a node with its practice's generated views and edit it through
// its practice's generated client, naming no practice and keeping no list of their own of what a node adds or moves
// under, nor of which base view a practice has.
export class NodeGraphViews {
  readonly #byType = new Map<string, { kind: NodeKind; baseView: PracticeBaseView }>();

  // Registers each kind of one practice, with that practice's generated base view, under every graph node type its tools
  // take, such as an epic's under Epic and SubEpic.
  registered(kinds: readonly NodeKind[], baseView: PracticeBaseView): this {
    for (const kind of kinds) for (const nodeType of kind.nodeTypes) this.#byType.set(nodeType, { kind, baseView });
    return this;
  }

  // The kind of node's type, when its practice declares one and the node says where its tools find it.
  of(node: NodeData): NodeKind | null {
    if (!node.file_named_by_tools || !node.path) return null;
    return this.ofType(node.type);
  }

  // The kind registered for nodeType, such as a dragged node's, known only by its type and its place.
  ofType(nodeType: string): NodeKind | null {
    return this.#byType.get(nodeType)?.kind ?? null;
  }

  // The generated base view of the practice whose kind node is, registered with it; none for a node of no kind, such
  // as an area of a tree or a node of a practice that declares no node kinds.
  baseViewOf(node: NodeData): PracticeBaseView | null {
    if (!this.of(node)) return null;
    return this.#byType.get(node.type)?.baseView ?? null;
  }
}

export function placeOf(node: NodeData): NodePlace {
  return { file: node.file_named_by_tools, read_path: node.path };
}
