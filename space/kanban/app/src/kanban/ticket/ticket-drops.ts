import type { BoardPage } from '../board/board-page'
import { ChangesTogether, TicketMove, TicketNewParent, TicketPulledOut } from '../shared/pending-changes'
import type { TicketClient } from './ticket-client'

// Where a dragged ticket can be dropped, as Python names it, and what a drop on the Backlog or Complete does to it.
export class TicketDrops {
  constructor(
    private readonly ticket: TicketClient,
    private readonly page: BoardPage,
  ) {}

  // Python says which columns take the ticket: the Backlog always, every stage, a parent taking its open children
  // with it, and Complete only as it allows.
  canDropOn(column: string): boolean {
    return this.ticket.client.dropTargets.includes(column)
  }

  // A stage's list lights only where the ticket would land and is not already: a child dragged out of its parent's card
  // onto its own list is only pulled out, which the list does whatever it accepts.
  acceptsInStage(stage: string, done: boolean): boolean {
    return this.canDropOn(stage) && !(this.ticket.client.column.name === stage && this.ticket.client.isDone === done)
  }

  // Dropped on a stage's list: a stacked child leaves its parent's card first, pulled out and keeping its parent, or no
  // longer a child at all when keepsParent is false; then the ticket moves into that list when it is not there already.
  // Python does both in one call (ticket.drop_in_stage), so a drop it refuses leaves the child in its parent's card; the
  // board draws the drop at once and takes it back on a refusal.
  async dropInStage(stage: string, done: boolean, keepsParent: boolean): Promise<void> {
    const ticket = this.ticket
    const lands = this.acceptsInStage(stage, done)
    if (!lands && !ticket.client.isStacked) return
    const leaving = ticket.client.isStacked ? [keepsParent ? new TicketPulledOut(ticket.client.name) : new TicketNewParent(ticket.client.name, null)] : []
    const drawn = new ChangesTogether(...leaving, ...(lands ? [new TicketMove(ticket.client.name, stage, done)] : []))
    const dropped = await this.page.reader.change(drawn, () => ticket.client.dropInStage(stage, done, keepsParent))
    await this.page.reader.refresh()
    if (dropped) await this.page.cards.follow(this.page.ticket(dropped.toJSON()))
  }

  // Complete closes it: an open ticket through its Close dialog, which asks what to do with its work, and one not opened,
  // which has no worktree or chat to wind up, at once.
  async dropOn(edge: string): Promise<void> {
    if (this.page.board.columnNamed(edge)?.isBacklog) await this.ticket.moveTo(edge, false)
    else if (this.ticket.client.isOpen) await this.page.activation.startClosing(this.ticket)
    else await this.ticket.client.close()
  }

  // A card of its own can be put above any other card of its own: in its column, and in any other column where Python
  // lets it be dropped.
  canDropAbove(target: TicketClient): boolean {
    if (this.ticket.client.isStacked || target.client.isStacked || target.client.name === this.ticket.client.name) return false
    const column = target.client.column.name
    return column === this.ticket.client.column.name || this.canDropOn(column)
  }

  // Python moves it into target's column and list and puts it above target. An open ticket put above a closed one
  // closes through its Close dialog first, as a drop on Complete does, and is put above target once it has closed.
  async dropAbove(target: TicketClient): Promise<void> {
    if (target.client.isClosed && !this.ticket.client.isClosed && this.ticket.client.isOpen) await this.page.activation.startClosing(this.ticket, target.client.name)
    else await this.ticket.moveBefore(target.client.name)
  }

  // Python names the tickets another can be dropped on to become their child.
  canTakeAsChild(other: TicketClient): boolean {
    return other.client.parentChoices.includes(this.ticket.client.name)
  }
}
