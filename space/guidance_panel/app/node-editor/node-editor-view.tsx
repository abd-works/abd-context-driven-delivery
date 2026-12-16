import { useMemo, useState } from 'react';
import type { NodeData } from '@cdd/harness/graph/graph';
import { NodeAddView } from '../knowledge-graph/graph/node-add-view';
import { NameInput, type NodeEditing } from '../knowledge-graph/graph/node-graph-view';
import { failures } from '../knowledge-graph/graph/graph-page';

// The node's own values, drawn by its practice's generated whole view over its generated client, holding what the graph
// answered of the node, so each is saved through the operation that changes it; the whole view shows a box only for a
// value the page can read or one that can be added (stories-node-views.tsx). Under it, Add Child To offers the children
// its practice allows, each added by the node's own operation. It offers no Remove: the tree's ✕ removes a node, and
// asks first. A node whose practice registered no views says so.
export function NodeEditorView({ node, editing }: { node: NodeData; editing: NodeEditing }) {
  const views = editing.views.of(node);
  const whole = useMemo(() => (views ? views.whole(editing.api, node) : null), [node, views, editing.api]);
  return (
    <div className="node-editor-view" key={node.node_id}>
      <h2 className="node-editor-name">Edit {node.name}</h2>
      {views ? (
        <>
          {whole}
          <ChildAdding node={node} editing={editing} />
        </>
      ) : (
        <p className="node-editor-note">{`${node.type_label || node.type} nodes have no editor in their practice yet.`}</p>
      )}
    </div>
  );
}

// Add Child To: the + that opens the children the node's practice allows, then a field for the new child's name.
function ChildAdding({ node, editing }: { node: NodeData; editing: NodeEditing }) {
  const views = editing.views.of(node);
  const [adding, setAdding] = useState('');
  if (!views || views.children.length === 0) return null;
  const add = async (label: string, name: string) => {
    const child = views.children.find((each) => each.label === label);
    if (!child || !name) return;
    try {
      await child.add(views.client(editing.api, node.source?.file ?? '', node.path), name);
      await editing.onEdited();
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
