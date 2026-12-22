import type { BacklogItemClient } from '../backlog-item/backlog-item-client'
import type { TicketClient } from '../ticket/ticket-client'
import type { BoardPage } from './board-page'

// A ticket's bot is its tag of this form, such as bot:Patterns.
const BOT_TAG = 'bot:'
const NO_BOT = 'No bot'

// The part of the board a list draws: which of a column's cards it shows, and which dragged cards it takes.
export interface BoardLane {
  ticketsOf(listed: TicketClient[]): TicketClient[]
  itemsOf(listed: BacklogItemClient[]): BacklogItemClient[]
  // keepsParent is false for a child Alt-dragged out of its parent's card, which is no longer its child once dropped.
  takes(ticket: TicketClient, keepsParent: boolean): boolean
  readonly takesItems: boolean
}

// The whole board, as drawn with the lanes off: every card shows, and no drop is refused for its lane.
export const WHOLE_BOARD: BoardLane = {
  ticketsOf: listed => listed,
  itemsOf: listed => listed,
  takes: () => true,
  takesItems: true,
}

// One bot's lane across every column, or the lane of the tickets with no bot, whose bot is null. A backlog item carries
// no tags, so the lane with no bot holds them all.
export class BotLane implements BoardLane {
  constructor(
    readonly bot: string | null,
    private readonly lanes: BotLanesClient,
  ) {}

  get name(): string {
    return this.bot ?? NO_BOT
  }

  ticketsOf(listed: TicketClient[]): TicketClient[] {
    return listed.filter(ticket => this.lanes.shownBotOf(ticket) === this.bot)
  }

  itemsOf(listed: BacklogItemClient[]): BacklogItemClient[] {
    return this.takesItems ? listed : []
  }

  get takesItems(): boolean {
    return this.bot === null
  }

  // It takes only a ticket it already shows, and one that stays in it as a card of its own: a child tagged with another
  // bot than its parent's would leave for that bot's lane.
  takes(ticket: TicketClient, keepsParent: boolean): boolean {
    return this.lanes.shownBotOf(ticket) === this.bot && this.lanes.botOf(ticket, keepsParent) === this.bot
  }
}

// The board divided into one lane for each bot, when the person has the lanes on.
export class BotLanesClient {
  constructor(private readonly page: BoardPage) {}

  get isOn(): boolean {
    return this.page.store.state.hasBotLanes
  }

  // The bots of the board's cards by name, then the lane of the cards with none, which is always there.
  get lanes(): BotLane[] {
    const bots = new Set(this.page.board.tickets.map(ticket => this.shownBotOf(ticket)))
    const named = [...bots].filter(bot => bot !== null).sort((one, other) => one.localeCompare(other))
    return [...named, null].map(bot => new BotLane(bot, this))
  }

  // The bot its own tag names, else its parent's, so a child the person did not tag stays with its parent.
  botOf(ticket: TicketClient, keepsParent = true): string | null {
    const named = ticket.client.tags.find(tag => tag.startsWith(BOT_TAG))?.slice(BOT_TAG.length).trim()
    if (named) return named
    const parent = keepsParent ? this.parentOf(ticket) : undefined
    return parent ? this.botOf(parent) : null
  }

  // The bot whose lane shows the ticket: a child stacked in its parent's card shows where that card does.
  shownBotOf(ticket: TicketClient): string | null {
    const parent = ticket.client.isStacked ? this.parentOf(ticket) : undefined
    return parent ? this.shownBotOf(parent) : this.botOf(ticket)
  }

  // Whether a ticket dragged onto target's card stays in the lane it is in.
  areTogether(ticket: TicketClient, target: TicketClient): boolean {
    return !this.isOn || this.shownBotOf(ticket) === this.shownBotOf(target)
  }

  // Whether a backlog item dragged onto target's card stays in the lane backlog items are in.
  isWithItems(target: TicketClient): boolean {
    return !this.isOn || this.shownBotOf(target) === null
  }

  private parentOf(ticket: TicketClient): TicketClient | undefined {
    const name = ticket.client.session.parent
    return name ? this.page.board.ticketNamed(name) : undefined
  }
}
