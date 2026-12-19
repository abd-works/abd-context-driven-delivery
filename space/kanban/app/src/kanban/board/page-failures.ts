import { chatOfPage, projectOfPage } from '@cdd/cdd-shared'
import { ChatToldFailures } from '@cdd/cdd-page-failures'

import { BoardApi, type Send } from './board-api'
import type { BoardStore } from '../shared/board-store'

// How long after the chat was told of a failure text the same text is told again: a call that fails and answers again
// every few seconds would otherwise tell the chat each time.
export const TELL_AGAIN_AFTER_MILLISECONDS = 60_000

// What failed on the board page: shown on the page as a toast, and sent to the chat chosen for messages (the base's
// ChatToldFailures, which the page holds); chat is the chat whose ?chat= link opened the page, chosen first while no chat
// is. A failure goes to the chat once while it lasts, so the read every two seconds meeting it again sends it once; it
// ends when any call that met it answers, or, for a server that was down, when any call answers and the band across the
// page goes. Met again after that, it is a fault that came back, and the chat is told again, at most once a minute for
// one text: a return within the minute is told once when the minute ends, so a failure that flaps is never silent and
// never floods the chat.
export class PageFailures {
  // The failures that have not ended, each with the calls that met it, any of which ends it by answering; none for a
  // server that was down, which any answer ends.
  private readonly lasting = new Map<string, Set<string> | null>()
  private readonly chatTold: ChatToldFailures

  constructor(
    private readonly store: BoardStore,
    send: Send,
    chat: string = chatOfPage(),
  ) {
    this.chatTold = new ChatToldFailures({
      openedFrom: chat,
      apiTelling: notTold => new BoardApi(store, { fail: notTold, serverDown: notTold, answered: () => {} }, send, projectOfPage(), false),
      show: (failure, context) => this.show(failure, context),
      notTold: reason => this.store.toast(`The chat chosen for messages was not told: ${reason}`, true),
      tellAgainAfterMs: TELL_AGAIN_AFTER_MILLISECONDS,
    })
  }

  // An arrow, so an api and the window's listeners can be handed it as it is.
  readonly fail = (failure: string, context: string): void => this.chatTold.fail(failure, context)

  // A thrown failure, said in its own words.
  readonly failWith = (failure: unknown, context: string): void => this.chatTold.failWith(failure, context)

  // A server that does not answer shows in the band across the page, not as a toast, and is told to the chat.
  serverDown(failure: string, context: string): void {
    this.store.change({ serverFailure: failure })
    this.lasting.set(failure, null)
    this.chatTold.tell(failure, context)
  }

  // A call answered: each failure it met, and a server that was down, has ended, so meeting it again tells the chat again.
  answered(context: string): void {
    for (const [failure, metIn] of this.lasting) {
      if (metIn !== null && !metIn.has(context)) continue
      this.lasting.delete(failure)
      this.chatTold.forgetTold(failure)
    }
  }

  private show(failure: string, context: string): void {
    const metIn = this.lasting.get(failure)
    if (metIn === undefined) this.lasting.set(failure, new Set([context]))
    else metIn?.add(context)
    this.store.toast(failure, true)
  }
}
