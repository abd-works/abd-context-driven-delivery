import { PROJECT_HEADER, projectOfPage, type CddApi } from './cdd-shared'

// Where every page's own server answers the page's calls: a POST under /api, which the generated routes take to cdd.
export const API_ROOT = '/api'

// The kinds of failure the cdd server answers a call with while a repin or an install restarts it: refused before it
// started (ServerStopping in restart_gate.py) or cut off before it finished, keeping nothing (ToolCallStopped in
// tool_calls.py). Neither call ran, so a page may send it again once the server is back.
export const RESTARTING_KINDS = ['ServerStopping', 'ToolCallStopped']
export const namesARestart = (words: string): boolean => RESTARTING_KINDS.some(kind => words.includes(kind))

// What one send of a call met: the server's answer, read whole, or no server answering at all.
export type Reached = { response: Response; text: string } | { unanswered: TypeError }
export const isUnanswered = (met: Reached): met is { unanswered: TypeError } => 'unanswered' in met

export type Send = (path: string, init: RequestInit) => Promise<Response>
const sentWithFetch: Send = (path, init) => fetch(path, init)
const paused = (ms: number): Promise<void> => new Promise(resume => setTimeout(resume, ms))

// When a page sends a call again: whether what one send met is sent again, and the wait before each send again, none
// once the waits run out. Each page keeps its own, so the same calls are sent again the same number of times with the
// same waits whatever page sends them; a call that may have changed something is sent again only when its page says so.
export class CallingAgain {
  constructor(
    private readonly isSentAgain: (path: string, met: Reached) => boolean,
    private readonly waitBefore: (sentAgain: number) => number | null,
  ) {}

  // A page that sends nothing again.
  static readonly NEVER = new CallingAgain(() => false, () => null)

  // The same wait before each send again, for as long as forMs in all, which may be Infinity.
  static every(everyMs: number, forMs: number): (sentAgain: number) => number | null {
    return sentAgain => (everyMs * sentAgain < forMs ? everyMs : null)
  }

  // Each wait in turn, one before each send again.
  static atWaits(waitsMs: readonly number[]): (sentAgain: number) => number | null {
    return sentAgain => waitsMs[sentAgain] ?? null
  }

  // The wait before the call to path is sent again, after its last send met met and it was sent again sentAgain times
  // already; null sends it no more.
  waitAfter(path: string, met: Reached, sentAgain: number): number | null {
    return this.isSentAgain(path, met) ? this.waitBefore(sentAgain) : null
  }
}

// The waits before a read that failed is made again, each longer, so a server that cannot answer yet is not asked
// again and again; past the last, the read waits as long as after one that answered.
export const READ_AGAIN_AFTER_FAILURES_MS = [2_000, 4_000, 8_000, 16_000, 32_000]

// A read a page makes again and again, such as its whole story map: whatever asks for it, the following of the graph's
// edits, a timer, a Retry or the page opening, one read is out at a time. A read asked for while one is out is owed, and
// one read follows it however many asked, answering each of them. A read that failed is read again after the waits of
// failedWaits, each longer; one that answered is read again after answeredWaitMs, unless something asks sooner, and only
// when something asks with answeredWaitMs null, as for what the change log tells every edit of, the scenarios of a story
// opened. read answers whether it brought what it reads; it shows its own failures and never throws.
// Whether the page can be seen, and what it calls once it is shown again: the document's own visibility, so a frame
// is hidden with the page that frames it. A page with no document, as on a server, is always shown.
export interface PageShown {
  readonly isHidden: boolean
  onShown(shown: () => void): () => void
}

export const DOCUMENT_SHOWN: PageShown = {
  get isHidden() {
    return typeof document !== 'undefined' && document.visibilityState === 'hidden'
  },
  onShown(shown) {
    if (typeof document === 'undefined') return () => {}
    const seen = () => { if (document.visibilityState !== 'hidden') shown() }
    document.addEventListener('visibilitychange', seen)
    return () => document.removeEventListener('visibilitychange', seen)
  },
}

// A timed read, after a wait, is not made while the page is hidden, where nobody sees what it brings: it is made once
// the page is shown again (card 1fdf43015170, seventh judge, F10). A read asked for is made hidden or not.
export class ReadInTurn {
  private out: Promise<boolean> | null = null
  // The read owed while one is out, and how to answer those who asked for it once it is made.
  private owed: { read: Promise<boolean>; made: (read: Promise<boolean>) => void } | null = null
  private failedInARow = 0
  private next: ReturnType<typeof setTimeout> | null = null
  // Lets go of waiting for the page to be shown again, while a timed read waits for it.
  private waitingToBeShown: (() => void) | null = null
  private stopped = false

  constructor(
    private readonly read: () => Promise<boolean>,
    private readonly answeredWaitMs: number | null,
    private readonly failedWaits: (failedBefore: number) => number | null = CallingAgain.atWaits(READ_AGAIN_AFTER_FAILURES_MS),
    private readonly page: PageShown = DOCUMENT_SHOWN,
  ) {}

  // Whether a read is out now.
  get isOut(): boolean {
    return this.out !== null
  }

  // The read that answers this ask: the one made now when none is out, else the one owed after it.
  asked(): Promise<boolean> {
    if (this.stopped) return Promise.resolve(false)
    if (!this.out) return this.readNow()
    if (!this.owed) {
      let made: (read: Promise<boolean>) => void = () => {}
      const read = new Promise<boolean>(answer => { made = owed => void owed.then(answer) })
      this.owed = { read, made }
    }
    return this.owed.read
  }

  // The first read made after the wait a read that answered gives, as for a page that read once as it opened: none at
  // once, and none on a hidden page until it is shown again.
  later(): void {
    if (this.stopped || this.out || this.next) return
    if (this.answeredWaitMs === null) return
    this.next = setTimeout(() => this.timedRead(), this.answeredWaitMs)
  }

  // Reads no more, as when the page that read is closed.
  stop(): void {
    this.stopped = true
    if (this.next) clearTimeout(this.next)
    this.waitingToBeShown?.()
  }

  private readNow(): Promise<boolean> {
    if (this.next) clearTimeout(this.next)
    this.next = null
    this.waitingToBeShown?.()
    this.waitingToBeShown = null
    const reading = this.read().then(answered => {
      this.ended(answered)
      return answered
    })
    this.out = reading
    return reading
  }

  // The read out ended: the owed one is made at once, in the same turn, so no ask between finds none out; with none
  // owed, the next is made after the wait the last read's answer gives.
  private ended(answered: boolean): void {
    this.out = null
    this.failedInARow = answered ? 0 : this.failedInARow + 1
    const owed = this.owed
    this.owed = null
    if (this.stopped) return void owed?.made(Promise.resolve(false))
    if (owed) return void owed.made(this.readNow())
    const wait = this.waitAfterRead()
    if (wait !== null) this.next = setTimeout(() => this.timedRead(), wait)
  }

  // The read a wait ends in: made now on a page that is shown, else once the page is shown again.
  private timedRead(): void {
    this.next = null
    if (!this.page.isHidden) return void this.asked()
    this.waitingToBeShown ??= this.page.onShown(() => void this.asked())
  }

  // How long until the next read: after a failure, the failed waits' next, past the last as long as after a read that
  // answered, or the last failed wait when nothing reads again after an answer; none after an answer with no wait.
  private waitAfterRead(): number | null {
    if (!this.failedInARow) return this.answeredWaitMs
    return this.failedWaits(this.failedInARow - 1) ?? this.answeredWaitMs ?? READ_AGAIN_AFTER_FAILURES_MS.at(-1)!
  }
}

// The base of every page's api: sends each call to the page's own server, naming the project the page is open on, and
// sends it again as the page's CallingAgain says, through a cdd server restart. What the answer means, a result or a
// failure shown, is each page's own.
export abstract class BrowserApi implements CddApi {
  protected openProject: string

  constructor(
    project: string = projectOfPage(),
    private readonly send: Send = sentWithFetch,
    private readonly pause: (ms: number) => Promise<void> = paused,
  ) {
    this.openProject = project
  }

  get project(): string {
    return this.openProject
  }

  abstract post<Result>(path: string, body?: Record<string, unknown>): Promise<Result | null>

  // The headers a page adds to every call, such as the one its server asks before it takes a change.
  protected headers(): Record<string, string> {
    return {}
  }

  // What the last send of the call met, once callingAgain sends it no more.
  protected async reached(path: string, body: Record<string, unknown>, callingAgain: CallingAgain): Promise<Reached> {
    let met = await this.reachedOnce(path, body)
    for (let sentAgain = 0; ; sentAgain += 1) {
      const wait = callingAgain.waitAfter(path, met, sentAgain)
      if (wait === null) return met
      if (wait) await this.pause(wait)
      met = await this.reachedOnce(path, body)
    }
  }

  // fetch rejects with a TypeError only when no server answered at all; any other failure is the page's own and is thrown.
  private async reachedOnce(path: string, body: Record<string, unknown>): Promise<Reached> {
    const headers = { 'Content-Type': 'application/json', ...this.headers(), ...(this.project ? { [PROJECT_HEADER]: this.project } : {}) }
    try {
      const response = await this.send(`${API_ROOT}${path}`, { method: 'POST', headers, body: JSON.stringify(body) })
      return { response, text: await response.text() }
    } catch (unanswered) {
      if (!(unanswered instanceof TypeError)) throw unanswered
      return { unanswered }
    }
  }
}
