import type { KeyboardEvent } from 'react'

import { useBoard } from '../shared/board-context'
import type { RootChoice } from '../shared/board-store'
import { TICKET_ROOT } from './root-choice-client'
import type { TicketClient } from './ticket-client'

const WHOLE_REPOSITORY = 'whole repository'

const shownPath = (path: string): string => path || WHOLE_REPOSITORY

function RootLineView({ label, root, onChange }: { label: string; root: string; onChange: () => void }) {
  return (
    <div className="root-line">
      <span className="root-label">{label}</span>
      <span className="root-path" title={shownPath(root)}>
        {shownPath(root)}
      </span>
      <span className="root-buttons">
        <button className="action small" type="button" aria-label={`Change the root of ${label}`} onClick={onChange}>
          Change
        </button>
      </span>
    </div>
  )
}

// The ticket's workpath; each practice writes where the repository's .context/config.json names, else its default folder.
function RootsListView({ ticket }: { ticket: TicketClient }) {
  const { page } = useBoard()
  return (
    <>
      <RootLineView label="Session" root={ticket.session.workpath} onChange={() => void page.roots.browse(TICKET_ROOT, ticket.session.workpath)} />
      <div className="dialog-actions">
        <button className="action" type="button" title="The ticket's chat works out the session's three areas from the repository's graph, the primary area of change, the areas impacted and the areas depended on, and asks you to confirm them" onClick={() => void setUpWithChat()}>
          Set up with the chat
        </button>
        <button className="action primary" type="button" autoFocus onClick={() => page.roots.close()}>
          Done
        </button>
      </div>
    </>
  )

  async function setUpWithChat(): Promise<void> {
    await ticket.chatPrompts.fillSetUpAreas()
    page.roots.close()
  }
}

function FolderBrowserView({ browsing }: { browsing: NonNullable<RootChoice['browsing']> }) {
  const { page } = useBoard()
  return (
    <>
      <div className="folder-place">
        <button className="action small" type="button" disabled={!browsing.path} onClick={() => void page.roots.up()}>
          Up
        </button>
        <span className="root-path">{shownPath(browsing.path)}</span>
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
          <button key={folder} className="folder-entry-button" role="listitem" type="button" onClick={() => void page.roots.browse(browsing.target, folder)}>
            {name(folder)}/
          </button>
        ))
      ) : (
        <span className="root-standing">No folders inside.</span>
      )}
    </div>
  )
}

function headingOf(choice: RootChoice, ticket: TicketClient | undefined): string {
  const subject = choice.startingItem ? choice.startingItem.title : (ticket?.title ?? '')
  if (!choice.browsing) return `Roots of ${subject}`
  if (choice.startingItem) return `Where ${subject} works`
  return `Session root of ${subject}`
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
      <div role="dialog" aria-modal="true" aria-labelledby="roots-title" className="dialog roots-dialog">
        <h2 id="roots-title">{headingOf(choice, ticket)}</h2>
        {choice.browsing ? <FolderBrowserView browsing={choice.browsing} /> : ticket ? <RootsListView ticket={ticket} /> : null}
      </div>
    </div>
  )
}
