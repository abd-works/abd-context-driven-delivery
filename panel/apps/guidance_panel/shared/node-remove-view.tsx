import { NodeRemoval, type RemovableNode } from '@cdd/harness/graph/node-view';

// The ✕ of a node in a tree, in the Knowledge Graph and the File Explorer alike: the look of the base's one ask before a
// removal (NodeRemoval), which asks the question the node says, word for word as the Story UI asks it, with Yes and No
// beside the entry, and never with the browser's own question (window.confirm): the Claude app's built-in browser
// answers Cancel to that, so no node could be removed there (the person, 2026-12-18). Yes removes; No, Escape or
// pressing anywhere else leaves the node.
export function NodeRemoveView({ node, onRemove }: { node: RemovableNode; onRemove: () => void }) {
  const { name } = node;
  return (
    <NodeRemoval node={node} onRemove={onRemove}>
      {(asked) => !asked.asking
        ? <button type="button" className="node-edit" title="Remove" aria-label={`Remove ${name}`} data-testid="node-remove" onClick={asked.ask}>✕</button>
        : (
          <span ref={asked.heldIn} className="node-remove-ask" role="group" aria-label={`Remove ${name}?`} data-testid="node-remove-ask">
            <span className="node-remove-question">{asked.question}</span>
            <button type="button" className="node-edit" autoFocus data-testid="node-remove-yes" onClick={asked.confirm}>Yes</button>
            <button type="button" className="node-edit" data-testid="node-remove-no" onClick={asked.cancel}>No</button>
          </span>
        )}
    </NodeRemoval>
  );
}
