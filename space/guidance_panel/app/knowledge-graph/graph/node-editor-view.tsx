import { useMemo } from 'react';
import type { NodeData } from '@cdd/harness/graph/graph';
import type { NodeEditing } from './node-graph-view';

// The chosen node's fields, drawn by its practice's generated whole view over its generated client, holding what
// the graph answered of the node, so each field is saved through the operation that changes it. A node whose practice registered no views shows nothing here.
export function NodeEditorView({ node, editing }: { node: NodeData | null; editing: NodeEditing }) {
  const views = node ? editing.views.of(node) : null;
  const whole = useMemo(() => (node && views ? views.whole(editing.api, node) : null), [node, views, editing.api]);
  if (!node || !whole) return null;
  return (
    <details key={node.node_id} className="node-editor" data-testid="node-editor">
      <summary>Edit {node.name}</summary>
      {whole}
    </details>
  );
}
