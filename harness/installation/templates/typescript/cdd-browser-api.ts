import { HELD_ROUTES, REPEATABLE_ROUTES } from './cdd-repeatable-routes'
import { PROJECT_HEADER, projectOfPage, type CddApi, type CddProgress } from './cdd-shared'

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

// The status a page's server answers a call with that the cdd server's restart failed: cut off, refused as it stopped,
// or never answered, as the page servers answer it (the Graph app's server.ts, the board's http-exception.ts).
const SERVER_AWAY = 503
// The kind a page's server answers a call with that found no cdd server to answer it, or whose cdd server stopped
// answering it; and the kind of a read no server answered at all, not even the page's own.
export const CDD_NOT_CONNECTED = 'CddNotConnected'
export const READ_NOT_ANSWERED = 'NotAnswering'
const CUT_OFF_KINDS = [...RESTARTING_KINDS, CDD_NOT_CONNECTED]

// The paths of a call to route, whatever node or session its :names name.
export const routePattern = (route: string): RegExp => new RegExp(`^${route.replace(/:[^/]+/g, '[^/]+')}$`)

// Whether a call to path is a read, which changes nothing and can be made again with the same outcome: the route of a
// tool the cdd server marks @idempotent, as the install writes them (cdd-repeatable-routes.ts), whatever node or
// session its path names.
const READ_ROUTES = REPEATABLE_ROUTES.map(routePattern)
export const isReadRoute = (path: string): boolean => READ_ROUTES.some(read => read.test(path))

// A read the cdd server's restart failed: it cut the read off (ToolCallStopped), refused it as it stopped
// (ServerStopping), or no server answered it (CddNotConnected, NotAnswering). Nothing it reads failed, and nothing was
// lost, since a read keeps nothing: the same read made again once the server is back brings it, so a page makes it again
// after its waits and tells it only once they are used up, and never as an edit not saved.
export class ReadFailed extends Error {
  constructor(readonly kind: string, message: string) {
    super(message)
    this.name = 'ReadFailed'
  }
}

// The failure a page's server sends as its answer's JSON body; none in a body of another type, such as a proxy's page.
const failureSaid = ({ response, text }: { response: Response; text: string }): { error?: string; kind?: string } => {
  if (!(response.headers.get('content-type') ?? '').includes('json')) return {}
  const said = JSON.parse(text) as unknown
  return said && typeof said === 'object' ? (said as { error?: string; kind?: string }) : {}
}

export type Send = (path: string, init: RequestInit) => Promise<Response>
const sentWithFetch: Send = (path, init) => fetch(path, init)
const paused = (ms: number): Promise<void> => new Promise(resume => setTimeout(resume, ms))

// Whether a call to path is held open until there is news: the route of a tool the cdd server marks @waits_for_news, as
// the install writes them (cdd-repeatable-routes.ts), whatever node or session its path names.
const HELD = HELD_ROUTES.map(routePattern)
export const isHeldRoute = (path: string): boolean => HELD.some(held => held.test(path))

// Where a page's own server takes the socket its held calls go on.
export const HELD_CALLS_PATH = `${API_ROOT}/held-calls`

// The socket a page holds its calls that wait for news on, as the browser's WebSocket is one.
export interface HeldCallsSocket {
  onopen: (() => void) | null
  onmessage: ((event: { data: unknown }) => void) | null
  onclose: (() => void) | null
  send(text: string): void
  close(): void
}

// What a page's server answers a call held on the socket, and what the page sends it: a call, or that it let one go.
export type HeldCallAnswered = { id: number; status: number; headers: Record<string, string>; text: string }
export type HeldCallSent = { id: number; path: string; headers: Record<string, string>; body: string }
export type HeldCallLetGo = { id: number; letGo: true }

// A socket to the server the page was served from.
export const socketOfPage = (): HeldCallsSocket =>
  new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}${HELD_CALLS_PATH}`) as unknown as HeldCallsSocket

// The statuses an answer carries no body with, which a Response refuses to be made with one.
const NO_BODY_STATUSES = [101, 103, 204, 205, 304]

type HeldCallWaiting = { answered: (answer: HeldCallAnswered) => void; lost: (cause: TypeError) => void }

// How a page sends its calls: each call of a @waits_for_news tool on one socket of the page's own, every other call
// fetched. A browser keeps six connections to one server, for every tab of it together, and a held call keeps one for
// its whole wait, so three tabs each holding two took all six and every other call waited in the browser for one to
// end (card cde6a821b69f: a graph_nodes_shown of 38 ms on the server took 5.2 s). A socket takes none of the six. The
// socket is opened at the first held call and again after it closes; a call held when it closes fails as one no server
// answered, which the page's api sends again as it does any read no server answered.
export class HeldCallsChannel {
  #socket: Promise<HeldCallsSocket> | null = null
  readonly #waiting = new Map<number, HeldCallWaiting>()
  #lastId = 0

  constructor(
    private readonly opened: () => HeldCallsSocket = socketOfPage,
    private readonly fetched: Send = sentWithFetch,
  ) {}

  readonly send: Send = (path, init) => (isHeldRoute(path.slice(API_ROOT.length)) ? this.#held(path, init) : this.fetched(path, init))

  async #held(path: string, init: RequestInit): Promise<Response> {
    const signal = init.signal ?? undefined
    const socket = await this.#open()
    if (signal?.aborted) throw signal.reason
    const id = (this.#lastId += 1)
    return new Promise<Response>((resolve, reject) => {
      const letGo = (): void => {
        this.#waiting.delete(id)
        socket.send(JSON.stringify({ id, letGo: true } satisfies HeldCallLetGo))
        reject(signal?.reason)
      }
      signal?.addEventListener('abort', letGo, { once: true })
      this.#waiting.set(id, {
        answered: answer => {
          signal?.removeEventListener('abort', letGo)
          resolve(new Response(NO_BODY_STATUSES.includes(answer.status) ? null : answer.text, { status: answer.status, headers: answer.headers }))
        },
        lost: cause => {
          signal?.removeEventListener('abort', letGo)
          reject(cause)
        },
      })
      socket.send(JSON.stringify({ id, path, headers: (init.headers ?? {}) as Record<string, string>, body: String(init.body ?? '{}') } satisfies HeldCallSent))
    })
  }

  // The socket open now, opened when none is; it fails as no server answering when it closes before it opens.
  #open(): Promise<HeldCallsSocket> {
    this.#socket ??= new Promise<HeldCallsSocket>((resolve, reject) => {
      const socket = this.opened()
      socket.onopen = () => resolve(socket)
      socket.onmessage = event => this.#answered(String(event.data))
      socket.onclose = () => {
        const lost = new TypeError(`The socket of held calls to ${HELD_CALLS_PATH} closed`)
        this.#socket = null
        reject(lost)
        this.#lostAll(lost)
      }
    })
    return this.#socket
  }

  #answered(text: string): void {
    const answer = JSON.parse(text) as HeldCallAnswered
    const waiting = this.#waiting.get(answer.id)
    this.#waiting.delete(answer.id)
    waiting?.answered(answer)
  }

  #lostAll(cause: TypeError): void {
    const waiting = [...this.#waiting.values()]
    this.#waiting.clear()
    for (const each of waiting) each.lost(cause)
  }
}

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
    // The wait after a read that answered, none to read again only when asked; or what gives it as each read ends.
    private readonly answeredWait: number | null | (() => number | null),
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
    const wait = this.answeredWaitMs
    if (wait === null) return
    this.next = setTimeout(() => this.timedRead(), wait)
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
  // owed, the next is made after the wait the last read's answer gives, and with a wait of none, as a call held open
  // holds the next, at once on a page that is shown, with no timer between.
  private ended(answered: boolean): void {
    this.out = null
    this.failedInARow = answered ? 0 : this.failedInARow + 1
    const owed = this.owed
    this.owed = null
    if (this.stopped) return void owed?.made(Promise.resolve(false))
    if (owed) return void owed.made(this.readNow())
    const wait = this.waitAfterRead()
    if (wait === 0) this.timedRead()
    else if (wait !== null) this.next = setTimeout(() => this.timedRead(), wait)
  }

  // The read a wait ends in: made now on a page that is shown, else once the page is shown again.
  private timedRead(): void {
    this.next = null
    if (!this.page.isHidden) return void this.asked()
    this.waitingToBeShown ??= this.page.onShown(() => void this.asked())
  }

  // The wait after a read that answered, as it stands now.
  private get answeredWaitMs(): number | null {
    return typeof this.answeredWait === 'function' ? this.answeredWait() : this.answeredWait
  }

  // How long until the next read: after a failure, the failed waits' next, and past the last the longer of the last
  // failed wait and the wait after a read that answered, so a server that is down is never asked more often than that;
  // none after an answer with no wait.
  private waitAfterRead(): number | null {
    if (!this.failedInARow) return this.answeredWaitMs
    const last = READ_AGAIN_AFTER_FAILURES_MS.at(-1)!
    return this.failedWaits(this.failedInARow - 1) ?? Math.max(this.answeredWaitMs ?? last, last)
  }
}

// What a page does with the call it holds open: says each failure, and says once that the server answered the call with
// nothing, as a server with no such tool does, since the page then waits on it no more.
export interface HeldCallTold {
  failed(cause: unknown): void
  missing(): void
}

// When a page holds its next call: the waits after calls that failed, each longer; the wait after one that answered,
// none to hold the next at once; and the page whose being hidden holds no call until it is shown again.
export interface HeldCallWaits {
  failedWaits?: (failedBefore: number) => number | null
  answeredWait?: () => number
  page?: PageShown
}

// One call a page holds open on what it waits on, such as the session's comments (file-comments.show_after) or the
// session's graph (session.graph_changes_after): the server answers it as soon as what it waits on changes, and the next
// is held while the page still wants it, at once or after the wait an answer gives, never on a timer. A call that failed
// is said and held again after waits that grow (ReadInTurn), and none is held on a hidden page until it is shown again.
// A call answered with nothing is said once and held no more, so the page neither asks again at once over and over nor
// stops waiting without saying so. call is given the signal that lets go of it, which its api closes the call by and its
// generated client keeps nothing answered after; it resolves to what it read, null when it read nothing, and throws when
// it failed. A call let go of, because the page stopped or asked again, is told nothing, whatever it answers or however
// it fails, and starts nothing.
export class HeldCall {
  readonly #calls: ReadInTurn
  readonly #answeredWait: () => number
  #isMissing = false
  // What lets go of the call held now; none while none is held.
  #letGo: AbortController | null = null

  constructor(
    private readonly call: (signal: AbortSignal) => Promise<unknown>,
    private readonly isWanted: () => boolean,
    private readonly told: HeldCallTold,
    { failedWaits, answeredWait = () => 0, page = DOCUMENT_SHOWN }: HeldCallWaits = {},
  ) {
    this.#answeredWait = answeredWait
    this.#calls = new ReadInTurn(() => this.#held(), () => (this.#isHeld ? this.#answeredWait() : null), failedWaits, page)
  }

  // Holds the call when the page wants it and none is held; the server's answer holds the next.
  hold(): void {
    if (this.#isHeld && !this.#calls.isOut) void this.#calls.asked()
  }

  // Lets go of the call held now and holds the next at once, as when what the call carries has changed; holds one
  // when none is held.
  askAgain(): void {
    if (!this.#isHeld) return
    this.#letGo?.abort()
    void this.#calls.asked()
  }

  // Holds no more, as when nothing on the page waits any longer, and lets go of the call held now.
  stop(): void {
    this.#calls.stop()
    this.#letGo?.abort()
  }

  get #isHeld(): boolean {
    return !this.#isMissing && this.isWanted()
  }

  // The call held, ended as soon as it is let go of, whether or not its api closes it then.
  async #held(): Promise<boolean> {
    const letGo = (this.#letGo = new AbortController())
    const { signal } = letGo
    const lettingGo = new Promise<typeof LET_GO>(resolve => signal.addEventListener('abort', () => resolve(LET_GO), { once: true }))
    const answer = this.call(signal)
    answer.catch(() => undefined)
    try {
      const read = await Promise.race([answer, lettingGo])
      if (signal.aborted) return true
      if (read === null) {
        this.#isMissing = true
        this.told.missing()
      }
      return true
    } catch (cause) {
      if (signal.aborted) return true
      this.told.failed(cause)
      return false
    } finally {
      if (this.#letGo === letGo) this.#letGo = null
    }
  }
}

// What a held call that was let go of ends with.
const LET_GO = Symbol('let go')

// How long reads of the cdd server's progress must keep failing before a page reports it: one read the server did not
// answer in time says nothing, and the next read works.
export const PROGRESS_FAILING_REPORT_MS = 10_000

// What a page does with the cdd server's progress while it follows it: every answer, for a view that shows each call
// still running; the log of the newest steps, each kept once in the order told; each read that failed; each read that
// failed once reads have failed for PROGRESS_FAILING_REPORT_MS, which the page reports; and whether what it follows is
// still under way, the reads stopping once it is not.
export interface ProgressTold {
  steps?: (steps: CddProgress[]) => void
  newest?: (log: string[]) => void
  failed?: (cause: unknown) => void
  failingLong?: (cause: unknown) => void
  isUnderWay?: () => boolean
}

// What one view that follows the cdd server's progress hears from the page's one read of it: how often it wants it
// read, whether it still wants it, each answer and each failure.
interface ProgressHeard {
  readonly every: number
  isWanted(): boolean
  answered(steps: CddProgress[]): void
  failed(cause: unknown): void
}

// The one read of the cdd server's progress (/cdd/progress) a page makes through api, whatever number of views follow
// it: asked in turn (ReadInTurn), as often as the view that wants it most often asks, after longer waits while the server
// does not answer, and not on a timer while the page is hidden; each answer and each failure told to every view that
// still wants it, and no read made once none does.
class ProgressFollowed {
  readonly #heard = new Set<ProgressHeard>()
  #reads: ReadInTurn | null = null

  constructor(
    private readonly api: CddApi,
    private readonly page: PageShown,
  ) {}

  // Tells heard every read from now on, read now when no read is under way, or, with later, first after the wait; the
  // answer lets go of it.
  join(heard: ProgressHeard, later: boolean): () => void {
    this.#heard.add(heard)
    if (!this.#reads) {
      this.#reads = new ReadInTurn(() => this.#read(), () => this.#every, undefined, this.page)
      if (later) this.#reads.later()
      else void this.#reads.asked()
    }
    return () => this.#leave(heard)
  }

  #leave(heard: ProgressHeard): void {
    this.#heard.delete(heard)
    if (this.#heard.size) return
    this.#reads?.stop()
    this.#reads = null
  }

  get #every(): number | null {
    return this.#heard.size ? Math.min(...[...this.#heard].map(heard => heard.every)) : null
  }

  async #read(): Promise<boolean> {
    for (const heard of [...this.#heard]) if (!heard.isWanted()) this.#leave(heard)
    if (!this.#heard.size) return true
    try {
      const steps = (await this.api.post<CddProgress[]>('/cdd/progress', {})) ?? []
      for (const heard of [...this.#heard]) heard.answered(steps)
      return true
    } catch (cause) {
      for (const heard of [...this.#heard]) heard.failed(cause)
      return false
    }
  }
}

// The one read of the progress each api makes, shared by every view of its page.
const PROGRESS_FOLLOWED = new WeakMap<CddApi, ProgressFollowed>()

function progressFollowedThrough(api: CddApi, page: PageShown): ProgressFollowed {
  let followed = PROGRESS_FOLLOWED.get(api)
  if (!followed) PROGRESS_FOLLOWED.set(api, (followed = new ProgressFollowed(api, page)))
  return followed
}

// One view's following of the cdd server's progress, for the progress view, a tree's whole read, the Knowledge Graph's
// load, the right panel's report and the Story UI's wait band alike: it joins the page's one read of it (ProgressFollowed),
// so views showing at once are served by one read, wanting it every so often while the server answers; it keeps its own
// log of the newest steps since it started, tells its own failures, and stops once what it follows is no longer under way.
export class ServerProgress {
  #log: string[] = []
  #failingSince: number | null = null
  #isStopped = false
  #leave: (() => void) | null = null

  constructor(
    private readonly api: CddApi,
    private readonly told: ProgressTold,
    private readonly every: number,
    private readonly page: PageShown = DOCUMENT_SHOWN,
    private readonly now: () => number = Date.now,
  ) {}

  // The newest steps told since the following started, each once.
  get log(): string[] {
    return this.#log
  }

  // Reads now, unless the page reads it already, then in turn.
  start(): void {
    this.#join(false)
  }

  // Reads first after the wait, as a view that shows progress only once a call has run a while.
  later(): void {
    this.#join(true)
  }

  // Hears no more, and tells nothing of a read still out.
  stop(): void {
    this.#isStopped = true
    this.#leave?.()
    this.#leave = null
  }

  #join(later: boolean): void {
    if (this.#leave || this.#isStopped) return
    this.#leave = progressFollowedThrough(this.api, this.page).join({
      every: this.every,
      isWanted: () => this.#isWanted,
      answered: steps => this.#answered(steps),
      failed: cause => this.#failed(cause),
    }, later)
  }

  get #isWanted(): boolean {
    if (this.#isStopped) return false
    if (!this.told.isUnderWay || this.told.isUnderWay()) return true
    this.stop()
    return false
  }

  #answered(steps: CddProgress[]): void {
    this.#failingSince = null
    if (!this.#isWanted) return
    this.told.steps?.(steps)
    const newest = steps.at(-1)?.message
    if (!newest || this.#log.at(-1) === newest) return
    this.#log = [...this.#log, newest]
    this.told.newest?.(this.#log)
  }

  #failed(cause: unknown): void {
    if (this.#isStopped) return
    this.#failingSince ??= this.now()
    this.told.failed?.(cause)
    if (this.now() - this.#failingSince >= PROGRESS_FAILING_REPORT_MS) this.told.failingLong?.(cause)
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

  // signal lets go of a call held open: it is closed, and fails with the signal's reason, whatever it answered.
  abstract post<Result>(path: string, body?: Record<string, unknown>, signal?: AbortSignal): Promise<Result | null>

  // The headers a page adds to every call, such as the one its server asks before it takes a change.
  protected headers(): Record<string, string> {
    return {}
  }

  // Whether a call to path is a read, made again once a restart is over: a route of an @idempotent tool. A page whose
  // own server answers reads of its own, with no tool behind them, names those too.
  protected isRead(path: string): boolean {
    return isReadRoute(path)
  }

  // The failure a read to path met, once it is sent no more, when the cdd server's restart is all that failed it: no
  // server answered it, or its page's server answered it 503 as cut off, refused as the server stopped, or with no cdd
  // server, naming that kind or, from a page server that names no kind, its words naming it. None for an edit, which may
  // have been saved before the server stopped, and for a read that failed for a reason of its own.
  protected readFailedOf(path: string, met: Reached): ReadFailed | null {
    if (!this.isRead(path)) return null
    if (isUnanswered(met)) return new ReadFailed(READ_NOT_ANSWERED, `No server answered ${path}: ${met.unanswered.message}`)
    if (met.response.status !== SERVER_AWAY) return null
    const said = failureSaid(met)
    const kind = said.kind ?? RESTARTING_KINDS.find(restarting => said.error?.includes(restarting)) ?? CDD_NOT_CONNECTED
    return CUT_OFF_KINDS.includes(kind) ? new ReadFailed(kind, said.error ?? `${path} was answered ${SERVER_AWAY}: the cdd server is restarting`) : null
  }

  // What the last send of the call met, once callingAgain sends it no more. Once signal lets go of the call it is
  // closed and sent no more, and fails with the signal's reason, even when its answer came as it was let go of.
  protected async reached(path: string, body: Record<string, unknown>, callingAgain: CallingAgain, signal?: AbortSignal): Promise<Reached> {
    let met = await this.reachedOnce(path, body, signal)
    for (let sentAgain = 0; ; sentAgain += 1) {
      const wait = callingAgain.waitAfter(path, met, sentAgain)
      if (wait === null) return met
      if (wait) await this.pause(wait)
      if (signal?.aborted) throw signal.reason
      met = await this.reachedOnce(path, body, signal)
    }
  }

  // fetch rejects with a TypeError only when no server answered at all; any other failure is the page's own and is thrown,
  // as is a call let go of.
  private async reachedOnce(path: string, body: Record<string, unknown>, signal?: AbortSignal): Promise<Reached> {
    const headers = { 'Content-Type': 'application/json', ...this.headers(), ...(this.project ? { [PROJECT_HEADER]: this.project } : {}) }
    try {
      const response = await this.send(`${API_ROOT}${path}`, { method: 'POST', headers, body: JSON.stringify(body), signal })
      const text = await response.text()
      if (signal?.aborted) throw signal.reason
      return { response, text }
    } catch (unanswered) {
      if (signal?.aborted) throw signal.reason
      if (!(unanswered instanceof TypeError)) throw unanswered
      return { unanswered }
    }
  }
}
