import type { BacklogItemData } from '../../../../web/generated/backlog-item'
import { TicketClientGenerated, type TicketData } from '../../../../web/generated/ticket'
import { SessionClientGenerated } from '../../../../../session/web/generated/session'

import type { BoardPage } from '../board/board-page'
import { TicketMove, TicketNewParent, TicketPlacedBefore, TicketPulledOut, TicketTextEdit } from '../shared/pending-changes'
import { TicketChat } from '../chat/chat-client'
import { TicketChatOpening } from './ticket-chat-opening'
import { TicketChatPrompts } from './ticket-chat-prompts'
import { TicketComments } from './ticket-comments'
import { TicketDrops } from './ticket-drops'
import { TicketFace } from './ticket-face'
import { TicketNextStep } from './ticket-next-step'
import { TicketPractices } from './ticket-practices'
import { TicketSelection } from './ticket-selection'
import { TicketWork } from './ticket-work'

// A ticket sends its fidelities' progress; a backlog item, which also names its column now, sends none.
const isBacklogItem = (moved: TicketData | BacklogItemData): moved is BacklogItemData => !('progress' in moved)

// A ticket as the page knows it, with what a person can do to it. It holds the ticket's generated client, which the
// views read the ticket's fields from; each operation here reaches the ticket's tool through that client, then brings
// the rest of the page up to date: a tool that answers the ticket changed, such as editText, tag, pullOut,
// reassignParent, moveBefore, or addChild, has the board read again, so the page shows it.
export class TicketClient {
  constructor(
    readonly client: TicketClientGenerated,
    private readonly page: BoardPage,
  ) {
    client.onChanged(() => void page.reader.refresh())
    this.chatPrompts = new TicketChatPrompts(this, page)
    this.work = new TicketWork(this, page)
    this.practices = new TicketPractices(this, page)
    this.face = new TicketFace(this)
    this.nextStep = new TicketNextStep(this, page)
    this.chatOpening = new TicketChatOpening(this, page)
    this.drops = new TicketDrops(this, page)
    this.selection = new TicketSelection(this, page)
  }

  // The practices its session works on, each turned on or off from the ticket.
  readonly practices: TicketPractices

  // Its progress on each fidelity the board requires, and the files and reports that progress answers for.
  readonly work: TicketWork

  // Sending its chat what the ticket asks of it, in the words Python's TicketPrompts wrote.
  readonly chatPrompts: TicketChatPrompts

  // What its card, details, and panels write about it.
  readonly face: TicketFace

  // The step Run next takes on it.
  readonly nextStep: TicketNextStep

  // Opening its chat on its worktree.
  readonly chatOpening: TicketChatOpening

  // Where it can be dropped, and what a drop on the Backlog or Complete does.
  readonly drops: TicketDrops

  // Choosing it on the page, which opens it in the details and puts its chat at the top of the board.
  readonly selection: TicketSelection

  // A ticket in Complete comes as a summary without its progress (isSummary); a person opening it reads its progress
  // through ticket.show, once, and the page keeps it for every later read of the board.
  async readProgress(): Promise<void> {
    if (!this.client.isSummary || this.page.store.state.openedProgress[this.client.name]) return
    const shown = await this.client.show()
    if (shown) this.page.store.change(state => ({ openedProgress: { ...state.openedProgress, [shown.name]: shown.progress } }))
  }

  // Its children as tickets of the page: stacked inside its card, or pulled out and kept as dashed rows.
  get childTickets(): TicketClient[] {
    return this.client.children.map(child => this.page.ticket(child))
  }

  // A session can sit in closed/ under the name of an open one, so a column and name together say which ticket is meant.
  get address(): string {
    return `${this.client.column.name}/${this.client.name}`
  }

  // Commands run in the active session, so with Active session only on, another ticket cannot start one.
  get isLocked(): boolean {
    return this.page.store.state.onlyActive && !this.client.isActive
  }

  // The ticket's session, its practices, and its fidelities' progress each answer their own tools, built from the data
  // the ticket already holds.
  get sessionClient(): SessionClientGenerated {
    return new SessionClientGenerated(this.client.api, this.client.session)
  }

  // Its comments, on the ticket and on each violation its reports list, kept in its session and sent to its chat.
  get comments(): TicketComments {
    return new TicketComments(this, this.page)
  }

  // The chat working on this ticket, which Python names, and every command the board sends for it goes to.
  get chat(): TicketChat {
    return new TicketChat(this.page.chat, this.client.name, this.client.workingChat)
  }

  // Python says where Move next and Move previous put the ticket while it stays on a stage, so the card shows there at
  // once; a move that closes, reopens, or sends it to the Backlog waits for Python to show it.
  async moveNext(): Promise<TicketClientGenerated | null> {
    const place = this.client.nextPlace
    const moved = place ? await this.page.reader.change(new TicketMove(this.client.name, place.stage.name, place.is_done), () => this.client.moveNext()) : await this.client.moveNext()
    return this.followed(moved)
  }

  // Dropped on a stage, the card shows there at once; moved to the Backlog it becomes an item, which only Python can show.
  async moveTo(stage: string, done?: boolean): Promise<TicketData | BacklogItemData | null> {
    const moved = this.page.board.columnNamed(stage)?.isStage
      ? await this.page.reader.change(new TicketMove(this.client.name, stage, done ?? false), () => this.client.moveTo(stage, done))
      : await this.client.moveTo(stage, done)
    return this.landed(moved)
  }

  // leaving, from the Close dialog of a drop above a closed card, is what closing it beside other does with its work.
  async moveBefore(other: string, leaving?: string[] | null): Promise<TicketClientGenerated | null> {
    return this.page.reader.change(new TicketPlacedBefore(this.client.name, other), () => this.client.moveBefore(other, leaving))
  }

  async editText(text: string): Promise<TicketClientGenerated | null> {
    return this.page.reader.change(new TicketTextEdit(this.client.name, text), () => this.client.editText(text))
  }

  // Given a parent, the ticket shows in the parent's card at once; given none, as a card of its own.
  async reassignParent(parent?: string): Promise<TicketClientGenerated | null> {
    return this.page.reader.change(new TicketNewParent(this.client.name, parent ?? null), () => this.client.reassignParent(parent))
  }

  async pullOut(): Promise<TicketClientGenerated | null> {
    return this.page.reader.change(new TicketPulledOut(this.client.name), () => this.client.pullOut())
  }

  // The card stays open on the ticket wherever it moved.
  private async followed(moved: TicketClientGenerated | null): Promise<TicketClientGenerated | null> {
    await this.page.reader.refresh()
    if (moved) await this.page.cards.follow(this.page.ticket(moved.toJSON()))
    return moved
  }

  async movePrevious(): Promise<TicketData | BacklogItemData | null> {
    const place = this.client.previousPlace
    const moved = place ? await this.page.reader.change(new TicketMove(this.client.name, place.stage.name, place.is_done), () => this.client.movePrevious()) : await this.client.movePrevious()
    return this.landed(moved)
  }

  // A move can land the ticket on a stage, where the card follows it, or in the Backlog, where its item is selected.
  private async landed(moved: TicketData | BacklogItemData | null): Promise<TicketData | BacklogItemData | null> {
    await this.page.reader.refresh()
    if (!moved) return null
    if (isBacklogItem(moved)) this.releaseInto(moved)
    else await this.page.cards.follow(this.page.ticket(moved))
    return moved
  }

  // Moved to the Backlog, a ticket is off the board, so nothing stays open on it and the item now holding it is selected.
  private releaseInto(holdingItem: BacklogItemData): void {
    this.letGo()
    this.page.item(holdingItem).select()
  }

  private letGo(): void {
    this.page.cards.releaseTicket(this)
    this.page.panels.closeTicketPanels(this)
  }

  // Deleted, the ticket and its session folder are gone, so nothing stays open on it. Python answers nothing either way,
  // so the board is read again to show what is there.
  async delete(): Promise<null> {
    await this.client.delete()
    this.letGo()
    await this.page.reader.refresh()
    return null
  }
}
