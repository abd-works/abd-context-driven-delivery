import type { MouseEvent } from 'react'

import { useBoard } from '../shared/board-context'
import { FileViewIcon } from '../shared/icons'
import type { TicketClient } from './ticket-client'

// Opens the guidance page on the ticket's session, its file panes on, from a card or a fidelity's action bar.
export function FileViewsView({ ticket }: { ticket: TicketClient }) {
  const { page } = useBoard()
  // A press on a card would also select it; opening its files is enough.
  const opened = (event: MouseEvent) => {
    if (event.currentTarget.closest('.ticket-card')) event.stopPropagation()
    void page.editorApp.openFilesOn(ticket.client)
  }
  return (
    <span className="file-views">
      <button className="file-view" aria-label="files" title="View the files" onClick={opened}>
        <FileViewIcon mode="files" />
      </button>
      <GraphWidgetView ticket={ticket} />
    </span>
  )
}

// Opens the Graph app on the ticket's worktree, where its session is the open one, so the graph shows the ticket's
// three areas and only the practices it works on. A ticket not yet activated has no worktree to open it on.
function GraphWidgetView({ ticket }: { ticket: TicketClient }) {
  const { page } = useBoard()
  const hint = ticket.client.worktree ? "Open the knowledge graph on this ticket's areas" : 'Activate this ticket to open its knowledge graph'
  const opened = (event: MouseEvent) => {
    if (event.currentTarget.closest('.ticket-card')) event.stopPropagation()
    void page.editorApp.openOn(page.editorApp.graph, ticket.client.worktree)
  }
  return (
    <button className="file-view" aria-label="graph" title={hint} disabled={!ticket.client.worktree} onClick={opened}>
      <FileViewIcon mode="graph" />
    </button>
  )
}
