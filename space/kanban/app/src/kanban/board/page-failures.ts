import { chatOfPage, projectOfPage } from '@cdd/cdd-shared'
import { ChatToldFailures } from '@cdd/cdd-page-failures'

import { BoardApi, type Send } from './board-api'
import type { BoardStore } from '../shared/board-store'

// How long after the chat was told of a failure text the same text is told again: a call that fails and answers again
// every few seconds would otherwise tell the chat each time.
export const TELL_AGAIN_AFTER_MILLISECONDS = 60_000

// What failed on the board page: shown on the page as a toast, and sent to the chat chosen for messages; chat is the
// chat whose ?chat= link opened the page, chosen first while no chat is. A failure goes to the chat once while it lasts,
// so the read every two seconds meeting it again sends it once; it ends when any call that met it answers, or, for a
// server that was down, when any call answers and the band across the page goes. Met again after that, it is a fault
// that came back, and the chat is told again, at most once a minute for one text: a return within the minute is told
// once when the minute ends, so a failure that flaps is never silent and never floods the chat.
export class PageFailures extends ChatToldFailures {
  // The failures that have not ended, each with the calls that met it, any of which ends it by answering; none for a
  // server that was down, which any answer ends.
  private readonly lasting = new Map<string, Set<string> | null>()
  // The failures that ended since the chat was told of them.
  private readonly endedSinceTold = new Set<string>()
  // When the chat was last told of each failure text.
  private readonly toldAt = new Map<string, number>()
  // The failures that came back within a minute of the chat being told, each told when the minute ends.
  private readonly heldBack = new Map<string, ReturnType<typeof setTimeout>>()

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
    for (const [failure, metIn] of this.lasting) {
      if (metIn !== null && !metIn.has(context)) continue
      this.lasting.delete(failure)
      this.endedSinceTold.add(failure)
    }
  }

  protected show(failure: string, context: string): void {
    const metIn = this.lasting.get(failure)
    if (metIn === undefined) this.lasting.set(failure, new Set([context]))
    else metIn?.add(context)
    this.store.toast(failure, true)
  }

  protected tellChat(failure: string, context: string): void {
    if (this.endedSinceTold.delete(failure)) return this.tellCameBack(failure, context)
    super.tellChat(failure, context)
  }

  protected sendToChat(failure: string, context: string): Promise<boolean> {
    this.toldAt.set(failure, Date.now())
    return super.sendToChat(failure, context)
  }

  // A failure that came back is told at once, or, within a minute of the chat last being told of it, once the minute ends.
  private tellCameBack(failure: string, context: string): void {
    if (this.heldBack.has(failure)) return
    const wait = (this.toldAt.get(failure) ?? 0) + TELL_AGAIN_AFTER_MILLISECONDS - Date.now()
    if (wait <= 0) return void this.sendToChat(failure, context)
    this.heldBack.set(failure, setTimeout(() => {
      this.heldBack.delete(failure)
      void this.sendToChat(failure, context)
    }, wait))
  }

  protected notTold(reason: string): void {
    this.store.toast(`The chat chosen for messages was not told: ${reason}`, true)
  }
}
