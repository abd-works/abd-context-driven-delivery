import { useMemo, useState } from 'react';
import type { NodeData } from '@cdd/harness/graph/graph';
import { NodeAddView } from '../knowledge-graph/graph/node-add-view';
import { NameInput, type NodeEditing } from '../knowledge-graph/graph/node-graph-view';
import { added, childCreations } from '../knowledge-graph/graph/node-edits';
import { failures } from '../knowledge-graph/graph/graph-page';

// The node's own values, drawn by its practice's generated whole view over its generated client, holding what the graph
// answered of the node, so each is saved through the operation that changes it; the whole view shows a box only for a
// value the page can read or one that can be added (stories-node-views.tsx). Under it, Add Child To offers the children
// its practice allows, each added by the node's own node tool through graph.batch, and Rename, which renames it by its own operation, as the
// ✎ on the node's tree entry, which opens it here, once did in place. It offers no Remove: the tree's ✕ removes a node,
// and asks first. A node whose practice registered no views says so.
export function NodeEditorView({ node, editing }: { node: NodeData; editing: NodeEditing }) {
  const views = editing.views.of(node);
  const whole = useMemo(() => (views ? views.whole(editing.api, node) : null), [node, views, editing.api]);
  return (
    <div className="node-editor-view" key={node.node_id}>
      <h2 className="node-editor-name">Edit {node.name}</h2>
      {views ? (
        <>
          {whole}
          <Renaming node={node} editing={editing} />
          <ChildAdding node={node} editing={editing} />
        </>
      ) : (
        <p className="node-editor-note">{`${node.type_label || node.type} nodes have no editor in their practice yet.`}</p>
      )}
    </div>
  );
}

// Rename: a field holding the node's name, renamed by its own operation on Enter; Escape puts the name back.
function Renaming({ node, editing }: { node: NodeData; editing: NodeEditing }) {
  const views = editing.views.of(node);
  const [name, setName] = useState(node.name);
  if (!views) return null;
  const rename = async () => {
    const renamed = name.trim();
    if (!renamed || renamed === node.name) return;
    try {
      await editing.sending.sent((trees) => trees.withRenamed(node.node_id, renamed), () => views.client(editing.api, node.file_named_by_tools, node.path).rename(renamed));
    } catch (error) {
      failures.failWith(error, `rename ${node.name}`);
    }
  };
  return (
    <p className="node-editor-rename">
      <label>
        <span>Rename</span>
        <input className="node-name-input" aria-label="Rename" value={name} onChange={(event) => setName(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter') void rename(); if (event.key === 'Escape') setName(node.name); }} />
      </label>
    </p>
  );
}

// Add Child To: the + that opens the children the node's practice allows, then a field for the new child's name.
function ChildAdding({ node, editing }: { node: NodeData; editing: NodeEditing }) {
  const views = editing.views.of(node);
  const [adding, setAdding] = useState('');
  if (!views || views.children.length === 0) return null;
  const add = async (label: string, name: string) => {
    const creation = childCreations(node, views.children).find((each) => each.label === label);
    if (!creation || !name) return;
    try {
      await added(editing, node.node_id, creation, name);
    } catch (error) {
      failures.failWith(error, `add ${label} to ${node.name}`);
    }
  };
  return (
    <p className="node-editor-children">
      <span>Add Child To {node.name}</span>
      {adding ? (
        <NameInput initial="" label={`New ${adding}`} onDone={(name) => { const label = adding; setAdding(''); void add(label, name); }} />
      ) : (
        <NodeAddView name={node.name} labels={views.children.map((child) => child.label)} onChoose={setAdding} />
      )}
    </p>
  );
}
