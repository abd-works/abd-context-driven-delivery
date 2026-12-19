import type { CddApi } from './cdd-shared'
import { ReadInTurn } from './cdd-browser-api'
import { FixSendingClientGenerated, type FixSending } from '__FIX_SENDING__'
import { FailureFixClientGenerated, type FailureFixData } from '__FAILURE_FIX__'

export type { FailureFixData }

// A thrown failure in its own words.
export const reasonOf = (failure: unknown): string => (failure instanceof Error ? failure.message : String(failure))

// How often a page reads how far the chat's fix of a failure has come.
export const FIX_READ_MS = 2_000
// The stages after which the chat has nothing more to report: the fix is served, or waits on the person.
const FINAL_STAGES = ['fixed', 'reload', 'reinstall']

// What a page says of each stage the chat reports, the same on every page.
export const FIX_STAGES_SAID: Record<string, string> = {
  fixing: 'The chat is fixing this.',
  fixed: 'Fixed by the chat.',
  reload: 'Fixed by the chat: reload the page to get the fix.',
  reinstall: 'Fixed by the chat: install CDD again to get the fix.',
}

// How far the chat's fix of one failure the page showed has come (failure-fix.of), read every FIX_READ_MS once the
// chat has the failure, and handed to the page at each stage the chat reports: fixing, with the root cause once found;
// then fixed, reload or reinstall, after which it stops reading. Read in turn (ReadInTurn): after longer waits while the
// cdd server does not answer, and not on its timer while the page is hidden. A read the api answers with nothing, because
// the server did not answer, stops it too: the api has already said why on the page.
export class FailureFixWatch {
  private reads: ReadInTurn | null = null

  constructor(
    private readonly api: CddApi,
    private readonly reported: (fix: FailureFixData) => void,
  ) {}

  watch(failure: string): void {
    this.stop()
    const reads: ReadInTurn = new ReadInTurn(() => this.read(failure, reads), FIX_READ_MS)
    this.reads = reads
    reads.later()
  }

  stop(): void {
    this.reads?.stop()
    this.reads = null
  }

  // One read of how far the fix of failure has come; answers whether the server answered it.
  private async read(failure: string, reads: ReadInTurn): Promise<boolean> {
    let fix: FailureFixData | null
    try {
      fix = await FailureFixClientGenerated.of(this.api, failure)
    } catch {
      return false
    }
    if (!fix) {
      reads.stop()
      return false
    }
    if (fix.state) this.reported(fix)
    if (FINAL_STAGES.includes(fix.state)) reads.stop()
    return true
  }
}

// What a page gives the failures it tells the chat of (ChatToldFailures).
export type ChatTelling = {
  // The chat whose ?chat= link opened the page, none for a page opened otherwise.
  openedFrom: string
  // Makes the api the chat is told through, handed what the page says when the chat could not be told.
  apiTelling: (notTold: (reason: string) => void) => CddApi
  // Shows failure on the page; context says what the page was doing when it failed.
  show: (failure: string, context: string) => void
  // What the page says when the chosen chat could not be told.
  notTold: (reason: string) => void
  // Each stage the chat reports of its fix of the failure the page shows; none for a page that draws none.
  fixReported?: (fix: FailureFixData) => void
  // How long after the chat was last told of a failure the page forgot telling it (forgetTold) it is told again; none
  // tells it again at once.
  tellAgainAfterMs?: number
}

// What failed on a page: shown on the page, and sent to the chat chosen for messages (FixSending.tell_failure), which
// shows it on its chat bar so the person can have that chat fix it. The chat whose ?chat= link opened the page is chosen
// first while no chat is, so it hears of the page's failures until a person chooses another. A failure the page meets
// again, as a read every two seconds does, goes to the chat once, until the page forgets telling it, as when the person
// takes it off or the call that met it answers; met again after that, it is told again, at most once each
// tellAgainAfterMs, so a failure that flaps is never silent and never floods the chat. A page holds one and gives it
// how it shows a failure (ChatTelling).
export class ChatToldFailures {
  readonly openedFrom: string
  // The failures already sent to the chosen chat, or waiting to be sent again.
  private readonly toldChat = new Set<string>()
  // When the chat was last sent each failure.
  private readonly toldAt = new Map<string, number>()
  // The failures met again within tellAgainAfterMs of the chat last being sent them, each sent when that time ends.
  private readonly heldBack = new Map<string, ReturnType<typeof setTimeout>>()
  // The failures the chat did not get, each with what the page was doing, kept to send once a chat is chosen
  // (sendUnsent): while no chat is chosen for messages every chat refuses them.
  private readonly unsent = new Map<string, string>()

  // Telling the chat goes through an api of its own, whose failures are only said on the page: sending them to the chat
  // again would fail the same way.
  private readonly chatApi: CddApi

  // How far the chat's fix of the failure it was last told has come.
  private readonly fixWatch: FailureFixWatch

  constructor(private readonly telling: ChatTelling) {
    this.openedFrom = telling.openedFrom
    this.chatApi = telling.apiTelling(reason => telling.notTold(reason))
    this.fixWatch = new FailureFixWatch(this.chatApi, fix => telling.fixReported?.(fix))
  }

  // The page no longer shows the failure, so it stops reading how its fix has come along.
  stopWatchingFix(): void {
    this.fixWatch.stop()
  }

  // An arrow, so an api and the window's listeners can be handed it as it is.
  readonly fail = (failure: string, context: string): void => {
    this.telling.show(failure, context)
    this.tell(failure, context)
  }

  // A thrown failure, said in its own words.
  readonly failWith = (failure: unknown, context: string): void => this.fail(reasonOf(failure), context)

  // Tells the chat of failure unless it was told already; one the page forgot telling within tellAgainAfterMs of the
  // last telling is told when that time ends.
  tell(failure: string, context: string): void {
    if (this.toldChat.has(failure) || this.heldBack.has(failure)) return
    const wait = (this.toldAt.get(failure) ?? Number.NEGATIVE_INFINITY) + (this.telling.tellAgainAfterMs ?? 0) - Date.now()
    if (wait <= 0) return void this.send(failure, context)
    this.heldBack.set(failure, setTimeout(() => {
      this.heldBack.delete(failure)
      void this.send(failure, context)
    }, wait))
  }

  // The page no longer counts failure as told, so meeting it again tells the chat again; one the person took off is
  // no longer kept to send either.
  forgetTold(failure: string): void {
    this.toldChat.delete(failure)
    this.unsent.delete(failure)
  }

  // Whether a failure the chat did not get is kept to send.
  get hasUnsent(): boolean {
    return this.unsent.size > 0
  }

  // Send each failure the chat did not get, as once a person chooses a chat for messages; whether the chat now has
  // them all.
  async sendUnsent(): Promise<boolean> {
    const sent = await Promise.all([...this.unsent].map(([failure, context]) => this.send(failure, context)))
    return sent.every(Boolean)
  }

  // Send failure to the chat chosen for messages, even one it was told already, as the person asks from the page;
  // whether the chat has it. It counts as told from the moment it is sent, so a page that forgets telling it while the
  // chat has not yet answered tells it again. A failure the chat did not get is sent again the next time the page meets
  // it, and its fix is read only once the chat has it.
  async send(failure: string, context: string): Promise<boolean> {
    this.toldAt.set(failure, Date.now())
    this.toldChat.add(failure)
    try {
      const told = await new FixSendingClientGenerated(this.chatApi).tellFailure(failure, context, this.openedFrom)
      if (told === null) return this.notSent(failure, context)
      this.unsent.delete(failure)
      this.fixWatch.watch(failure)
      return true
    } catch (reason) {
      this.telling.notTold(reasonOf(reason))
      return this.notSent(failure, context)
    }
  }

  private notSent(failure: string, context: string): false {
    this.toldChat.delete(failure)
    this.unsent.set(failure, context)
    return false
  }
}

// The most failures a failure list keeps, the latest; a failure whose words change each time, such as one naming a count
// or an id, would otherwise fill the list.
export const MOST_FAILURES_SHOWN = 20

// The most times a failure's line counts it met; a read every few seconds meets a lasting failure without end, and a
// count past this tells the person nothing more, so the list is not drawn again for it.
export const MOST_REPEATS_COUNTED = 99

let metSoFar = 0

// The place of a failure just met among every failure the page met, in whichever of its lists, so the error icon takes
// the colour of the newest of them all.
export function metNext(): number {
  metSoFar += 1
  return metSoFar
}

// What every failure a list shows holds: what failed, how many times the page met it while it showed, and when the page
// first met it among every failure of the page (metNext).
export type FailureMet = { failure: string; count: number; met: number }

// Where a list keeps the failures it shows: a page that draws them from a store of its own keeps them there.
export type FailuresKept<Shown extends FailureMet> = { kept: () => Shown[]; keep: (failures: Shown[]) => void }

// The failures a page shows until the person takes them off: a failure met again while it shows is counted on its line,
// up to MOST_REPEATS_COUNTED, and never shown twice; the list keeps the latest MOST_FAILURES_SHOWN and says which it
// dropped, so the page forgets what it did for them. Every failure list of a page is one of these, each line holding
// what its page adds to a failure (Shown), such as the Files pane's Fix with causes.
export class FailuresShown<Shown extends FailureMet> {
  constructor(
    private readonly where: FailuresKept<Shown>,
    private readonly dropped: (failure: string) => void = () => undefined,
  ) {}

  get shown(): Shown[] {
    return this.where.kept()
  }

  find(failure: string): Shown | undefined {
    return this.shown.find(shown => shown.failure === failure)
  }

  // Whether failure is new to the list: one already shown is counted again on its line; a new one is made by made from
  // what every line holds.
  show(failure: string, made: (met: FailureMet) => Shown): boolean {
    const met = this.find(failure)
    if (met) {
      if (met.count < MOST_REPEATS_COUNTED) this.changed(failure, { count: met.count + 1 } as Partial<Shown>)
      return false
    }
    const kept = [...this.shown, made({ failure, count: 1, met: metNext() })]
    kept.slice(0, -MOST_FAILURES_SHOWN).forEach(gone => this.dropped(gone.failure))
    this.where.keep(kept.slice(-MOST_FAILURES_SHOWN))
    return true
  }

  // What changed on failure's line, when it shows.
  changed(failure: string, change: Partial<Shown>): void {
    if (!this.find(failure)) return
    this.where.keep(this.shown.map(shown => (shown.failure === failure ? { ...shown, ...change } : shown)))
  }

  // The person took failure off the list.
  dismiss(failure: string): void {
    this.takeOff(shown => shown.failure === failure)
  }

  // Takes off every failure isGone says, such as what the page said before of a file it read again.
  takeOff(isGone: (shown: Shown) => boolean): void {
    if (this.shown.some(isGone)) this.where.keep(this.shown.filter(shown => !isGone(shown)))
  }
}

// One failure a page's failure list shows, and the stage the chat reports of its fix: '' until the chat reports one,
// then fixing, fixed, reload or reinstall.
export type ShownPageFailure = FailureMet & { fixStage: string }

// What a page gives its failure list (PageFailureList).
export type PageFailureListing = {
  // The page's way to its server, which the chat is told through.
  api: CddApi
  // The chat whose ?chat= link opened the page, none for a page opened otherwise.
  openedFrom: string
}

type FailuresListener = (failures: ShownPageFailure[]) => void

// Every failure a page meets outside its files: shown on its error icon, and in the failure list the icon opens, until
// the person takes it off, and sent to the chat chosen for messages, which shows it on its chat bar as it shows its own,
// so the person can have the chat fix it. A failure met again while it shows, as a progress read every few hundred
// milliseconds meets it, is counted on its line and not sent again; once the person takes it off, or the list drops it
// for newer ones, meeting it again shows it and sends it again, since a fault that comes back is still broken. The list
// keeps the latest MOST_FAILURES_SHOWN (FailuresShown).
export class PageFailureList {
  private failures: ShownPageFailure[] = []
  private readonly list: FailuresShown<ShownPageFailure>
  private readonly chat: ChatToldFailures
  private readonly listeners = new Set<FailuresListener>()
  private readonly dismissedFollowers = new Set<(failure: string) => void>()
  // What the list said of each time the chat was not told, taken off once the chat has every failure it missed.
  private readonly notToldSaid = new Set<string>()
  // Whether the person opened the failure list from the error icon; it opens only when they press the icon, never when
  // a failure comes (the person, 2026-12-17: "you need to notify the icon on the panel and hover to see details, and
  // click to see error list").
  private listOpen = false

  constructor(listing: PageFailureListing) {
    this.list = new FailuresShown({ kept: () => this.failures, keep: failures => this.change(failures) }, dropped => this.chat.forgetTold(dropped))
    this.chat = new ChatToldFailures({
      openedFrom: listing.openedFrom,
      apiTelling: () => listing.api,
      show: failure => this.show(failure),
      notTold: reason => this.showNotTold(reason),
      fixReported: fix => this.fixReported(fix),
    })
  }

  get shown(): ShownPageFailure[] {
    return this.failures
  }

  get isListOpen(): boolean {
    return this.listOpen
  }

  // An arrow, so an api and the window's listeners can be handed it as it is.
  readonly fail = (failure: string, context: string): void => this.chat.fail(failure, context)

  // A thrown failure, said in its own words.
  readonly failWith = (failure: unknown, context: string): void => this.chat.failWith(failure, context)

  // Shows on the error icon what a pane has to say to the person alone, such as why the graph refused an edit ("Not
  // saved: ..."), and tells no chat: it is theirs to read, and the list's Fix sends it when they want it fixed (the
  // person, 2026-12-17: "why are errors showing up in ther KG or Striu UI put at top on panelt").
  readonly say = (said: string): void => this.show(said)

  // The person pressed the error icon: the failure list opens, or closes when it was open.
  toggleList(): void {
    this.listOpen = !this.listOpen
    this.change(this.failures)
  }

  // The person closed the failure list; the icon stays while a failure is shown.
  closeList(): void {
    if (!this.listOpen) return
    this.listOpen = false
    this.change(this.failures)
  }

  // Calls listener with the failures shown each time they or the list's opening change; answers what stops it.
  onChange(listener: FailuresListener): () => void {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  // The person took failure off the failure list.
  dismiss(failure: string): void {
    this.chat.forgetTold(failure)
    this.list.dismiss(failure)
    this.dismissedFollowers.forEach(follower => follower(failure))
  }

  // Follows the chat chosen for messages, as the page reads it (FixSending): each time another chat is chosen, every
  // failure the chat did not get, as while no chat was chosen, is sent to it, and once it has them all the list no
  // longer says the chat was not told. Answers what stops following.
  followChosenChat(chosen: Pick<FixSending, 'isRead' | 'chat' | 'onChanged'>): () => void {
    // Until where messages go is first read, no chat is known to be chosen.
    const chosenNow = (): string => (chosen.isRead ? (chosen.chat?.id ?? '') : '')
    let following = chosenNow()
    return chosen.onChanged(() => {
      const now = chosenNow()
      if (!now || now === following) return
      following = now
      void this.chatChosen()
    })
  }

  private async chatChosen(): Promise<void> {
    if (!this.chat.hasUnsent || !(await this.chat.sendUnsent())) return
    this.list.takeOff(shown => this.notToldSaid.has(shown.failure))
    this.notToldSaid.clear()
  }

  private showNotTold(reason: string): void {
    const said = `The chat was not told: ${reason}`
    this.notToldSaid.add(said)
    this.show(said)
  }

  // follower is told each failure the person takes off the failure list, such as a pane framed on the page whose own
  // edits it refused, until the answer is called.
  onDismissed(follower: (failure: string) => void): () => void {
    this.dismissedFollowers.add(follower)
    return () => void this.dismissedFollowers.delete(follower)
  }

  private show(failure: string): void {
    this.list.show(failure, met => ({ ...met, fixStage: '' }))
  }

  // Each stage the chat reports of its fix of a failure the page shows, drawn on its line and, while it is the newest
  // failure, on the error icon.
  private fixReported(fix: FailureFixData): void {
    this.list.changed(fix.failure, { fixStage: fix.state })
  }

  private change(failures: ShownPageFailure[]): void {
    this.failures = failures
    this.listeners.forEach(listener => listener(failures))
  }
}
