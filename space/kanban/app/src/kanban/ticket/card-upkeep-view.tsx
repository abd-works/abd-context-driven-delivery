import { useBoard } from '../shared/board-context'
import { openingOf } from '../shared/text-opening'
import { SessionActionIcon } from '../shared/icons'
import { CardFieldView, withoutSelecting } from '../shared/card-field-view'
import type { CardField } from '../shared/card-field-view'
import type { TicketClient } from './ticket-client'

const ADD_CHILD: CardField = { action: 'child', label: 'Add child', hint: 'Add a child ticket', field: 'Child title', placeholder: 'Child title, then Enter' }
const EDIT_TEXT: CardField = { action: 'text', label: 'Edit text', hint: 'Edit what this ticket is about', field: 'Ticket text', placeholder: 'Text; Enter saves, Shift+Enter adds a line', isText: true }
const TAG: CardField = { action: 'tag', label: 'Tag', hint: "Tag this ticket's session", field: 'Tag', placeholder: 'Tag, then Enter' }

// A child added by hand: the plus opens a title field on the card, Enter adds the child, Escape leaves it.
export function AddChildView({ ticket }: { ticket: TicketClient }) {
  return <CardFieldView shape={ADD_CHILD} isOff={ticket.client.isClosed || ticket.client.isMain} onEnter={title => ticket.client.addChild(title)} />
}

// What the ticket's work is about, written in the idea file its session folder keeps; the field starts from its text.
export function EditTextView({ ticket }: { ticket: TicketClient }) {
  return <CardFieldView shape={EDIT_TEXT} isOff={!ticket.client.canEdit} typedAtFirst={ticket.client.text} onEnter={text => ticket.editText(text)} />
}

function TagView({ ticket }: { ticket: TicketClient }) {
  return <CardFieldView shape={TAG} isOff={!ticket.client.canEdit} onEnter={word => ticket.client.tag(word)} />
}

// Delete removes the ticket and its whole session folder, which cannot be undone, so the board's Delete dialog asks first.
function DeleteView({ ticket }: { ticket: TicketClient }) {
  const { page } = useBoard()
  const asked = () => page.store.change({ deleting: { title: ticket.client.title, question: `Delete ${ticket.client.title} and its session folder?`, remove: () => ticket.delete() } })
  return (
    <button className="file-view" aria-label="Delete" title="Delete this ticket and its session folder" disabled={ticket.client.isMain} onClick={withoutSelecting(asked)}>
      <SessionActionIcon action="delete" />
    </button>
  )
}

// What an open card offers for keeping its ticket up to date: its text, its tags, and deleting it.
export function CardUpkeepView({ ticket }: { ticket: TicketClient }) {
  return (
    <div className="card-upkeep">
      <EditTextView ticket={ticket} />
      <TagView ticket={ticket} />
      <DeleteView ticket={ticket} />
    </div>
  )
}

// What a ticket is about, on its open card only: the opening paragraphs of its idea file and a link that opens the file.
function TicketTextView({ ticket }: { ticket: TicketClient }) {
  const { page } = useBoard()
  const file = `${ticket.client.name}.md`
  const path = ticket.client.session.session_file.replace(/session\.json$/, file)
  const { opening, isCut } = openingOf(ticket.client.text)
  return (
    <>
      <div className="ticket-text">{opening}</div>
      <button className="ticket-text-link" title={`Open ${file}`} onClick={withoutSelecting(() => page.editorApp.openFilesOn(ticket.client, { file: path }))}>
        {isCut ? `More in ${file}` : file}
      </button>
    </>
  )
}

// What a ticket is about and the words it is tagged with, under its title on its card; the text only once it is open.
export function CardNotesView({ ticket, showsText }: { ticket: TicketClient; showsText: boolean }) {
  return (
    <>
      {showsText && ticket.client.text ? <TicketTextView ticket={ticket} /> : null}
      {ticket.client.tags.length ? (
        <div className="ticket-tags" aria-label="Tags">
          {ticket.client.tags.map(tag => (
            <span key={tag} className="ticket-tag">
              {tag}
            </span>
          ))}
        </div>
      ) : null}
    </>
  )
}
