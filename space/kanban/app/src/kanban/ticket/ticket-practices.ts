import { PracticeClientGenerated } from '../../../../../../harness/guidance/web/generated/practice'

import type { BoardPage } from '../board/board-page'
import type { TicketClient } from './ticket-client'

// The practices a ticket's session works on, as Python sends them with the ticket: each answers its own tools, and a
// person turns one on or off from the ticket.
export class TicketPractices {
  constructor(
    private readonly ticket: TicketClient,
    private readonly page: BoardPage,
  ) {}

  client(practice: string): PracticeClientGenerated {
    return new PracticeClientGenerated(this.ticket.client.api, this.sent(practice))
  }

  // Python sends every practice of the ticket's session with whether it works on it.
  isOn(practice: string): boolean {
    return this.sent(practice)?.enabled === true
  }

  // The practice whose key is practice, as Python sent it among the session's practices; null when it sent none.
  private sent(practice: string) {
    return this.ticket.client.session.practices.every.find(each => each.name === practice) ?? null
  }

  async enable(practice: string, isEnabled: boolean): Promise<boolean> {
    const saved = await this.client(practice).enable(isEnabled)
    await this.page.reader.refresh()
    if (!saved) return false
    if (!isEnabled) this.page.cards.dropPractice(this.ticket, practice)
    const name = this.page.board.practiceNamed(practice)?.name ?? practice
    this.page.store.toast(`${name} ${isEnabled ? 'on' : 'off'} for ${this.ticket.client.title} · saved to ${this.ticket.client.session.session_file}`)
    return true
  }
}
