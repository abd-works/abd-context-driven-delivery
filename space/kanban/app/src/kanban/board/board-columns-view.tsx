import { useEffect, useState } from 'react'
import type { DragEvent, KeyboardEvent, ReactNode } from 'react'

import type { BacklogItemClient } from '../backlog-item/backlog-item-client'
import { BacklogCardView, ComposerView } from '../backlog-item/backlog-item-view'
import { leaveParent } from '../ticket/card-drag'
import { TicketCardView } from '../ticket/ticket-card-view'
import type { CardSpot } from '../ticket/ticket-card-view'
import type { TicketClient } from '../ticket/ticket-client'
import { useBoard } from '../shared/board-context'
import { WHOLE_BOARD } from './bot-lanes-client'
import type { BoardLane, BotLane } from './bot-lanes-client'
import type { ColumnClient } from './column-client'
import type { GivenBot } from '../shared/bot-tag'
import { StageHeadView } from '../shared/stage-head-view'

function WipLimitFieldView({ column }: { column: ColumnClient }) {
  const { page } = useBoard()
  const [text, setText] = useState(String(column.wipLimit))
  const submit = () => void column.submitWipLimit(text)
  const pressed = (event: KeyboardEvent) => {
    if (event.key === 'Enter') submit()
    if (event.key === 'Escape') page.layout.cancelLimit()
  }
  return <input type="number" min="1" className="limit-field" aria-label={`WIP limit for ${column.name}`} value={text} onChange={event => setText(event.target.value)} onBlur={submit} onKeyDown={pressed} autoFocus />
}

function WipLimitView({ column }: { column: ColumnClient }) {
  const { page, state } = useBoard()
  const limit = column.wipLimit
  return (
    <span className={column.isOverLimit ? 'stage-count is-over-limit' : 'stage-count'}>
      <span>{column.count}</span>
      <span>/</span>
      {state.editingLimit === column.name ? (
        <WipLimitFieldView column={column} />
      ) : (
        <button className="limit-button" aria-label={`WIP limit for ${column.name} is ${limit}. Edit`} title="Edit WIP limit" onClick={() => page.layout.editLimit(column.name)}>
          {limit}
        </button>
      )}
    </span>
  )
}

function CollapseColumnView({ column }: { column: ColumnClient }) {
  const { page } = useBoard()
  return (
    <button className="icon-button collapse-column" aria-label={`Collapse ${column.name}`} title={`Collapse ${column.name}`} onClick={() => page.layout.toggleColumn(column.name)}>
      ‹
    </button>
  )
}

function EdgeHeadView({ column }: { column: ColumnClient }) {
  const { page } = useBoard()
  return (
    <div className="edge-head">
      <span>{column.name.toUpperCase()}</span>
      <span className="edge-count">
        <span>{column.count}</span>
        {column.isBacklog ? (
          <button className="icon-button add-item" aria-label="New backlog ticket" title="New backlog ticket" onClick={() => page.draft.open()}>
            +
          </button>
        ) : null}
        <CollapseColumnView column={column} />
      </span>
    </div>
  )
}

// A column's lists of cards: all of them, or the ones of one lane.
type ListsProps = { column: ColumnClient; lane: BoardLane }

// The Backlog's or Complete's one list: its backlog items, then its tickets, taking a ticket or a stacked item dropped on it.
function EdgeCardsView({ column, lane }: ListsProps) {
  return (
    <div className="card-lists is-single">
      <DropZoneView
        className="card-list"
        lane={lane}
        accepts={ticket => ticket.drops.canDropOn(column.name)}
        holds={ticket => ticket.client.column.name === column.name}
        onDrop={(ticket, _event, given) => ticket.drops.dropOn(column.name, given)}
        acceptsItem={(item, given) => column.isBacklog && (item.isStacked || given !== null)}
        onItemDrop={(item, given) => item.giveTo(given)}
      >
        {lane.itemsOf(column.items).map(item => (
          <BacklogCardView key={item.path} item={item} />
        ))}
        <TicketListView tickets={lane.ticketsOf(column.tickets)} spot="only" />
      </DropZoneView>
    </div>
  )
}

type DropProps = {
  lane: BoardLane
  accepts: (ticket: TicketClient) => boolean
  // Whether the ticket stands in this column and list already, in whichever lane.
  holds: (ticket: TicketClient) => boolean
  onDrop: (ticket: TicketClient, event: DragEvent, given: GivenBot | null) => unknown
  onItemDrop?: (item: BacklogItemClient, given: GivenBot | null) => unknown
  acceptsItem?: (item: BacklogItemClient, given: GivenBot | null) => boolean
  takesStacked?: boolean
  className: string
  children: ReactNode
}

// A list a dragged card can be dropped on. Only a list that would change where the card is accepts it, and only a list
// given onItemDrop takes a backlog item, the ones acceptsItem names when it is given. Any list takes a child dragged out
// of its parent's card, which leaves it there; a list that takesStacked hands the child to onDrop, which also moves it. A card from
// another lane is given this lane's bot, which is all that changes when it stands in this column and list already.
function DropZoneView({ lane, accepts, holds, onDrop, onItemDrop, acceptsItem = () => true, takesStacked = false, className, children }: DropProps) {
  const { page, state } = useBoard()
  const [isOver, setOver] = useState(false)
  // Read when each event arrives, not from the last drawing: a quick drag reaches the list before the page redraws.
  const draggedNow = (keepsParent = true) => {
    const address = page.store.state.dragged
    const ticket = page.board.ticketAt(address)
    const found = onItemDrop ? page.board.backlogItems.find(entry => entry.address === address) : undefined
    const given = ticket ? lane.givenTo(ticket, keepsParent) : found ? lane.givenToItem(found) : null
    const item = found && acceptsItem(found, given) ? found : undefined
    const isTaken = ticket !== undefined && lane.takes(ticket, keepsParent) && (ticket.client.isStacked || accepts(ticket) || (given !== null && holds(ticket)))
    return { ticket, item, given, isAccepted: isTaken || item !== undefined }
  }
  const isAccepted = state.dragged !== null && draggedNow().isAccepted
  const draggedOver = (event: DragEvent) => {
    if (!draggedNow(!event.altKey).isAccepted) return
    event.preventDefault()
    setOver(true)
  }
  const dropped = (event: DragEvent) => {
    event.preventDefault()
    setOver(false)
    const { ticket, item, given, isAccepted: wasAccepted } = draggedNow(!event.altKey)
    page.store.change({ dragged: null })
    if (!wasAccepted) return
    if (item && onItemDrop) void onItemDrop(item, given)
    else if (ticket?.client.isStacked && !takesStacked) void page.botLanes.moveTicket(ticket, given, () => leaveParent(ticket, event))
    else if (ticket) void onDrop(ticket, event, given)
  }
  const shown = [className, isAccepted ? 'is-drop-zone' : '', isAccepted && isOver ? 'is-drop-over' : ''].filter(Boolean).join(' ')
  return (
    <div className={shown} onDragOver={draggedOver} onDragLeave={() => setOver(false)} onDrop={dropped}>
      {children}
    </div>
  )
}

// A stage's list takes a ticket where Python lets it land, and a child dragged out of its parent's card, which leaves the
// card and lands in the list. Starting a backlog item opens it in the first stage's In progress, so only that list takes one.
function StageListView({ column, lane, done, children }: ListsProps & { done: boolean; children: ReactNode }) {
  const { page } = useBoard()
  const startsItems = !done && page.board.stages[0]?.name === column.name
  return (
    <DropZoneView
      className="card-list"
      lane={lane}
      accepts={ticket => ticket.drops.acceptsInStage(column.name, done)}
      holds={ticket => ticket.client.column.name === column.name && ticket.client.isDone === done}
      onDrop={(ticket, event, given) => ticket.drops.dropInStage(column.name, done, !event.altKey, given)}
      onItemDrop={startsItems ? (item, given) => page.roots.openToStart(item, given) : undefined}
      takesStacked
    >
      {children}
    </DropZoneView>
  )
}

// Main, the default session, is no ticket of its own, so the board draws no card for it.
function TicketListView({ tickets: listed, spot }: { tickets: TicketClient[]; spot: CardSpot }) {
  const tickets = listed.filter(ticket => !ticket.client.isMain)
  return (
    <>
      {tickets.map(ticket => (
        <TicketCardView key={ticket.address} ticket={ticket} spot={spot} />
      ))}
    </>
  )
}

function StageCardsView({ column, lane }: ListsProps) {
  return (
    <div className="card-lists">
      <StageListView column={column} lane={lane} done={false}>
        <span className="list-label">IN PROGRESS</span>
        <TicketListView tickets={lane.ticketsOf(column.inProgress)} spot="left" />
      </StageListView>
      <StageListView column={column} lane={lane} done>
        <span className="list-label">DONE</span>
        <TicketListView tickets={lane.ticketsOf(column.done)} spot="right" />
      </StageListView>
    </div>
  )
}

function ColumnCardsView({ column, lane }: ListsProps) {
  const { state } = useBoard()
  if (state.closedColumns.includes(column.name)) return null
  return column.isStage ? <StageCardsView column={column} lane={lane} /> : <EdgeCardsView column={column} lane={lane} />
}

function StageColumnHeadView({ column }: { column: ColumnClient }) {
  return (
    <div className="stage-head-box">
      <StageHeadView stage={column} isOverLimit={column.isOverLimit}>
        <WipLimitView column={column} />
        <CollapseColumnView column={column} />
      </StageHeadView>
    </div>
  )
}

function ClosedColumnHeadView({ column }: { column: ColumnClient }) {
  const { page } = useBoard()
  return (
    <button className="closed-column-head" aria-label={`Expand ${column.name}`} title={`Expand ${column.name}`} onClick={() => page.layout.toggleColumn(column.name)}>
      <span>›</span>
      <span>{column.name.toUpperCase()}</span>
      <span>{column.count}</span>
    </button>
  )
}

// A column's name, count and limit, which are the whole column's whether or not the board is divided into lanes.
function ColumnHeadView({ column }: { column: ColumnClient }) {
  const { state } = useBoard()
  if (state.closedColumns.includes(column.name)) return <ClosedColumnHeadView column={column} />
  if (column.isStage) return <StageColumnHeadView column={column} />
  return (
    <>
      <EdgeHeadView column={column} />
      {column.isBacklog && state.draft.isOpen ? <ComposerView /> : null}
    </>
  )
}

function ColumnView({ column, children }: { column: ColumnClient; children: ReactNode }) {
  return (
    <div className="board-column" data-column={column.name}>
      {children}
    </div>
  )
}

// The width of each column the board shows: a collapsed one takes only its name's, the others share the
// room it leaves, and in the lanes the Backlog is wider,
// since its cards stand in one line there.
function useColumnWidths(): { gridTemplateColumns: string } {
  const { page, state } = useBoard()
  const widthOf = (column: ColumnClient): string => {
    if (state.closedColumns.includes(column.name)) return '40px'
    if (column.isBacklog && state.hasBotLanes) return 'minmax(var(--backlog-width), 48fr)'
    return column.isStage ? 'minmax(347px, 24fr)' : 'minmax(203px, 14fr)'
  }
  return { gridTemplateColumns: page.board.shownColumns.map(widthOf).join(' ') }
}

function WholeColumnsView() {
  const { page } = useBoard()
  return (
    <div className="column-grid" style={useColumnWidths()}>
      {page.board.shownColumns.map(column => (
        <ColumnView key={column.name} column={column}>
          <ColumnHeadView column={column} />
          <ColumnCardsView column={column} lane={WHOLE_BOARD} />
        </ColumnView>
      ))}
    </div>
  )
}

function BotLaneView({ lane }: { lane: BotLane }) {
  const { page, state } = useBoard()
  const isClosed = state.closedLanes.includes(lane.name)
  return (
    <section className="bot-lane" aria-label={`Lane ${lane.name}`}>
      <h2 className="lane-name">
        <button aria-expanded={!isClosed} title={`${isClosed ? 'Expand' : 'Collapse'} ${lane.name}`} onClick={() => page.layout.toggleLane(lane.name)}>
          {lane.name}
        </button>
      </h2>
      {isClosed ? null : page.board.shownColumns.map(column => (
        <ColumnView key={column.name} column={column}>
          <ColumnCardsView column={column} lane={lane} />
        </ColumnView>
      ))}
    </section>
  )
}

// The columns' heads once on top, then one lane for each bot under them.
function BotLanesView() {
  const { page } = useBoard()
  return (
    <div className="column-grid has-lanes" style={useColumnWidths()}>
      {page.board.shownColumns.map(column => (
        <ColumnView key={column.name} column={column}>
          <ColumnHeadView column={column} />
        </ColumnView>
      ))}
      {page.botLanes.lanes.map(lane => (
        <BotLaneView key={lane.bot ?? ''} lane={lane} />
      ))}
    </div>
  )
}

function ColumnsView() {
  const { page } = useBoard()
  return page.botLanes.isOn ? <BotLanesView /> : <WholeColumnsView />
}

function WaitingView({ hasFailed }: { hasFailed: boolean }) {
  return <p className="board-waiting">{hasFailed ? 'No columns while the server is not answering: the board appears here once it does.' : 'Reading the board…'}</p>
}

export function BoardColumnsView() {
  const { page, state } = useBoard()
  useKeptSelection()
  return (
    <section className="board-region" aria-label="Board" style={{ flexBasis: state.expandedRegion ? 0 : state.boardHeight, flexGrow: state.expandedRegion ? 1 : 0 }}>
      {state.board && !state.serverFailure ? (
        <ColumnsView />
      ) : (
        <WaitingView hasFailed={state.serverFailure !== null} />
      )}
    </section>
  )
}

// A ticket can leave its column between reads, by a move made in the chat, so an open card lets go of a ticket that is gone.
function useKeptSelection(): void {
  const { page, state } = useBoard()
  const isGone = state.board !== null && state.openCard !== null && !page.board.tickets.some(ticket => ticket.client.name === state.openCard)
  useEffect(() => {
    if (isGone) page.cards.closeCard()
  }, [isGone, page, state.openCard])
}
