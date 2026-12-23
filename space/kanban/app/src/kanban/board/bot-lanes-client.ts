import type { BacklogItemClient } from '../backlog-item/backlog-item-client'
import { namedBot, type GivenBot } from '../shared/bot-tag'
import { TicketBot } from '../shared/pending-changes'
import type { TicketClient } from '../ticket/ticket-client'
import type { BoardPage } from './board-page'

const NO_BOT = 'No bot'
// The lead hands work out to the other bots, so its lane stands under every other. The prompt queue writes it lead.
const LEAD = 'lead'

// The part of the board a list draws: which of a column's cards it shows, which dragged cards it takes, and the bot a card
// dropped there is given; null when the card keeps the bot it has.
export interface BoardLane {
  ticketsOf(listed: TicketClient[]): TicketClient[]
  itemsOf(listed: BacklogItemClient[]): BacklogItemClient[]
  // keepsParent is false for a child Alt-dragged out of its parent's card, which is no longer its child once dropped.
  takes(ticket: TicketClient, keepsParent: boolean): boolean
  givenTo(ticket: TicketClient, keepsParent: boolean): GivenBot | null
  givenToItem(item: BacklogItemClient): GivenBot | null
  // A card made the child of one in this lane shows inside that card, so one with no bot of its own needs none.
  givenToChild(tags: string[]): GivenBot | null
}

// The whole board, as drawn with the lanes off: every card shows, and no drop changes a card's bot.
export const WHOLE_BOARD: BoardLane = {
  ticketsOf: listed => listed,
  itemsOf: listed => listed,
  takes: () => true,
  givenTo: () => null,
  givenToItem: () => null,
  givenToChild: () => null,
}

const isLead = (bot: string): boolean => bot.toLowerCase() === LEAD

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

  // A child with no bot of its own shows in its parent's lane, so the lane with no bot refuses one that keeps a parent
  // with a bot.
  takes(ticket: TicketClient, keepsParent: boolean): boolean {
    return this.bot !== null || !keepsParent || this.lanes.parentsBotOf(ticket) === null
  }

  givenTo(ticket: TicketClient, keepsParent: boolean): GivenBot | null {
    return this.given(this.lanes.botOf(ticket, keepsParent))
  }

  // An item dropped on a list leaves its parent or starts, so it needs the bot on its own Tags line.
  givenToItem(item: BacklogItemClient): GivenBot | null {
    return this.given(namedBot(item.tags))
  }

  givenToChild(tags: string[]): GivenBot | null {
    return this.given(namedBot(tags) ?? this.bot)
  }

  private given(bot: string | null): GivenBot | null {
    return bot === this.bot ? null : { bot: this.bot }
  }
}

// A card whose bot a tool sets: a ticket, or a backlog item.
interface CardWithBot {
  tags: string[]
  setBot(bot?: string): Promise<unknown>
}

// Gives the card its new bot, then makes its move; a move the server refuses gives it back the bot it had, so a drop
// changes both or neither.
async function movedWithBot<Moved>(card: CardWithBot, given: GivenBot, move: () => Promise<Moved | null>): Promise<Moved | null> {
  const had = namedBot(card.tags)
  if ((await card.setBot(given.bot ?? '')) === null) return null
  const moved = await move()
  if (moved === null) await card.setBot(had ?? '')
  return moved
}

// The board divided into one lane for each bot, when the person has the lanes on.
export class BotLanesClient {
  constructor(private readonly page: BoardPage) {}

  get isOn(): boolean {
    return this.page.store.state.hasBotLanes
  }

  // The bots of the board's cards by name, then the lane of the cards with none, which is always there. The lanes with
  // nothing in the Backlog stand under those, since no work waits there, and the lead's under every other.
  get lanes(): BotLane[] {
    const { tickets, backlogItems } = this.page.board
    const bots = new Set([...tickets.map(ticket => this.shownBotOf(ticket)), ...backlogItems.map(item => this.shownBotOfItem(item))])
    const named = [...bots].filter(bot => bot !== null).sort((one, other) => one.localeCompare(other))
    const lanes = [...named.filter(bot => !isLead(bot)), null].map(bot => new BotLane(bot, this))
    const hasBacklog = (lane: BotLane): boolean => lane.itemsOf(backlogItems).length > 0
    return [...lanes.filter(hasBacklog), ...lanes.filter(lane => !hasBacklog(lane)), ...named.filter(isLead).map(bot => new BotLane(bot, this))]
  }

  // The bot its own tag names, else its parent's, so a child the person did not tag stays with its parent.
  botOf(ticket: TicketClient, keepsParent = true): string | null {
    return namedBot(ticket.client.tags) ?? (keepsParent ? this.parentsBotOf(ticket) : null)
  }

  parentsBotOf(ticket: TicketClient): string | null {
    const parent = this.parentOf(ticket)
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

  // The lane a card stands in, whose bot a card dropped on it is given; the whole board with the lanes off.
  laneOf(ticket: TicketClient): BoardLane {
    return this.isOn ? new BotLane(this.shownBotOf(ticket), this) : WHOLE_BOARD
  }

  laneOfItem(item: BacklogItemClient): BoardLane {
    return this.isOn ? new BotLane(this.shownBotOfItem(item), this) : WHOLE_BOARD
  }

  // Makes a dropped ticket's move with the bot its new lane gives it, which the board shows at once.
  moveTicket<Moved>(ticket: TicketClient, given: GivenBot | null, move: () => Promise<Moved | null>): Promise<Moved | null> {
    if (!given) return move()
    return this.page.reader.change(new TicketBot(ticket.client.name, given.bot), () => movedWithBot(ticket.client, given, move))
  }

  // Makes a dropped backlog item's move with the bot its new lane gives it.
  moveItem<Moved>(item: BacklogItemClient, given: GivenBot | null, move: () => Promise<Moved | null>): Promise<Moved | null> {
    return given ? movedWithBot(item, given, move) : move()
  }

  private parentOf(ticket: TicketClient): TicketClient | undefined {
    const name = ticket.client.session.parent
    return name ? this.page.board.ticketNamed(name) : undefined
  }
}
