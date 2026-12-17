import type { KeyboardEvent } from 'react'

import { useBoard } from '../shared/board-context'
import type { RootChoice, ShownAreas } from '../shared/board-store'
import { AreasView } from './areas-view'
import type { TicketClient } from './ticket-client'

const WHOLE_REPOSITORY = 'whole repository'

const shownPath = (path: string): string => path || WHOLE_REPOSITORY

// The folder the ticket's session works in, with what changes it.
function WorkpathView({ ticket }: { ticket: TicketClient }) {
  const { page } = useBoard()
  const workpath = ticket.client.session.workpath
  return (
    <div className="workpath-line">
      <span className="workpath-label">Works in</span>
      <span className="folder-path" title={shownPath(workpath)}>
        {shownPath(workpath)}
      </span>
      <button className="action small" type="button" aria-label="Change the workpath" onClick={() => void page.roots.browse(workpath)}>
        Change
      </button>
    </div>
  )
}

// The ticket's workpath, then the three areas its session narrows the repository's graph to. Where each practice writes
// is no ticket's to choose: the repository's .context/config.json names it.
function WorkpathAndAreasView({ ticket, areas }: { ticket: TicketClient; areas: ShownAreas | null }) {
  const { page } = useBoard()
  return (
    <>
      <WorkpathView ticket={ticket} />
      <AreasView areas={areas} />
      <div className="dialog-actions">
        <button className="action" type="button" title="The ticket's chat works the three areas out from the repository's graph and asks you to confirm them" onClick={() => void page.areas.setUpWithChat()}>
          Set up with the chat
        </button>
        <button className="action primary" type="button" autoFocus onClick={() => page.roots.close()}>
          Done
        </button>
      </div>
    </>
  )
}

function FolderBrowserView({ browsing }: { browsing: NonNullable<RootChoice['browsing']> }) {
  const { page } = useBoard()
  return (
    <>
      <div className="folder-place">
        <button className="action small" type="button" disabled={!browsing.path} onClick={() => void page.roots.up()}>
          Up
        </button>
        <span className="folder-path">{shownPath(browsing.path)}</span>
      </div>
      <FolderListView browsing={browsing} />
      <div className="dialog-actions">
        <button className="action" type="button" onClick={() => page.roots.stopBrowsing()}>
          Cancel
        </button>
        <button className="action primary" type="button" autoFocus onClick={() => void page.roots.use()}>
          Use {shownPath(browsing.path)}
        </button>
      </div>
    </>
  )
}

// The folders inside the one browsed, each a press that browses into it.
function FolderListView({ browsing }: { browsing: NonNullable<RootChoice['browsing']> }) {
  const { page } = useBoard()
  const name = (folder: string) => folder.split('/').at(-1)
  return (
    <div className="folder-list" role="list" aria-label="Folders">
      {browsing.folders.length ? (
        browsing.folders.map(folder => (
          <button key={folder} className="folder-entry-button" role="listitem" type="button" onClick={() => void page.roots.browse(folder)}>
            {name(folder)}/
          </button>
        ))
      ) : (
        <span className="area-note">No folders inside.</span>
      )}
    </div>
  )
}

function headingOf(choice: RootChoice, ticket: TicketClient | undefined): string {
  const subject = choice.startingItem ? choice.startingItem.title : (ticket?.client.title ?? '')
  if (!choice.browsing) return `Areas of ${subject}`
  return `Where ${subject} works`
}

export function RootChoiceView() {
  const { page, state } = useBoard()
  const choice = state.rootChoice
  if (!choice) return null
  const ticket = page.roots.ticket
  const pressed = (event: KeyboardEvent) => {
    if (event.key === 'Escape') page.roots.close()
  }
  return (
    <div className="dialog-backdrop" onKeyDown={pressed}>
      <div role="dialog" aria-modal="true" aria-labelledby="areas-title" className="dialog areas-dialog">
        <h2 id="areas-title">{headingOf(choice, ticket)}</h2>
        {choice.browsing ? <FolderBrowserView browsing={choice.browsing} /> : ticket ? <WorkpathAndAreasView ticket={ticket} areas={choice.areas} /> : null}
      </div>
    </div>
  )
}
