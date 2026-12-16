import { chatOfPage, projectOfPage } from '@cdd/cdd-shared'
import { ChatToldFailures } from '@cdd/cdd-page-failures'

import { BoardApi, type Send } from './board-api'
import type { BoardStore } from '../shared/board-store'

// What failed on the board page: shown on the page as a toast, and sent to the chat chosen for messages; chat is the
// chat whose ?chat= link opened the page, chosen first while no chat is. A failure goes to the chat once while it lasts,
// so the read every two seconds meeting it again sends it once; it ends when the call that failed answers, or, for a
// server that was down, when any call answers and the band across the page goes. Met again after that, it is a fault
// that came back, and the chat is told again.
export class PageFailures extends ChatToldFailures {
  // The failures that have not ended, each with the call that ends it by answering; none for a server that was down.
  private readonly lasting = new Map<string, string | null>()
  // The failures that ended since the chat was told of them.
  private readonly endedSinceTold = new Set<string>()

  constructor(
    private readonly store: BoardStore,
    send: Send,
    chat: string = chatOfPage(),
  ) {
    super(chat, notTold => new BoardApi(store, { fail: notTold, serverDown: notTold, answered: () => {} }, send, projectOfPage(), false))
  }

  // A server that does not answer shows in the band across the page, not as a toast, and is told to the chat.
  serverDown(failure: string, context: string): void {
    this.store.change({ serverFailure: failure })
    this.lasting.set(failure, null)
    this.tellChat(failure, context)
  }

  answered(context: string): void {
    for (const [failure, endsWith] of this.lasting) {
      if (endsWith !== null && endsWith !== context) continue
      this.lasting.delete(failure)
      this.endedSinceTold.add(failure)
    }
  }

  protected show(failure: string, context: string): void {
    if (!this.lasting.has(failure)) this.lasting.set(failure, context)
    this.store.toast(failure, true)
  }

  protected tellChat(failure: string, context: string): void {
    if (this.endedSinceTold.delete(failure)) return void this.sendToChat(failure, context)
    super.tellChat(failure, context)
  }

  protected notTold(reason: string): void {
    this.store.toast(`The chat chosen for messages was not told: ${reason}`, true)
  }
}
