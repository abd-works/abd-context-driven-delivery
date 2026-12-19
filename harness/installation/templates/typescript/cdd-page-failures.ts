import type { CddApi } from './cdd-shared'
import { ReadInTurn } from './cdd-browser-api'
import { FixSendingClientGenerated } from '__FIX_SENDING__'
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

  // The page no longer counts failure as told, so meeting it again tells the chat again.
  forgetTold(failure: string): void {
    this.toldChat.delete(failure)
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
      if (told === null) {
        this.toldChat.delete(failure)
        return false
      }
      this.fixWatch.watch(failure)
      return true
    } catch (reason) {
      this.toldChat.delete(failure)
      this.telling.notTold(reasonOf(reason))
      return false
    }
  }
}

// One failure a page's failure list shows, how many times the page met it while it showed, when the page first met it
// among every failure of the page (metNext), and the stage the chat reports of its fix: '' until the chat reports one,
// then fixing, fixed, reload or reinstall.
export type ShownPageFailure = { failure: string; count: number; met: number; fixStage: string }

// What a page gives its failure list (PageFailureList).
export type PageFailureListing = {
  // The page's way to its server, which the chat is told through.
  api: CddApi
  // The chat whose ?chat= link opened the page, none for a page opened otherwise.
  openedFrom: string
  // When the page met a failure among every failure it met, the same count its other failure lists take theirs from.
  metNext: () => number
  // The most failures the list keeps: the latest ones.
  mostShown: number
  // The most times the list counts one failure met.
  mostRepeatsCounted: number
}

type FailuresListener = (failures: ShownPageFailure[]) => void

// Every failure a page meets outside its files: shown on its error icon, and in the failure list the icon opens, until
// the person takes it off, and sent to the chat chosen for messages, which shows it on its chat bar as it shows its own,
// so the person can have the chat fix it. A failure met again while it shows, as a progress read every few hundred
// milliseconds meets it, is counted on its line and not sent again; once the person takes it off, or the list drops it
// for newer ones, meeting it again shows it and sends it again, since a fault that comes back is still broken. The list
// keeps the latest mostShown.
export class PageFailureList {
  private failures: ShownPageFailure[] = []
  private readonly chat: ChatToldFailures
  private readonly listeners = new Set<FailuresListener>()
  private readonly dismissedFollowers = new Set<(failure: string) => void>()
  // Whether the person opened the failure list from the error icon; it opens only when they press the icon, never when
  // a failure comes (the person, 2026-12-17: "you need to notify the icon on the panel and hover to see details, and
  // click to see error list").
  private listOpen = false

  constructor(private readonly listing: PageFailureListing) {
    this.chat = new ChatToldFailures({
      openedFrom: listing.openedFrom,
      apiTelling: () => listing.api,
      show: failure => this.show(failure),
      notTold: reason => this.show(`The chat was not told: ${reason}`),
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
    this.change(this.failures.filter(shown => shown.failure !== failure))
    this.dismissedFollowers.forEach(follower => follower(failure))
  }

  // follower is told each failure the person takes off the failure list, such as a pane framed on the page whose own
  // edits it refused, until the answer is called.
  onDismissed(follower: (failure: string) => void): () => void {
    this.dismissedFollowers.add(follower)
    return () => void this.dismissedFollowers.delete(follower)
  }

  private show(failure: string): void {
    const met = this.failures.find(shown => shown.failure === failure)
    if (met) return this.countAgain(met)
    const kept = [...this.failures, { failure, count: 1, met: this.listing.metNext(), fixStage: '' }]
    kept.slice(0, -this.listing.mostShown).forEach(dropped => this.chat.forgetTold(dropped.failure))
    this.change(kept.slice(-this.listing.mostShown))
  }

  private countAgain(met: ShownPageFailure): void {
    if (met.count >= this.listing.mostRepeatsCounted) return
    this.change(this.failures.map(shown => (shown === met ? { ...shown, count: shown.count + 1 } : shown)))
  }

  // Each stage the chat reports of its fix of a failure the page shows, drawn on its line and, while it is the newest
  // failure, on the error icon.
  private fixReported(fix: FailureFixData): void {
    if (!this.failures.some(shown => shown.failure === fix.failure)) return
    this.change(this.failures.map(shown => (shown.failure === fix.failure ? { ...shown, fixStage: fix.state } : shown)))
  }

  private change(failures: ShownPageFailure[]): void {
    this.failures = failures
    this.listeners.forEach(listener => listener(failures))
  }
}
