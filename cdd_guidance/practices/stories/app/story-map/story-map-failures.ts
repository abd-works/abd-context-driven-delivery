import { ChatToldFailures, type FailureFixData } from '@cdd/cdd-page-failures'

// What failed on the Story UI page: shown on the page until the person dismisses it, and sent to the chat that opened
// the page, once each, through the StoryMapApi the page makes for it (main.tsx); with how far that chat's fix of it has
// come, as the chat reports it.
export class StoryMapFailures extends ChatToldFailures {
  private shownFailure: string | null = null
  private reportedFix: FailureFixData | null = null
  private readonly listeners = new Set<() => void>()

  get shown(): string | null {
    return this.shownFailure
  }

  // The stage the chat's fix of the shown failure has reached; none until the chat reports one.
  get fix(): FailureFixData | null {
    return this.reportedFix
  }

  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  dismiss(): void {
    this.stopWatchingFix()
    this.showOnly(null)
  }

  protected fixReported(fix: FailureFixData): void {
    if (fix.failure !== this.shownFailure) return
    this.reportedFix = fix
    this.changed()
  }

  protected show(failure: string): void {
    this.showOnly(failure)
  }

  protected notTold(reason: string): void {
    this.showOnly(`The chat that opened the Story UI was not told: ${reason}`)
  }

  private showOnly(failure: string | null): void {
    if (failure !== this.shownFailure) this.reportedFix = null
    this.shownFailure = failure
    this.changed()
  }

  private changed(): void {
    for (const listener of this.listeners) listener()
  }
}
