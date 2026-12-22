import { BoardClientGenerated, type BoardData, type BoardFidelityData, type SaveFailureData } from '../../../../web/generated/board'

import type { BacklogItemClient } from '../backlog-item/backlog-item-client'
import type { TicketClient } from '../ticket/ticket-client'
import type { BoardPage } from './board-page'
import { ColumnClient } from './column-client'
import { PracticeClient } from './practice-client'

const standingOf = ({ client: { column, isClosed, isDone } }: TicketClient): string => (isClosed ? column.name : `${column.name} · ${isDone ? 'Done' : 'In progress'}`)

export function changesOf(was: TicketClient, ticket: TicketClient): string[] {
  const moved = standingOf(was) === standingOf(ticket) ? [] : [`${ticket.client.title} moved to ${standingOf(ticket)}`]
  const done = ticket.client.progress
    .filter(progress => progress.state === 'done' && was.work.progressNamed(progress.fidelity.slug)?.state !== 'done')
    .map(progress => `${progress.fidelity.slug} done on ${ticket.client.name}`)
  return [...moved, ...done]
}

// One read of the board, with what the page works out from it. Each read is a new client, built from the store, and
// it makes its practices and columns once, at the first ask, since the views ask for them many times in one render.
export class BoardClient extends BoardClientGenerated {
  private heldPractices: PracticeClient[] | null = null
  private heldColumns: ColumnClient[] | null = null

  constructor(
    readonly read: BoardData,
    private readonly page: BoardPage,
  ) {
    super(page.api, read)
  }

  get shownPractices(): PracticeClient[] {
    this.heldPractices ??= this.practices.map(shown => new PracticeClient(shown, this.fidelities.filter(fidelity => fidelity.practice.key === shown.practice.key)))
    return this.heldPractices
  }

  // A save git refused stays on disk; saving again runs on Python's saving thread, so Python answers the failure still
  // recorded, and the board is read again to show whether it went through.
  override async saveAgain(): Promise<SaveFailureData | null> {
    const unsaved = await super.saveAgain()
    await this.page.reader.refresh()
    return unsaved
  }

  practiceNamed(key: string): PracticeClient | undefined {
    return this.shownPractices.find(practice => practice.key === key)
  }

  // A fidelity as its tile names it: its practice, its label, and its skill's slash command, as Python sends it.
  fidelityShown(slug: string): BoardFidelityData | undefined {
    return this.fidelities.find(shown => shown.fidelity.slug === slug)
  }

  get shownColumns(): ColumnClient[] {
    this.heldColumns ??= this.columns.map(column => new ColumnClient(column, this.page))
    return this.heldColumns
  }

  get stages(): ColumnClient[] {
    return this.shownColumns.filter(column => column.isStage)
  }

  get tickets(): TicketClient[] {
    return this.shownColumns.flatMap(column => column.everyTicket)
  }

  // The ticket at an address, such as the one being dragged: a card of its own, or a child stacked in its parent's card,
  // which shows in no column.
  ticketAt(address: string | null): TicketClient | undefined {
    return this.ticketWhere(ticket => ticket.address === address)
  }

  // The ticket of a name, such as a child's parent, a card of its own or stacked in its parent's card.
  ticketNamed(name: string): TicketClient | undefined {
    return this.ticketWhere(ticket => ticket.client.name === name)
  }

  private ticketWhere(isWanted: (ticket: TicketClient) => boolean): TicketClient | undefined {
    return this.tickets.find(isWanted) ?? this.tickets.flatMap(ticket => ticket.childTickets).find(isWanted)
  }

  get ticketCount(): number {
    return new Set(this.tickets.map(ticket => ticket.client.name)).size
  }

  get backlogItems(): BacklogItemClient[] {
    return this.shownColumns.flatMap(column => column.items).flatMap(item => [item, ...item.childItems])
  }

  get activeTicket(): TicketClient | undefined {
    return this.tickets.find(ticket => ticket.client.isActive)
  }

  // Main is the default session: it is open whenever no other ticket is.
  get mainTicket(): TicketClient | undefined {
    return this.tickets.find(ticket => ticket.client.isMain)
  }

  // With nothing pressed, the details show the active ticket, which is main while no other ticket is opened.
  get selectedTicket(): TicketClient | undefined {
    if (this.selectedItem) return undefined
    return this.ticketAt(this.page.store.state.selected) ?? this.activeTicket ?? this.mainTicket
  }

  get selectedItem(): BacklogItemClient | undefined {
    return this.backlogItems.find(item => item.address === this.page.store.state.selected)
  }

  // The stage whose fidelities a ticket shows: Complete keeps showing the last stage's, Hardening's.
  stageOf(ticket: TicketClient): ColumnClient | undefined {
    return this.stageNamed(ticket.client.column.name) ?? this.stages.at(-1)
  }

  columnNamed(name: string): ColumnClient | undefined {
    return this.shownColumns.find(column => column.name === name)
  }

  // A card in one of the two columns at the board's right edge opens leftwards, so it stays on the page.
  opensLeft(ticket: TicketClient): boolean {
    const columns = this.shownColumns
    return columns.findIndex(column => column.name === ticket.client.column.name) >= columns.length - 2
  }

  stageNamed(name: string): ColumnClient | undefined {
    return this.stages.find(stage => stage.name === name)
  }

  // A ticket moved back into the Backlog leaves the columns and comes back as the backlog item that, Python says, holds it.
  returnsSince(before: BoardClient): string[] {
    const names = new Set(this.tickets.map(ticket => ticket.client.name))
    const earlierHeld = before.backlogItems.map(item => item.ticket)
    const held = this.backlogItems.map(item => item.ticket)
    return before.tickets
      .filter(ticket => !names.has(ticket.client.name) && held.includes(ticket.client.name) && !earlierHeld.includes(ticket.client.name))
      .map(ticket => `${ticket.client.title} moved to Backlog`)
  }
}
