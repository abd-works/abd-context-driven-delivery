import { useState, type DragEvent } from 'react';
import type { CddApi } from '@cdd/cdd-shared';
import type { NodeData } from '@cdd/harness/graph/graph';
import { failures } from './graph-page';
import { NodeAddView } from './node-add-view';
import { placeOf, type NodeGraphViews, type NodePlace } from './node-graph-views';

// What a tree entry edits its node with: the views its practice registered, the page's API, what to do once an edit
// has changed the graph, which is to read the trees again, and, where the tree offers Edit on an entry, what Edit does:
// choose the node and turn the Node Editor on.
export type NodeEditing = { views: NodeGraphViews; api: CddApi; onEdited: () => Promise<void>; edit?: (node: NodeData) => void };

const DRAGGED = 'application/x-cdd-node-place';

// The edits on one entry of the tree, each through its node's generated client: Edit, which shows the node in the Node
// Editor, rename in place, remove, add a child, and drag the entry before another of its kind. A node whose practice
// registered no views offers none.
export function NodeGraphView({ node, editing }: { node: NodeData; editing: NodeEditing }) {
  const views = editing.views.of(node);
  const [renaming, setRenaming] = useState(false);
  const [adding, setAdding] = useState('');
  if (!views) return null;
  const client = () => views.client(editing.api, node.source?.file ?? '', node.path);
  const edit = async (what: string, run: () => Promise<unknown>) => {
    try {
      await run();
      await editing.onEdited();
    } catch (error) {
      failures.failWith(error, `${what} ${node.name}`);
    }
  };
  return (
    <span className="node-edits" data-testid="node-edits">
      {editing.edit ? (
        <button type="button" className="node-edit" title={`Edit ${node.name} in the Node Editor`} aria-label={`Edit ${node.name}`} data-testid="node-edit" onClick={() => editing.edit?.(node)}>Edit</button>
      ) : null}
      {renaming ? (
        <NameInput initial={node.name} label="Rename" onDone={(name) => { setRenaming(false); if (name && name !== node.name) void edit('rename', () => client().rename(name)); }} />
      ) : (
        <button type="button" className="node-edit" title="Rename" data-testid="node-rename" onClick={() => setRenaming(true)}>✎</button>
      )}
      <button type="button" className="node-edit" title="Remove" data-testid="node-remove" onClick={() => { if (window.confirm(`Remove ${node.name}?`)) void edit('remove', () => client().remove()); }}>✕</button>
      {views.children.length > 0 ? (
        adding ? (
          <NameInput initial="" label={`New ${adding}`} onDone={(name) => { const child = views.children.find((each) => each.label === adding); setAdding(''); if (name && child) void edit(`add ${child.label} to`, () => child.add(client(), name)); }} />
        ) : (
          <NodeAddView name={node.name} labels={views.children.map((child) => child.label)} onChoose={setAdding} />
        )
      ) : null}
    </span>
  );
}

// Where a node dragged over an entry goes: before it, a move beside it shown as a line over the entry; after it, the
// same line under the entry; or inside it, shown as a dashed border round the entry. As the Kanban backlog takes a drop,
// near the entry's top or bottom edge a node goes beside it, in the middle inside it.
export type NodeDrop = 'before' | 'after' | 'inside';

// What the tree knows round an entry that a drop after it needs: the next entry of its own type under the same parent,
// which a node dropped after it goes before, and, when there is none, the parent, which takes it last of its kind.
export type NodeAround = { next?: NodeData | null; parent?: NodeData | null };

// The share of an entry's height, at its top and at its bottom, where a drop goes beside it rather than inside.
const EDGE_SHARE = 0.25;

type Dragged = NodePlace & { type: string };

// The node a drag started from, read when an entry is dragged over: browsers hide a drag's data until the drop, so an
// entry could not otherwise tell whether it can take the node, or where.
let draggedNow: Dragged | null = null;

// The drag and drop that move an entry's node through its generated client: dropped near an entry's top edge it goes
// before that node (moveBefore), near its bottom edge after it, which is before the next node of its kind (moveBefore)
// or, when the entry is the last of its kind, last under the entry's parent (moveUnder); dropped in the middle of an
// entry of a type its practice lets it move under it goes there, last (moveUnder). Where the part of the entry it is
// over takes no move, the nearest that does is taken. While it is dragged over, show is told where it would go. A node
// whose client has no moveBefore, such as an outline example, is not dragged; an entry takes only a drop it can move.
export type NodeDragging = {
  draggable?: boolean;
  onDragStart?: (event: DragEvent) => void;
  onDragEnd?: () => void;
  onDragOver?: (event: DragEvent) => void;
  onDragLeave?: () => void;
  onDrop?: (event: DragEvent) => void;
};

export function nodeDragging(node: NodeData, editing: NodeEditing, around: NodeAround = {}, show: (drop: NodeDrop | null) => void = () => undefined): NodeDragging {
  const views = editing.views.of(node);
  if (!views) return {};
  // Each move a drop of dragged here could make; after is null where dragged is next already, so a drop there moves nothing.
  const moves = (dragged: Dragged): Partial<Record<NodeDrop, (() => Promise<unknown>) | null>> => {
    if (dragged.read_path === node.path || node.path.startsWith(`${dragged.read_path}/`)) return {};
    const moved = editing.views.ofType(dragged.type);
    const client = moved?.client(editing.api, dragged.file, dragged.read_path);
    const before = client?.moveBefore && dragged.type === node.type ? (other: NodeData) => () => client.moveBefore!(placeOf(other)) : null;
    const under = (parent: NodeData | null | undefined) => (client?.moveUnder && parent && moved?.movesUnder?.includes(parent.type) ? () => client.moveUnder!(placeOf(parent)) : undefined);
    const next = around.next?.type === node.type ? around.next : null;
    return {
      before: before?.(node),
      after: next ? (next.path === dragged.read_path ? null : before?.(next)) : before ? under(around.parent) : undefined,
      inside: under(node),
    };
  };
  const dropAt = (event: DragEvent): { dragged: Dragged; drop: NodeDrop; move: () => Promise<unknown> } | null => {
    const dragged = draggedNow;
    if (!dragged) return null;
    const box = event.currentTarget.getBoundingClientRect();
    const depth = (event.clientY - box.top) / Math.max(box.height, 1);
    const near: NodeDrop = depth < 0.5 ? 'before' : 'after';
    const tried: NodeDrop[] = depth < EDGE_SHARE ? ['before', 'inside'] : depth > 1 - EDGE_SHARE ? ['after', 'inside'] : ['inside', near];
    const possible = moves(dragged);
    const drop = tried.find((each) => possible[each] !== undefined);
    const move = drop ? possible[drop] : null;
    return drop && move ? { dragged, drop, move } : null;
  };
  return {
    ...(views.client(editing.api, node.source?.file ?? '', node.path).moveBefore ? {
      draggable: true,
      onDragStart: (event: DragEvent) => {
        draggedNow = { ...placeOf(node), type: node.type };
        event.dataTransfer.setData(DRAGGED, JSON.stringify(draggedNow));
      },
      onDragEnd: () => { draggedNow = null; },
    } : {}),
    onDragOver: (event: DragEvent) => {
      const found = event.dataTransfer.types.includes(DRAGGED) ? dropAt(event) : null;
      show(found?.drop ?? null);
      if (found) event.preventDefault();
    },
    onDragLeave: () => show(null),
    onDrop: (event: DragEvent) => {
      show(null);
      const found = dropAt(event);
      draggedNow = null;
      if (!found) return;
      event.preventDefault();
      void found.move().then(editing.onEdited, (error) => failures.failWith(error, `move ${found.dragged.read_path}`));
    },
  };
}

export function NameInput({ initial, label, onDone }: { initial: string; label: string; onDone: (name: string) => void }) {
  const [name, setName] = useState(initial);
  return (
    <input
      autoFocus
      className="node-name-input"
      aria-label={label}
      placeholder={label}
      value={name}
      onChange={(event) => setName(event.target.value)}
      onKeyDown={(event) => { if (event.key === 'Enter') onDone(name.trim()); if (event.key === 'Escape') onDone(''); }}
      onBlur={() => onDone('')}
    />
  );
}
