import type { CddApi } from '@cdd/cdd-shared'
import { ChatToldFailures, type FailureFixData } from '@cdd/cdd-page-failures'

import type { FramingPage } from './story-map-framing'

// What failed on the Story UI page: shown on the page until the person dismisses it, and sent to the chat chosen for
// messages, once each, through the StoryMapApi the page makes for it (main.tsx); with how far that chat's fix of it has
// come, as the chat reports it. Framed as a pane of the guidance page, it shows none itself and tells no chat: each goes
// to that page's error icon, where every pane's failures are listed and Fix sends one to the chat (the person,
// 2026-12-17: "why are erros showing here they belong in the pnel").
export class StoryMapFailures extends ChatToldFailures {
  private shownFailure: string | null = null
  // What the page was doing when the shown failure happened, sent with it to the chat.
  private shownContext = ''
  // Whether the person has sent the shown failure to the chat again from the page, and the chat has it.
  private sentByHand = false
  private reportedFix: FailureFixData | null = null
  // The failures shown and ended since the chat was told them.
  private readonly endedSinceTold = new Set<string>()
  private readonly listeners = new Set<() => void>()

  constructor(openedFrom: string, apiTelling: (notTold: (reason: string) => void) => CddApi, private readonly framing: FramingPage | null = null) {
    super(openedFrom, apiTelling)
  }

  get shown(): string | null {
    return this.shownFailure
  }

  // The stage the chat's fix of the shown failure has reached; none until the chat reports one.
  get fix(): FailureFixData | null {
    return this.reportedFix
  }

  get isSentByHand(): boolean {
    return this.sentByHand
  }

  // Send the failure the page shows to the chat chosen for messages again, as the person asks from the failure band.
  async sendShownToChat(): Promise<void> {
    const failure = this.shownFailure
    if (!failure) return
    const delivered = await this.sendToChat(failure, this.shownContext)
    if (!delivered || failure !== this.shownFailure) return
    this.sentByHand = true
    this.changed()
  }

  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  // The failure shown ends, dismissed by the person or gone once what failed answered; met again, it is a failure of
  // its own, which the chat is told again.
  dismiss(): void {
    if (this.shownFailure) this.endedSinceTold.add(this.shownFailure)
    this.stopWatchingFix()
    this.showOnly(null)
  }

  protected tellChat(failure: string, context: string): void {
    if (this.framing?.isFramed) return
    if (this.endedSinceTold.delete(failure)) return void this.sendToChat(failure, context)
    super.tellChat(failure, context)
  }

  protected fixReported(fix: FailureFixData): void {
    if (fix.failure !== this.shownFailure) return
    this.reportedFix = fix
    this.changed()
  }

  protected show(failure: string, context: string): void {
    if (this.framing?.isFramed) return this.framing.showFailure(failure, context)
    this.showOnly(failure)
    this.shownContext = context
  }

  protected notTold(reason: string): void {
    if (this.framing?.isFramed) return
    this.showOnly(`The chat chosen for messages was not told: ${reason}`)
    this.shownContext = 'Telling the chat chosen for messages of a failure in the Story UI'
  }

  private showOnly(failure: string | null): void {
    if (failure !== this.shownFailure) {
      this.reportedFix = null
      this.sentByHand = false
    }
    this.shownFailure = failure
    this.changed()
  }

  private changed(): void {
    for (const listener of this.listeners) listener()
  }
}
