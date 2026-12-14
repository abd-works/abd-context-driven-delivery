import type { BacklogItemClient } from '../backlog-item/backlog-item-client'
import type { BoardPage } from '../board/board-page'
import type { RootChoice } from '../shared/board-store'
import type { TicketClient } from './ticket-client'

// Browsing for the ticket's own workpath.
export const TICKET_ROOT = 'ticket'

const parentOf = (path: string): string => path.split('/').slice(0, -1).join('/')

// The roots dialog: where a ticket's session works. The choice goes to the ticket's tools, and the dialog reads the
// workpath back from the board.
export class RootChoiceClient {
  constructor(private readonly page: BoardPage) {}

  // The title of the item being started, from the press that starts it until its ticket is read: a second press in
  // that time would ask Python to start an item that is no longer in the Backlog.
  private starting: string | null = null

  private get choice(): RootChoice | null {
    return this.page.store.state.rootChoice
  }

  private change(changed: Partial<RootChoice>): void {
    this.page.store.change(state => ({ rootChoice: state.rootChoice ? { ...state.rootChoice, ...changed } : null }))
  }

  // The ticket as the board read it last, not as it was when the dialog opened, so a workpath just chosen shows at once.
  get ticket(): TicketClient | undefined {
    const opened = this.choice?.ticket
    if (!opened) return undefined
    const everyTicket = this.page.board.tickets.flatMap(ticket => [ticket, ...ticket.childTickets])
    return everyTicket.find(ticket => ticket.name === opened.name) ?? opened
  }

  openFor(ticket: TicketClient): void {
    this.page.store.change({ rootChoice: { ticket, startingItem: null, browsing: null } })
  }

  // An item starts once a person has chosen the folder its session works in.
  async openToStart(backlogItem: BacklogItemClient): Promise<void> {
    this.page.store.change({ rootChoice: { ticket: null, startingItem: backlogItem.toJSON(), browsing: null } })
    await this.browse(TICKET_ROOT, '')
  }

  async browse(target: string, path: string): Promise<void> {
    const folders = await this.page.board.folders(path)
    if (folders) this.change({ browsing: { target, path, folders } })
  }

  up(): Promise<void> {
    const browsing = this.choice?.browsing
    return browsing ? this.browse(browsing.target, parentOf(browsing.path)) : Promise.resolve()
  }

  stopBrowsing(): void {
    if (this.choice?.startingItem) return this.close()
    this.change({ browsing: null })
  }

  // The folder being browsed becomes the ticket's workpath, or the workpath of the item being started.
  async use(): Promise<void> {
    const browsing = this.choice?.browsing
    if (!browsing) return
    if (this.choice?.startingItem) return this.start(browsing.path)
    const ticket = this.ticket
    if (!ticket) return
    await ticket.sessionClient.chooseWorkpath(browsing.path)
    await this.page.reader.refresh()
    this.change({ browsing: null })
  }

  // Started, the dialog stays open on the new ticket so its areas can be set up with the chat, while the ticket opens in
  // its own worktree with its chat started there, as Activate does: starting an item is beginning its work.
  private async start(path: string): Promise<void> {
    const item = this.choice?.startingItem
    if (!item || this.starting === item.title) return
    this.starting = item.title
    const started = await this.page.item(item).start(undefined, path).finally(() => {
      this.starting = null
    })
    if (!started) return
    const ticket = this.page.ticket(started)
    this.page.store.change({ rootChoice: { ticket, startingItem: null, browsing: null } })
    await this.page.activation.activate(ticket)
  }

  close(): void {
    this.page.store.change({ rootChoice: null })
  }
}
