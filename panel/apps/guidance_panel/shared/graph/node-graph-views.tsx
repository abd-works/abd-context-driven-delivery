import type { ReactNode } from 'react';

import type { NodeKind } from '@cdd/cdd-node-kinds';
import type { NodeData } from '@cdd/harness/graph/graph';
import type { PracticeNodeViewProps } from '@cdd/harness/graph/node-view';

// A practice's generated base view ({Practice}NodeViewGenerated), which every node view of the practice is built on:
// base node view, then the practice's base view, then the application's view.
export type PracticeBaseView = (props: PracticeNodeViewProps) => ReactNode;

// A practice's presentation in one app ({PRACTICE}_IN_THE_{APP}, in its web/<app>/, such as STORIES_IN_THE_FILE_EXPLORER):
// the kinds of node it declares, its generated base view, and the mark it draws beside each kind's name, by the kind's label.
export type PracticeDrawn = { kinds: readonly NodeKind[]; baseView: PracticeBaseView; marks: Record<string, ReactNode> };

// The kind of each node type, as each practice's node classes declare it in Python and the generator writes it
// ({practice}-node-kinds.tsx), with its practice's generated base view, registered once by each app from the
// presentations of every practice for it, so the Knowledge Graph Explorer, the Node Editor, the File Explorer and the
// Content Viewer each draw a node with its practice's generated views and edit it through
// its practice's generated client, naming no practice and keeping no list of their own of what a node adds or moves
// under, nor of which base view a practice has.
export class NodeGraphViews {
  readonly #byType = new Map<string, { kind: NodeKind; baseView: PracticeBaseView }>();
  readonly #marks = new Map<string, ReactNode>();

  // Registers each kind of one practice, with that practice's generated base view, under every graph node type its tools
  // take, such as an epic's under Epic and SubEpic, and the mark its presentation draws for each kind's label.
  registered({ kinds, baseView, marks }: PracticeDrawn): this {
    for (const kind of kinds) for (const nodeType of kind.nodeTypes) this.#byType.set(nodeType, { kind, baseView });
    for (const [label, mark] of Object.entries(marks)) this.#marks.set(label, mark);
    return this;
  }

  // The mark a practice's presentation draws beside a node whose type a person reads as label; none when no practice
  // registered draws one, as for a file or a rule, whose marks are the app's (KindMark).
  markOf(label: string): ReactNode | null {
    return this.#marks.get(label) ?? null;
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
