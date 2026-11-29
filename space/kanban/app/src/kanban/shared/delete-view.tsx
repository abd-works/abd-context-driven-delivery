import type { KeyboardEvent } from 'react'

import { useBoard } from './board-context'

// The Delete dialog, which asks before a ticket or a backlog item goes, since that cannot be undone. It is the board's own
// dialog, not the browser's confirm, which Claude's Browser pane answers Cancel without showing.
export function DeleteDialogView() {
  const { page, state } = useBoard()
  const deletion = state.deleting
  if (!deletion) return null
  const cancel = () => page.store.change({ deleting: null })
  const remove = () => {
    page.store.change({ deleting: null })
    void deletion.remove()
  }
  const pressed = (event: KeyboardEvent) => {
    if (event.key === 'Escape') cancel()
  }
  return (
    <div className="dialog-backdrop" onKeyDown={pressed}>
      <div role="dialog" aria-modal="true" aria-labelledby="delete-title" className="dialog">
        <h2 id="delete-title">Delete {deletion.title}</h2>
        <p>{deletion.question} This cannot be undone.</p>
        <div className="dialog-actions">
          <button className="action" type="button" autoFocus onClick={cancel}>
            Cancel
          </button>
          <button className="action primary" type="button" onClick={remove}>
            Delete
          </button>
        </div>
      </div>
    </div>
  )
}
