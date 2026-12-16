import type { ReactNode } from 'react';
import type { CddApi } from '@cdd/cdd-shared';
import type { NodeData } from '@cdd/harness/graph/graph';

// Where a practice node's tools find it: its file and the read path its node tools name it by.
export type NodePlace = { file: string; read_path: string };

// The base edits a practice node's generated client carries, which a tree entry offers on each node. A node whose place
// its file gives it, such as an outline example's in its table, has no moveBefore, and its entry offers no move; a node
// that cannot change its parent, such as a step, has no moveUnder.
export type NodeClient = {
  rename(name: string): Promise<unknown>;
  remove(): Promise<unknown>;
  moveBefore?(other: NodePlace): Promise<unknown>;
  moveUnder?(parent: NodePlace): Promise<unknown>;
};

// One child type a node of a type may hold, added through its practice's own operation, such as Epic.new_story.
export type ChildAdding<Client> = { label: string; add: (client: Client, name: string) => Promise<unknown> };

// What a practice registers for one of its node types: how to build the generated client a tree entry edits
// the node through, the whole view of a node as the graph answered it, the children the + on its entry offers, and the
// node types its practice's schema lets it move under, which an entry of one takes it dropped on (its moveUnder).
export type NodeViews<Client extends NodeClient = NodeClient> = {
  client: (api: CddApi, file: string, readPath: string) => Client;
  whole: (api: CddApi, node: NodeData) => ReactNode;
  children: ChildAdding<Client>[];
  movesUnder?: string[];
};

// The views each practice registers for its node types, so the Knowledge Graph Explorer draws a node with its
// practice's generated view and edits it through its practice's generated client, naming no practice itself.
export class NodeGraphViews {
  readonly #byType = new Map<string, NodeViews>();

  register<Client extends NodeClient>(nodeType: string, views: NodeViews<Client>): this {
    this.#byType.set(nodeType, views as unknown as NodeViews);
    return this;
  }

  // The views of node's type, when its practice registered them and the node says where its tools find it.
  of(node: NodeData): NodeViews | null {
    if (!node.source?.file || !node.path) return null;
    return this.ofType(node.type);
  }

  // The views registered for nodeType, such as a dragged node's, known only by its type and its place.
  ofType(nodeType: string): NodeViews | null {
    return this.#byType.get(nodeType) ?? null;
  }
}

export function placeOf(node: NodeData): NodePlace {
  return { file: node.source?.file ?? '', read_path: node.path };
}
