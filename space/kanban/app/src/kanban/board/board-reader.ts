import { HeldCall } from '@cdd/cdd-browser-api'
import { BoardClientGenerated, type BoardData } from '../../../../web/generated/board'

import { BoardClient, changesOf } from './board-client'
import type { TicketClient } from '../ticket/ticket-client'
import type { BoardPage } from './board-page'
import { PendingChanges, type PendingChange } from '../shared/pending-changes'

// The least time between two answers of the board's wait: while chats work, a ticket's log changes every few seconds,
// and the page draws the board no more often than it read it before it waited.
const BOARD_ANSWERS_APART_MILLISECONDS = 2000

// A wait the board api answered with nothing: the api has shown why, and the wait is held again after a longer wait.
class BoardNotRead extends Error {}

// Keeps the page's copy of the board current. The agent changes the board without telling the page, so the page holds one
// call open on it (board.show_after), which the server answers as soon as what the board is read from changes.
export class BoardReader {
  private reads = 0
  private latestApplied = 0
  // The board tool the reads go through, made at the first read, once the page has its api. It is not the page's board,
  // which stays the read it was made from until the store holds a new one, so announcements compare two reads.
  private source: BoardClientGenerated | null = null
  // The board as the server last answered it, before the changes the page shows ahead of it are laid over it.
  private latestRead: BoardData | null = null
  readonly pending = new PendingChanges()

  constructor(private readonly page: BoardPage) {}

  // Reads can overlap with a move's own read, so a slower, older answer never replaces a newer one.
  async refresh(): Promise<void> {
    const order = ++this.reads
    this.source ??= new BoardClientGenerated(this.page.readingApi)
    const shown = await this.source.show()
    if (!shown || order < this.latestApplied) return
    this.latestApplied = order
    await this.apply(shown.toJSON())
  }

  // A change a person makes shows at once and stays over every read until one shows it; one the server refuses is taken
  // back, and the refusal is shown the way every failed call is.
  async change<T>(made: PendingChange, send: () => Promise<T | null>): Promise<T | null> {
    this.pending.add(made)
    this.redraw()
    const answer = await send()
    if (answer !== null) return answer
    this.pending.drop(made)
    this.redraw()
    return null
  }

  private redraw(): void {
    const read = this.latestRead ?? this.page.store.state.board
    if (read) this.page.store.change({ board: this.pending.over(read) })
  }

  private async apply(shown: BoardData): Promise<void> {
    const { store } = this.page
    const before = store.state.board ? this.page.board : null
    this.latestRead = shown
    store.change({ board: this.pending.over(shown), now: Date.now() })
    const after = this.page.board
    for (const announcement of this.announcementsOf(shown)) store.toast(announcement)
    if (JSON.stringify(before) !== JSON.stringify(after)) await this.page.reloadOpen()
  }

  // Announcements compare server reads, not the page: a person's own move already shows there before the server
  // answers, so the page never sees it change. A read taken while a move is being saved can show a ticket in two
  // places, so each ticket is compared with the last read that showed it once.
  private lastSeen = new Map<string, TicketClient>()
  private lastRead: BoardClient | null = null

  private announcementsOf(shown: BoardData): string[] {
    const read = new BoardClient(shown, this.page)
    const names = read.tickets.map(ticket => ticket.client.name)
    const changes = read.tickets
      .filter(ticket => names.indexOf(ticket.client.name) === names.lastIndexOf(ticket.client.name))
      .flatMap(ticket => {
        const was = this.lastSeen.get(ticket.client.name)
        this.lastSeen.set(ticket.client.name, ticket)
        return was ? changesOf(was, ticket) : []
      })
    const returns = this.lastRead ? read.returnsSince(this.lastRead) : []
    this.lastRead = read
    return [...changes, ...returns]
  }

  // Holds one call open on the board while the page is open, so a change any chat or window makes shows as soon as the
  // server answers it: the next is held once each answers, no sooner than BOARD_ANSWERS_APART_MILLISECONDS after it,
  // after longer waits when one fails, and none while the page is hidden (HeldCall); never a read on a timer. After
  // each answer the page looks whether its server serves a new build. Answers how to stop, which lets go of the call held.
  follow(): () => void {
    const waits = new HeldCall(signal => this.waited(signal), () => true, { failed: () => undefined, missing: () => undefined }, { answeredWait: () => BOARD_ANSWERS_APART_MILLISECONDS })
    waits.hold()
    return () => waits.stop()
  }

  // A failure was shown by the board api, which every call of the page posts through, so the wait only holds again.
  private async waited(signal: AbortSignal): Promise<boolean> {
    const order = ++this.reads
    this.source ??= new BoardClientGenerated(this.page.readingApi)
    const shown = await this.source.showAfter(this.latestRead?.version ?? 0, undefined, signal)
    if (!shown) throw new BoardNotRead()
    if (order >= this.latestApplied) {
      this.latestApplied = order
      await this.apply(shown.toJSON())
    }
    await this.page.build.check()
    return true
  }
}
