import { useMemo, useState } from 'react';
import type { NodeData } from '../../../harness/graph/web/generated/graph';
import { EditsSentThrough } from '@cdd/harness/graph/node-edits-views';
import { NodeAddView } from '@cdd/harness/graph/node-add-view';
import { NameInput } from '@cdd/harness/graph/node-graph-view';
import { added, childAddings, editFailed, renamed, type NodeEditing } from '@cdd/harness/graph/node-edits';
import { NodeCommentView } from '@guidance-panel/shared/files/node-comment-view';

// The node's own values, drawn by its practice's generated whole view over its generated client, holding what the graph
// answered of the node, so each is saved through the operation that changes it, sent through the Node Editor's sending
// (EditsSentThrough), so a value saved is said Saving and Saved where every edit of the page is; the whole view shows a box only for a
// value the page can read or one that can be added. Under it, Add Child To offers the children
// its kind declares in Python (NodeKind.childKinds), each added by the node's own node tool through graph.batch, and Rename, which renames it by its own node tool through graph.batch, as the
// ✎ on the node's tree entry, which opens it here, once did in place. It offers no Remove: the tree's ✕ removes a node,
// and asks first. A node whose practice registered no views says so.
export function NodeEditorView({ node, editing }: { node: NodeData; editing: NodeEditing }) {
  const views = editing.views.of(node);
  const whole = useMemo(() => (views ? views.whole(editing.api, node) : null), [node, views, editing.api]);
  return (
    <div className="node-editor-view" key={node.node_id}>
      <NodeCommentView node={node}>
        <h2 className="node-editor-name">Edit {node.name}</h2>
      </NodeCommentView>
      {views ? (
        <>
          <EditsSentThrough sending={editing.sending}>{whole}</EditsSentThrough>
          <Renaming node={node} editing={editing} />
          <ChildAdding node={node} editing={editing} />
        </>
      ) : (
        <p className="node-editor-note">{`${node.type_label || node.type} nodes have no editor in their practice yet.`}</p>
      )}
    </div>
  );
}

// Rename: a field holding the node's name, renamed by its own node tool through graph.batch on Enter (renamed); Escape
// puts the name back.
function Renaming({ node, editing }: { node: NodeData; editing: NodeEditing }) {
  const views = editing.views.of(node);
  const [name, setName] = useState(node.name);
  if (!views) return null;
  const rename = async () => {
    const typed = name.trim();
    if (!typed || typed === node.name) return;
    try {
      await renamed(editing, node, typed);
    } catch (error) {
      editFailed(editing, error, `rename ${node.name}`);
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
  const addings = childAddings(editing, node);
  if (addings.length === 0) return null;
  const add = async (label: string, name: string) => {
    const creation = addings.find((each) => each.label === label);
    if (!creation || !name) return;
    try {
      await added(editing, node, creation, name);
    } catch (error) {
      editFailed(editing, error, `add ${label} to ${node.name}`);
    }
  };
  return (
    <p className="node-editor-children">
      <span>Add Child To {node.name}</span>
      {adding ? (
        <NameInput initial="" label={`New ${adding}`} onDone={(name) => { const label = adding; setAdding(''); void add(label, name); }} />
      ) : (
        <NodeAddView name={node.name} labels={addings.map((child) => child.label)} onChoose={setAdding} />
      )}
    </p>
  );
}
