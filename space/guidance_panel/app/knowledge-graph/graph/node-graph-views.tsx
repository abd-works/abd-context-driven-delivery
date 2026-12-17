import type { NodeKind, NodePlace } from '@cdd/cdd-node-kinds';
import type { NodeData } from '@cdd/harness/graph/graph';

// The kind of each node type, as each practice's node classes declare it in Python and the generator writes it
// ({practice}-node-kinds.tsx), so the Knowledge Graph Explorer and the Node Editor draw a node with its practice's
// generated view and edit it through its practice's generated client, naming no practice and keeping no list of their
// own of what a node adds or moves under.
export class NodeGraphViews {
  readonly #byType = new Map<string, NodeKind>();

  // Registers each kind under every graph node type its tools take, such as an epic's under Epic and SubEpic.
  registered(kinds: readonly NodeKind[]): this {
    for (const kind of kinds) for (const nodeType of kind.nodeTypes) this.#byType.set(nodeType, kind);
    return this;
  }

  // The kind of node's type, when its practice declares one and the node says where its tools find it.
  of(node: NodeData): NodeKind | null {
    if (!node.file_named_by_tools || !node.path) return null;
    return this.ofType(node.type);
  }

  // The kind registered for nodeType, such as a dragged node's, known only by its type and its place.
  ofType(nodeType: string): NodeKind | null {
    return this.#byType.get(nodeType) ?? null;
  }
}

export function placeOf(node: NodeData): NodePlace {
  return { file: node.file_named_by_tools, read_path: node.path };
}
