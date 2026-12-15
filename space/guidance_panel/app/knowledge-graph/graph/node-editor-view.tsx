import { useMemo } from 'react';
import type { NodeData } from '@cdd/harness/graph/graph';
import type { NodeEditing } from './node-graph-view';

// The chosen node's fields, drawn by its practice's generated whole view over its generated client, so each field is
// saved through the operation that changes it. A node whose practice registered no views shows nothing here.
export function NodeEditorView({ node, editing }: { node: NodeData | null; editing: NodeEditing }) {
  const views = node ? editing.views.of(node) : null;
  const client = useMemo(() => (node && views ? views.client(editing.api, node.source?.file ?? '', node.path) : null), [node?.node_id, node?.path, views]);
  if (!node || !views || !client) return null;
  return (
    <section className="node-editor" data-testid="node-editor">
      {views.whole(client)}
    </section>
  );
}
