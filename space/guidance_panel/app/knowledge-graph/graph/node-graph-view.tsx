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

// The drag and drop that move an entry's node through its generated client: dropped on an entry of its own type it goes
// before that node (moveBefore), dropped on an entry of a type its practice lets it move under it goes there, last
// (moveUnder). A node whose client has no moveBefore, such as an outline example, is not dragged; an entry takes only a
// drop it can move.
export type NodeDragging = { draggable?: boolean; onDragStart?: (event: DragEvent) => void; onDragOver?: (event: DragEvent) => void; onDrop?: (event: DragEvent) => void };

export function nodeDragging(node: NodeData, editing: NodeEditing): NodeDragging {
  const views = editing.views.of(node);
  if (!views) return {};
  const movedOf = (dragged: NodePlace & { type: string }) => {
    if (dragged.read_path === node.path) return null;
    const moved = editing.views.ofType(dragged.type);
    const client = moved?.client(editing.api, dragged.file, dragged.read_path);
    if (dragged.type === node.type) return client?.moveBefore ? () => client.moveBefore!(placeOf(node)) : null;
    return client?.moveUnder && moved?.movesUnder?.includes(node.type) ? () => client.moveUnder!(placeOf(node)) : null;
  };
  return {
    ...(views.client(editing.api, node.source?.file ?? '', node.path).moveBefore ? {
      draggable: true,
      onDragStart: (event: DragEvent) => event.dataTransfer.setData(DRAGGED, JSON.stringify({ ...placeOf(node), type: node.type })),
    } : {}),
    onDragOver: (event: DragEvent) => { if (event.dataTransfer.types.includes(DRAGGED)) event.preventDefault(); },
    onDrop: (event: DragEvent) => {
      const dragged = JSON.parse(event.dataTransfer.getData(DRAGGED) || 'null') as (NodePlace & { type: string }) | null;
      const move = dragged ? movedOf(dragged) : null;
      if (!dragged || !move) return;
      event.preventDefault();
      void move().then(editing.onEdited, (error) => failures.failWith(error, `move ${dragged.read_path}`));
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
