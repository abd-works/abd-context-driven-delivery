import type { Saving } from './drawn-edits';
import './saving.css';

// What a view says of the edits sent, the same in every view that edits the graph (the Knowledge Graph, the Node
// Editor and the Story UI): Saving while one is unanswered, Saved once every one is, with what their answers said under
// it, such as why a node removed stays, or why the last failed; nothing before the first (DrawnEdits).
export function SavingView({ saving }: { saving: Saving }) {
  if (saving.state === 'idle') return null;
  const said = saving.state === 'saving' ? 'Saving…' : saving.state === 'saved' ? 'Saved' : `Not saved: ${saving.reason}`;
  const note = saving.state === 'saved' ? saving.note : undefined;
  return (
    <p className={`edit-saving is-${saving.state}`} role="status" data-testid="edit-saving">
      {said}
      {note ? <span className="edit-saving-note" data-testid="edit-saving-note">{note}</span> : null}
    </p>
  );
}
