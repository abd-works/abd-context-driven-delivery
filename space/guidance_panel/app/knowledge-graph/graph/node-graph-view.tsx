import { useState, type DragEvent } from 'react';
import type { CddApi } from '@cdd/cdd-shared';
import type { NodeData } from '@cdd/harness/graph/graph';
import { failures } from './graph-page';
import { placeOf, type NodeGraphViews, type NodePlace } from './node-graph-views';

// What a tree entry edits its node with: the views its practice registered, the page's API, and what to do once an edit
// has changed the graph, which is to read the trees again.
export type NodeEditing = { views: NodeGraphViews; api: CddApi; onEdited: () => Promise<void> };

const DRAGGED = 'application/x-cdd-node-place';

// The edits on one entry of the tree, each through its node's generated client: rename in place, remove, Add Child To,
// and drag the entry before another of its kind. A node whose practice registered no views offers none.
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
          <select className="node-edit" data-testid="node-add-child" value="" title="Add Child To" onChange={(event) => setAdding(event.target.value)}>
            <option value="">＋</option>
            {views.children.map((child) => <option key={child.label} value={child.label}>{child.label}</option>)}
          </select>
        )
      ) : null}
    </span>
  );
}

// The drag that moves an entry's node before another of the same type, through the dragged node's moveBefore.
export function nodeDragging(node: NodeData, editing: NodeEditing) {
  const views = editing.views.of(node);
  if (!views) return {};
  return {
    draggable: true,
    onDragStart: (event: DragEvent) => event.dataTransfer.setData(DRAGGED, JSON.stringify({ ...placeOf(node), type: node.type })),
    onDragOver: (event: DragEvent) => { if (event.dataTransfer.types.includes(DRAGGED)) event.preventDefault(); },
    onDrop: (event: DragEvent) => {
      const dragged = JSON.parse(event.dataTransfer.getData(DRAGGED) || 'null') as (NodePlace & { type: string }) | null;
      if (!dragged || dragged.type !== node.type || dragged.read_path === node.path) return;
      event.preventDefault();
      const moved = views.client(editing.api, dragged.file, dragged.read_path);
      void moved.moveBefore(placeOf(node)).then(editing.onEdited, (error) => failures.failWith(error, `move ${dragged.read_path}`));
    },
  };
}

function NameInput({ initial, label, onDone }: { initial: string; label: string; onDone: (name: string) => void }) {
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
