import { useState } from 'react';
import { removalAsked } from '@cdd/harness/graph/node-view';

// The ✕ of a node in a tree, in the Knowledge Graph and the File Explorer alike. It asks in the page the question the
// node says (removalAsked: removal_question, made by the Python node, what goes with it, word for word as the Story UI
// asks it; the plain question from its kind and name for a node that says none, such as a file), with
// Yes and No beside the entry, and never with the browser's own question (window.confirm): the Claude app's
// built-in browser answers Cancel to that, so no node could be removed there (the person, 2026-12-18). Yes removes; No,
// Escape or pressing anywhere else leaves the node.
export function NodeRemoveView({ node, onRemove }: { node: { name: string; type_label: string; removal_question: string }; onRemove: () => void }) {
  const { name } = node;
  const [asking, setAsking] = useState(false);
  if (!asking) return <button type="button" className="node-edit" title="Remove" aria-label={`Remove ${name}`} data-testid="node-remove" onClick={() => setAsking(true)}>✕</button>;
  return (
    <span className="node-remove-ask" role="group" aria-label={`Remove ${name}?`} data-testid="node-remove-ask" onKeyDown={(event) => { if (event.key === 'Escape') setAsking(false); }} onBlur={(event) => { if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setAsking(false); }}>
      <span className="node-remove-question">{removalAsked(node)}</span>
      <button type="button" className="node-edit" autoFocus data-testid="node-remove-yes" onClick={() => { setAsking(false); onRemove(); }}>Yes</button>
      <button type="button" className="node-edit" data-testid="node-remove-no" onClick={() => setAsking(false)}>No</button>
    </span>
  );
}
