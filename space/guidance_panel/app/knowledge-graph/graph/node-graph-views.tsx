import type { ReactNode } from 'react';
import type { BatchEdit, CddApi } from '@cdd/cdd-shared';
import type { NodeData } from '@cdd/harness/graph/graph';

// Where a practice node's tools find it: its file and the read path its node tools name it by.
export type NodePlace = { file: string; read_path: string };

// The base edits of a practice node as its generated client builds them for graph.batch ({Object}Edits), each naming
// its own tool, so the tree sends no tool's name itself. moveUnder takes whatever its practice names a parent by, a
// place for a story, a path for a UX control or a BDD context.
export type NodeEdits = {
  rename(name: string): BatchEdit;
  remove(): BatchEdit;
  moveBefore?(other: NodePlace): BatchEdit;
  moveUnder?(parent: never, before?: never): BatchEdit;
};

// The base edits a practice node's generated client carries, which a tree entry offers on each node. A node whose place
// its file gives it, such as an outline example's in its table, has no moveBefore, and its entry offers no move; a node
// that cannot change its parent, such as a step, has no moveUnder. The tree reads only whether a client moves its node:
// the edit itself goes through graph.batch, built by the client's edits.
export type NodeClient = {
  rename(name: string): Promise<unknown>;
  remove(): Promise<unknown>;
  moveBefore?(other: NodePlace): Promise<unknown>;
  moveUnder?(parent: never, before?: never): Promise<unknown>;
  readonly edits: NodeEdits;
};

// One child type a node of a type may hold, added through its practice's own node tool, such as epic.new_story, which
// graph.batch sends with the node's file and path and the name typed, so the tree draws the new node at once; a node
// its tools name by its file alone, such as a story map, is sent its file alone (byFileAlone).
export type ChildAdding = { label: string; tool: string; byFileAlone?: boolean };

// What a practice registers for one of its node types: the name its node tools are published under, such as increment
// for increment.rename; how to build the generated client a tree entry edits the node through, whose edits graph.batch
// is sent when its answer tells the page what the edit changed; the whole view of a node as the graph answered
// it; the children the + on its entry offers; and the node types its practice's schema lets it move under, which an
// entry of one takes it dropped on (its moveUnder).
export type NodeViews<Client extends NodeClient = NodeClient> = {
  tools: string;
  client: (api: CddApi, file: string, readPath: string) => Client;
  whole: (api: CddApi, node: NodeData) => ReactNode;
  children: ChildAdding[];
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
    if (!node.file_named_by_tools || !node.path) return null;
    return this.ofType(node.type);
  }

  // The views registered for nodeType, such as a dragged node's, known only by its type and its place.
  ofType(nodeType: string): NodeViews | null {
    return this.#byType.get(nodeType) ?? null;
  }
}

export function placeOf(node: NodeData): NodePlace {
  return { file: node.file_named_by_tools, read_path: node.path };
}

// Draws nothing in place of each operation a node's entry in the tree, or the Node Editor around the view, already offers:
// Rename in the Node Editor, the ✕ that removes a node and asks first, the drag that moves it, and Add Child To. Two
// controls for one operation soon disagree.
export function offeredBeside<Operation extends string>(...operations: Operation[]): Partial<Record<Operation, () => null>> {
  return Object.fromEntries(operations.map((operation) => [operation, () => null])) as Partial<Record<Operation, () => null>>;
}
