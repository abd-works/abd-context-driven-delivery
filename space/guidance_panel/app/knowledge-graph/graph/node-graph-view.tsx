import { useEffect, useRef, useState, type DragEvent } from 'react';
import type { BatchEdit, CddApi } from '@cdd/cdd-shared';
import type { NodeCreationData, NodeData } from '@cdd/harness/graph/graph';
import type { NodeEntered } from '@cdd/harness/graph/node-view';
import type { TreeSending } from '../../shared/graph/explorer-trees';
import type { TreePlace } from '../../shared/graph/explorer-trees';
import { NodeAddView } from './node-add-view';
import type { NodePlace } from '@cdd/cdd-node-kinds';
import { added, childAddings, creationAddings, editFailed, moved, NodeEditRefused, removed, type ChildAdding } from './node-edits';
import { placeOf, type NodeGraphViews } from './node-graph-views';

// What a tree entry edits its node with: the views its practice registered, the page's API, how an edit is sent, which
// draws it on the trees at once and reads them again once it answers; where the tree offers the ✎ on an entry, what it
// does: choose the node and turn the Node Editor on; and what is told of a node an edit gave another id, such as a
// rename, so what holds it takes the node as it is now (ChosenNodes.nodeChanged); and what is told of a node removed, so
// what holds it lets it go (ChosenNodes.nodeRemoved).
// How the tree edits a node: caught is the one place the page catches what the person entered (EntriesCaughtBy), given
// each add, rename, remove and move before it is sent.
// failed is where a failure that is no refusal goes, such as the Files app's notices; the Knowledge Graph's failures when
// none is given (editFailed).
export type NodeEditing = { views: NodeGraphViews; api: CddApi; sending: TreeSending; edit?: (node: NodeData) => void; changed?: (nodeId: string, node: NodeData) => void; removed?: (node: NodeData) => void; caught?: (entered: NodeEntered) => void; failed?: (failure: unknown, context: string) => void };

const DRAGGED = 'application/x-cdd-node-place';

// The edits on one entry of the tree, each through its node's generated client: the ✎, which shows the node in the
// Node Editor, where it is renamed (the person, 2026-12-16: "why is the word edit at the end of every title? we have an
// edit image"), remove, add a child, and drag the entry before another of its kind. A node whose practice registered no
// views offers none. shownUnder is told the entries to open so a node added shows (added).
export function NodeGraphView({ node, editing, creations = [], shownUnder }: { node: NodeData; editing: NodeEditing; creations?: NodeCreationData[]; shownUnder?: (nodeIds: string[]) => void }) {
  const views = editing.views.of(node);
  const [adding, setAdding] = useState('');
  if (!views) return creations.length > 0 ? <NodeCreationsView node={node} editing={editing} creations={creations} shownUnder={shownUnder} /> : null;
  const childAdds = childAddings(node, views);
  const removes = Boolean(views.client(editing.api, node.file_named_by_tools, node.path).edits.remove);
  return (
    <span className="node-edits" data-testid="node-edits">
      {editing.edit ? (
        <button type="button" className="node-edit" title={`Edit ${node.name} in the Node Editor`} aria-label={`Edit ${node.name}`} data-testid="node-edit" onClick={() => editing.edit?.(node)}>✎</button>
      ) : null}
      {removes ? <button type="button" className="node-edit" title="Remove" data-testid="node-remove" onClick={() => { if (window.confirm(`Remove ${node.name}?`)) void removed(editing, node).catch((error) => editFailed(error, `remove ${node.name}`)); }}>✕</button> : null}
      {childAdds.length > 0 ? (
        adding ? (
          <NameInput initial="" label={`New ${adding}`} onDone={(name) => { const creation = childAdds.find((each) => each.label === adding); setAdding(''); if (name && creation) void added(editing, node, creation, name, shownUnder).catch((error) => editFailed(error, `add ${creation.label} to ${node.name}`)); }} />
        ) : (
          <NodeAddView name={node.name} labels={childAdds.map((child) => child.label)} onChoose={setAdding} />
        )
      ) : null}
    </span>
  );
}

// The + on a practice's root or an area of it, such as the Story Map, where no node's client adds children: it offers
// the nodes the graph answers can be created there (the entry's creations, such as a new Epic), asks for the name, and
// sends the node tool the graph names for it, with its arguments and the name, through graph.batch (the person,
// 2026-12-16: "we need to be able to create top level nodes e.g. Story Map needs a create Epic, DDD a bounded context").
// A refusal written for the person, such as a name the map already holds, is shown beside the + until they try again,
// close it, press Escape, or press anywhere else on the page, as they do to edit elsewhere; any other failure goes to
// the failure pane, named by its kind.
function NodeCreationsView({ node, editing, creations, shownUnder }: { node: NodeData; editing: NodeEditing; creations: NodeCreationData[]; shownUnder?: (nodeIds: string[]) => void }) {
  const [adding, setAdding] = useState('');
  const [refusal, setRefusal] = useState('');
  const addings = creationAddings(creations);
  const create = async (creation: ChildAdding, name: string) => {
    try {
      await added(editing, node, creation, name, shownUnder);
    } catch (error) {
      if (error instanceof NodeEditRefused) return setRefusal(error.message);
      editFailed(error, `add ${creation.label} ${name} to ${node.name}`);
    }
  };
  const choose = (label: string) => { setRefusal(''); setAdding(label); };
  return (
    <span className="node-edits" data-testid="node-edits">
      {adding ? (
        <NameInput initial="" label={`New ${adding}`} onCancel={() => setAdding('')} onDone={(name) => { const creation = addings.find((each) => each.label === adding); setAdding(''); if (creation) void create(creation, name); }} />
      ) : (
        <NodeAddView name={node.name} labels={creations.map((each) => each.label)} onChoose={choose} />
      )}
      {refusal ? <RefusalView refusal={refusal} onClose={() => setRefusal('')} /> : null}
    </span>
  );
}

// A refusal the graph wrote for the person, such as a name the map already holds, said beside what they edited until
// they close it, press Escape, or press anywhere else on the page, as they do to edit elsewhere.
export function RefusalView({ refusal, onClose }: { refusal: string; onClose: () => void }) {
  const shown = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const elsewhere = (event: PointerEvent) => { if (!shown.current?.contains(event.target as Node | null)) onClose(); };
    const escaped = (event: KeyboardEvent) => { if (event.key === 'Escape') onClose(); };
    document.addEventListener('pointerdown', elsewhere);
    document.addEventListener('keydown', escaped);
    return () => {
      document.removeEventListener('pointerdown', elsewhere);
      document.removeEventListener('keydown', escaped);
    };
  }, [onClose]);
  return (
    <span className="node-refusal" role="status" ref={shown}>
      {refusal}
      <button type="button" className="node-refusal-close" aria-label="Close the refusal" onClick={onClose}>✕</button>
    </span>
  );
}

// Where a node dragged over an entry goes: before it, a move beside it shown as a line over the entry; after it, the
// same line under the entry; or inside it, shown as a dashed border round the entry. As the Kanban backlog takes a drop,
// near the entry's top or bottom edge a node goes beside it, in the middle inside it.
export type NodeDrop = 'before' | 'after' | 'inside';

// What the tree knows round an entry that a drop after it needs: the next entry of its own type under the same parent,
// which a node dropped after it goes before, and, when there is none, the parent, which takes it last of its kind where
// it has a path to move under; an area of the tree, such as the Stories tree's Story Map, has none.
// An entry with no path of its own, an area such as the Story Map, gives the nodes under it, so a node dropped on it goes
// first among those of its kind.
export type NodeAround = { next?: NodeData | null; parent?: NodeData | null; children?: NodeData[] };

// The share of an entry's height, at its top and at its bottom, where a drop goes beside it rather than inside.
const EDGE_SHARE = 0.25;

type Dragged = NodePlace & { type: string; node_id: string };

// The node a drag started from, read when an entry is dragged over: browsers hide a drag's data until the drop, so an
// entry could not otherwise tell whether it can take the node, or where.
let draggedNow: Dragged | null = null;

// The entry showing where the node dragged would go, told to show nothing once another entry shows it or the drag ends:
// a browser tells the entry a drag left only when the pointer leaves it, never when the drag is ended by Escape or by a
// drop outside the tree.
let cueShownBy: ((drop: NodeDrop | null) => void) | null = null;

function cueShown(show: (drop: NodeDrop | null) => void, drop: NodeDrop | null): void {
  if (cueShownBy && cueShownBy !== show) cueShownBy(null);
  show(drop);
  cueShownBy = drop ? show : null;
}

function dragEnded(): void {
  cueShownBy?.(null);
  cueShownBy = null;
  draggedNow = null;
}

// The dragged entry, gone from the tree while it is dragged, as when its node is removed meanwhile, ends the drag: the
// browser tells an entry no longer on the page nothing, so its end of the drag never comes and the cue it led to stays.
export function useDragEndedWhenGone(node: NodeData): void {
  useEffect(() => () => {
    if (draggedNow?.read_path === node.path) dragEnded();
  }, [node.path]);
}

// What a failure of the second of the two moves that take a node to the end where the parent has no path, the entry
// moved back before it, leaves: the node stands before the entry, not after it, and nothing undoes the first move.
function backFailed(entry: NodeData, dragged: Dragged): (reason: string) => string {
  const name = dragged.read_path.slice(dragged.read_path.lastIndexOf('/') + 1);
  return (reason) => `${name} was moved before ${entry.name}, but ${entry.name} could not then be moved before it, so ${name} stands before ${entry.name}, not after it: ${reason}`;
}

// The place a node moved before other is at: beside other, under other's parent.
function besidePlace(moved: Dragged, other: NodeData): NodePlace {
  const parent = other.path.includes('/') ? `${other.path.slice(0, other.path.lastIndexOf('/'))}/` : '';
  return { file: other.file_named_by_tools, read_path: `${parent}${moved.read_path.slice(moved.read_path.lastIndexOf('/') + 1)}` };
}
// The drag and drop that move an entry's node through graph.batch, with the moves its generated client offers: dropped near an entry's top edge it goes
// before that node (moveBefore), near its bottom edge after it, which is before the next node of its kind (moveBefore)
// or, when the entry is the last of its kind, last under the entry's parent (moveUnder), or, where the parent has no path
// to move under, before the entry and the entry then before it (moveBefore twice); dropped in the middle of an
// entry of a type its practice lets it move under it goes there, last (moveUnder). Where the part of the entry it is
// over takes no move, the nearest that does is taken. While it is dragged over, show is told where it would go. A node
// whose client has no moveBefore, such as an outline example, is not dragged; an entry takes only a drop it can move.
export type NodeDragging = {
  draggable?: boolean;
  onDragStart?: (event: DragEvent) => void;
  onDragEnd?: () => void;
  onDragOver?: (event: DragEvent) => void;
  onDragLeave?: (event: DragEvent) => void;
  onDrop?: (event: DragEvent) => void;
};

// One move a drop could make: the edits it sends through graph.batch, where it draws the node at once, and, for a move
// of two edits, what a failure of the second leaves.
type DropMove = { edits: BatchEdit[]; to: TreePlace; laterFailed?: (reason: string) => string };

export function nodeDragging(node: NodeData, editing: NodeEditing, around: NodeAround = {}, show: (drop: NodeDrop | null) => void = () => undefined): NodeDragging {
  const views = editing.views.of(node);
  if (!views || !node.path) return around.children ? areaDropping(around.children, editing, show) : {};
  // Each move a drop of dragged here could make; after is null where dragged is next already, so a drop there moves nothing.
  const moves = (dragged: Dragged): Partial<Record<NodeDrop, DropMove | null>> => {
    if (dragged.read_path === node.path || node.path.startsWith(`${dragged.read_path}/`)) return {};
    const movedViews = editing.views.ofType(dragged.type);
    // The move_before its generated edits build, bound: a node whose tools move it before no other has none, so no drop moves it so.
    const edits = movedViews?.client(editing.api, dragged.file, dragged.read_path).edits;
    const moveBefore = edits?.moveBefore?.bind(edits);
    const before = moveBefore && dragged.type === node.type ? (other: NodeData): DropMove => ({ edits: [moveBefore(placeOf(other))], to: { before: other.node_id } }) : null;
    const under = (parent: NodeData | null | undefined): DropMove | undefined => (movedViews?.moveUnder && parent?.path && movedViews.movableUnder.includes(parent.type) ? { edits: [movedViews.moveUnder(dragged, placeOf(parent))], to: { under: parent.node_id } } : undefined);
    const next = around.next?.type === node.type ? around.next : null;
    const back = before && views.client(editing.api, node.file_named_by_tools, node.path).edits.moveBefore?.(besidePlace(dragged, node));
    const last = before ? under(around.parent) ?? (back ? { edits: [...before(node).edits, back], to: { after: node.node_id }, laterFailed: backFailed(node, dragged) } : undefined) : undefined;
    return {
      before: before?.(node),
      after: next ? (next.path === dragged.read_path ? null : before?.(next)) : last,
      inside: under(node),
    };
  };
  const dropAt = (event: DragEvent): { dragged: Dragged; drop: NodeDrop; move: DropMove } | null => {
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
    ...(views.client(editing.api, node.file_named_by_tools, node.path).edits.moveBefore ? {
      draggable: true,
      onDragStart: (event: DragEvent) => {
        draggedNow = { ...placeOf(node), type: node.type, node_id: node.node_id };
        event.dataTransfer.setData(DRAGGED, JSON.stringify(draggedNow));
      },
      onDragEnd: dragEnded,
    } : {}),
    onDragOver: (event: DragEvent) => {
      const found = event.dataTransfer.types.includes(DRAGGED) ? dropAt(event) : null;
      cueShown(show, found?.drop ?? null);
      if (found) event.preventDefault();
    },
    // Leaving the entry for the arrow or the name inside it is still over the entry, so the cue stays.
    onDragLeave: (event: DragEvent) => {
      if (!(event.relatedTarget instanceof Node && event.currentTarget.contains(event.relatedTarget))) cueShown(show, null);
    },
    onDrop: (event: DragEvent) => {
      const found = event.dataTransfer.types.includes(DRAGGED) ? dropAt(event) : null;
      dragEnded();
      if (!found) return;
      event.preventDefault();
      moveSent(editing, found.dragged, found.move);
    },
  };
}

// The move sent, the node drawn at its new place at once and as the graph answered it (moved); a failure goes to the
// failure pane, and the node back.
function moveSent(editing: NodeEditing, dragged: Dragged, move: DropMove): void {
  void moved(editing, dragged, move.edits, move.to, move.laterFailed).catch((error) => editFailed(error, `move ${dragged.read_path}`));
}

// An entry with no path, an area such as the Story Map, takes a node of a kind it holds dropped anywhere on it, and
// puts it first among those of its kind, before the first of them (Moves, card 283f5dc7c4af: a drop there did nothing
// and said nothing).
function areaDropping(children: NodeData[], editing: NodeEditing, show: (drop: NodeDrop | null) => void): NodeDragging {
  const moveFor = (dragged: Dragged | null): DropMove | null => {
    const first = dragged ? children.find((each) => each.type === dragged.type) : undefined;
    const movedViews = dragged && first && first.node_id !== dragged.node_id ? editing.views.ofType(dragged.type) : null;
    const edits = dragged && movedViews?.client(editing.api, dragged.file, dragged.read_path).edits;
    const moveBefore = edits ? edits.moveBefore?.bind(edits) : undefined;
    return moveBefore && first ? { edits: [moveBefore(placeOf(first))], to: { before: first.node_id } } : null;
  };
  return {
    onDragOver: (event: DragEvent) => {
      const move = event.dataTransfer.types.includes(DRAGGED) ? moveFor(draggedNow) : null;
      cueShown(show, move ? 'inside' : null);
      if (move) event.preventDefault();
    },
    onDragLeave: (event: DragEvent) => {
      if (!(event.relatedTarget instanceof Node && event.currentTarget.contains(event.relatedTarget))) cueShown(show, null);
    },
    onDrop: (event: DragEvent) => {
      const dragged = draggedNow;
      const move = event.dataTransfer.types.includes(DRAGGED) ? moveFor(dragged) : null;
      dragEnded();
      if (!move || !dragged) return;
      event.preventDefault();
      moveSent(editing, dragged, move);
    },
  };
}

// A name typed for a node. Enter ends it with the name typed; Escape, or leaving the field, ends it with no name, or
// calls onCancel when one is given, so a blank name sent on Enter reaches the graph, which says what is missing.
export function NameInput({ initial, label, onDone, onCancel }: { initial: string; label: string; onDone: (name: string) => void; onCancel?: () => void }) {
  const [name, setName] = useState(initial);
  const cancel = () => (onCancel ? onCancel() : onDone(''));
  return (
    <input
      autoFocus
      className="node-name-input"
      aria-label={label}
      placeholder={label}
      value={name}
      onChange={(event) => setName(event.target.value)}
      onKeyDown={(event) => { if (event.key === 'Enter') onDone(name.trim()); if (event.key === 'Escape') cancel(); }}
      onBlur={cancel}
    />
  );
}
