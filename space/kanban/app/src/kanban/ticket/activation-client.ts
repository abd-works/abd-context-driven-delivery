import type { BoardPage } from '../board/board-page'
import type { Closing } from '../shared/board-store'
import type { GivenBot } from '../shared/bot-tag'
import type { TicketClient } from './ticket-client'

const LEFT_STEPS: Record<string, string> = { handoff: 'handoff written', commit: 'committed', push: 'pushed', merge: 'merged to main', delete_branch: 'branch deleted', delete_worktree: 'worktree deleted' }

const toggled = (chosen: string[], option: string): string[] => (chosen.includes(option) ? chosen.filter(entry => entry !== option) : [...chosen, option])

// The choices that take the ticket's worktree away, and the one that keeps what it holds by committing it first.
const REMOVING_STEPS = ['delete_worktree', 'delete_branch']
const KEEPING_STEP = 'commit'

// What closing did with the work, in the canvas's words, ahead of the session closed, and the files whose uncommitted
// work went with the worktree, as the closed ticket names them.
function closedReport(closing: Closing, droppedWork: string[]): string {
  const left = Object.keys(LEFT_STEPS)
    .filter(step => closing.leaving.includes(step))
    .map(step => LEFT_STEPS[step] ?? step)
  const dropped = droppedWork.length ? `uncommitted work lost in ${droppedWork.join(', ')}` : ''
  return [left.length ? `${closing.ticket.client.title}: ${left.join(', ')}` : '', dropped, `Session ${closing.ticket.client.title} closed`].filter(Boolean).join(' · ')
}

export const closingHeading = (closing: Closing): string => `Close session ${closing.ticket.client.title}`

// Whether closing as now chosen loses work nobody committed: the worktree holds some, Python warned of it, and the
// person chose to delete the worktree or the branch without choosing to commit first.
export const losesWork = (closing: Closing): boolean =>
  closing.unsavedWork.length > 0 && !closing.leaving.includes(KEEPING_STEP) && REMOVING_STEPS.some(step => closing.leaving.includes(step))

// Activating a ticket opens it in its own worktree in one press, since it changes nothing the chats have open. Closing
// asks first, in a dialog, because it can commit, push, and merge the ticket's work.
export class ActivationClient {
  constructor(private readonly page: BoardPage) {}

  private get closing(): Closing | null {
    return this.page.store.state.closing
  }

  private show(closing: Closing | null): void {
    this.page.store.change({ closing })
  }

  // The board then sends the person to the chat working in that worktree, or, with none working there yet, starts one
  // there, so the person is left with the ticket's chat either way.
  async activate(ticket: TicketClient): Promise<void> {
    ticket.selection.select()
    const activated = await ticket.client.activate()
    await this.page.reader.refresh()
    if (!activated) return
    const opened = this.page.ticket(activated.toJSON())
    opened.selection.choose()
    if (!opened.chat.found) return opened.chatOpening.open()
    this.page.store.toast(`${opened.client.title} is open in its worktree ${opened.client.worktree} · its chat is chosen`)
  }

  // Python says what closing the ticket can do with its work now, with those chosen at first. A read that failed
  // offers nothing, since the page has shown the failure.
  // above names the closed ticket it was dropped above, which closing it puts it above in the same call.
  // given is the bot of the lane it was dropped in, which it is given once the person closes it.
  async startClosing(ticket: TicketClient, above: string | null = null, given: GivenBot | null = null): Promise<void> {
    ticket.selection.select()
    const choices = await ticket.client.closeChoices()
    this.show({
      ticket,
      above,
      given,
      leaving: choices?.chosen ?? [],
      offeredLeaving: choices?.choices ?? [],
      leavingBranch: choices?.branch ?? '',
      unsavedWork: choices?.unsaved_work ?? [],
      warning: choices?.warning ?? '',
    })
  }

  cancel(): void {
    this.show(null)
  }

  toggleLeaving(option: string): void {
    if (this.closing) this.show({ ...this.closing, leaving: toggled(this.closing.leaving, option) })
  }

  async confirm(): Promise<void> {
    const closing = this.closing
    if (!closing) return
    this.show(null)
    // Dropped above a closed card, Python closes it and puts it above that card in one call (ticket.move_before).
    const { ticket, above, given, leaving } = closing
    const closed = await this.page.botLanes.moveTicket(ticket, given, () => (above ? ticket.moveBefore(above, leaving) : ticket.client.close(leaving)))
    await this.page.reader.refresh()
    if (!closed) return
    this.page.ticket(closed.toJSON()).selection.select()
    this.page.store.toast(closedReport(closing, closed.toJSON().dropped_work))
  }
}
