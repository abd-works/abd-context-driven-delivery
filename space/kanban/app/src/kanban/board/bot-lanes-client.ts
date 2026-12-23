import type { BacklogItemClient } from '../backlog-item/backlog-item-client'
import type { TicketClient } from '../ticket/ticket-client'
import type { BoardPage } from './board-page'

// A ticket's bot is its tag of this form, such as bot:Patterns.
const BOT_TAG = 'bot:'
const NO_BOT = 'No bot'
// The lead hands work out and takes no new work, so its lane stands under every other. The prompt queue writes it lead.
const LEAD = 'lead'

// The part of the board a list draws: which of a column's cards it shows, and which dragged cards it takes.
export interface BoardLane {
  ticketsOf(listed: TicketClient[]): TicketClient[]
  itemsOf(listed: BacklogItemClient[]): BacklogItemClient[]
  // keepsParent is false for a child Alt-dragged out of its parent's card, which is no longer its child once dropped.
  takes(ticket: TicketClient, keepsParent: boolean): boolean
  takesItem(item: BacklogItemClient): boolean
}

// The whole board, as drawn with the lanes off: every card shows, and no drop is refused for its lane.
export const WHOLE_BOARD: BoardLane = {
  ticketsOf: listed => listed,
  itemsOf: listed => listed,
  takes: () => true,
  takesItem: () => true,
}

const isLead = (bot: string): boolean => bot.toLowerCase() === LEAD

const namedBot = (tags: string[]): string | null => tags.find(tag => tag.startsWith(BOT_TAG))?.slice(BOT_TAG.length).trim() || null

// One bot's lane across every column, or the lane of the cards with no bot, whose bot is null.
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
    return listed.filter(item => this.lanes.shownBotOfItem(item) === this.bot)
  }

  // An item dropped on a list starts, or leaves its parent, so it is taken only when it keeps its bot on its own.
  takesItem(item: BacklogItemClient): boolean {
    return this.lanes.shownBotOfItem(item) === this.bot && namedBot(item.tags) === this.bot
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

  // The bots of the board's cards by name, then the lane of the cards with none, which is always there, then the lead's.
  get lanes(): BotLane[] {
    const { tickets, backlogItems } = this.page.board
    const bots = new Set([...tickets.map(ticket => this.shownBotOf(ticket)), ...backlogItems.map(item => this.shownBotOfItem(item))])
    const named = [...bots].filter(bot => bot !== null).sort((one, other) => one.localeCompare(other))
    return [...named.filter(bot => !isLead(bot)), null, ...named.filter(isLead)].map(bot => new BotLane(bot, this))
  }

  // The bot its own tag names, else its parent's, so a child the person did not tag stays with its parent.
  botOf(ticket: TicketClient, keepsParent = true): string | null {
    const named = namedBot(ticket.client.tags)
    if (named) return named
    const parent = keepsParent ? this.parentOf(ticket) : undefined
    return parent ? this.botOf(parent) : null
  }

  // The bot whose lane shows the ticket: a child stacked in its parent's card shows where that card does.
  shownBotOf(ticket: TicketClient): string | null {
    const parent = ticket.client.isStacked ? this.parentOf(ticket) : undefined
    return parent ? this.shownBotOf(parent) : this.botOf(ticket)
  }

  // The bot whose lane shows the backlog item: a child stacked in its parent's card shows where that card does.
  shownBotOfItem(item: BacklogItemClient): string | null {
    const parent = item.isStacked ? this.page.board.backlogItems.find(kept => kept.title === item.parent) : undefined
    return namedBot((parent ?? item).tags)
  }

  // Whether a ticket dragged onto target's card stays in the lane it is in.
  areTogether(ticket: TicketClient, target: TicketClient): boolean {
    return !this.isOn || this.shownBotOf(ticket) === this.shownBotOf(target)
  }

  // Whether a backlog item dragged onto a ticket's card, or onto another item's, stays in the lane it is in.
  isItemWith(item: BacklogItemClient, target: TicketClient): boolean {
    return !this.isOn || this.shownBotOfItem(item) === this.shownBotOf(target)
  }

  areItemsTogether(item: BacklogItemClient, target: BacklogItemClient): boolean {
    return !this.isOn || this.shownBotOfItem(item) === this.shownBotOfItem(target)
  }

  private parentOf(ticket: TicketClient): TicketClient | undefined {
    const name = ticket.client.session.parent
    return name ? this.page.board.ticketNamed(name) : undefined
  }
}
