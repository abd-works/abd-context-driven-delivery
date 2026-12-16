import type { Saving } from './drawn-edits';

// What a view says of the edits sent, the same in every view that edits the graph (the Knowledge Graph, the Node
// Editor and the Story UI): Saving while one is unanswered, Saved once every one is, or why the last failed; nothing
// before the first (DrawnEdits).
export function SavingView({ saving }: { saving: Saving }) {
  if (saving.state === 'idle') return null;
  const said = saving.state === 'saving' ? 'Saving…' : saving.state === 'saved' ? 'Saved' : `Not saved: ${saving.reason}`;
  return <p className={`edit-saving is-${saving.state}`} role="status" data-testid="edit-saving">{said}</p>;
}
