import { PROJECT_HEADER, projectOfPage, type CddApi } from '@cdd/cdd-shared'

import { API_ROOT, RESTARTING_KINDS } from '@src/session-board/board-server-paths'

import type { BoardStore } from '../shared/board-store'

const BOARD_HEADER = 'X-CDD-Board'
const NOT_CONNECTED = 503
// A call still running after this long says so: the shared cdd server can be busy for minutes.
const SLOW_CALL_MILLISECONDS = 8_000
// How much of a body that is not JSON the failure quotes.
const SHOWN_BODY_CHARACTERS = 200
// How long a call that finds a server restarting waits before each call again, about half a minute in all, the time an
// install takes to restart the cdd server and the board's own; still restarting after that, it is said as down.
const RESTART_WAITS_MILLISECONDS = [1_000, 2_000, 4_000, 8_000, 15_000]

// The one wait every call of the page that meets a restart shares, so the page's reads call again together when it ends
// rather than each waiting on its own and piling up.
let restartWait: Promise<void> | null = null
const waitForRestart = (milliseconds: number): Promise<void> =>
  (restartWait ??= new Promise<void>(done => setTimeout(done, milliseconds)).finally(() => {
    restartWait = null
  }))

// The operations that only read, which are safe to send again when no server answered: an edit may have been taken
// before its connection was cut, so it is sent once.
const READ_OPERATIONS = ['show', 'list', 'messages', 'overview', 'folders', 'help', 'current', 'progress']
const isRead = (path: string): boolean => READ_OPERATIONS.includes(path.split('/').pop() ?? '')

// What one call met: no server answering at all, or the server's answer as text.
type Reached = { response: Response; text: string } | null

export type Send = (path: string, init?: RequestInit) => Promise<Response>

export function sendWithFetch(path: string, init?: RequestInit): Promise<Response> {
  return fetch(path, init)
}

export const BOARD_SERVER_DOWN = 'The session board server is not answering.'

// Where the page sends what failed: PageFailures shows it and tells the chat that opened the page.
export type Failures = {
  fail(failure: string, context: string): void
  serverDown(failure: string, context: string): void
  // The call made in context answered, so what failed in it has ended.
  answered(context: string): void
}


// No server answered, for a read, or the cdd server answered that it is restarting, by the kind the board's server names.
const isRestarting = (reached: Reached, path: string): boolean => {
  if (!reached) return isRead(path)
  if (reached.response.status !== NOT_CONNECTED) return false
  try {
    return RESTARTING_KINDS.includes((JSON.parse(reached.text) as { kind?: string }).kind ?? '')
  } catch {
    return false
  }
}

// Every call the page makes to its server, so a failure goes to one place, the page's failures, which show it and tell
// the chat that opened the page. A failed call answers null. The generated clients post through it.
export class BoardApi implements CddApi {
  constructor(
    private readonly store: BoardStore,
    private readonly failures: Failures,
    private readonly send: Send = sendWithFetch,
    private readonly project: string = projectOfPage(),
    // The page's waits are held open until what they wait on changes, up to half a minute, so the api they post
    // through says nothing when a call is slow.
    private readonly saysWhenSlow = true,
  ) {}

  // signal lets go of a call held open, which then answers nothing and tells no failure: the page stopped waiting on it.
  post<T>(path: string, body: unknown = {}, signal?: AbortSignal): Promise<T | null> {
    return this.call<T>(path, { method: 'POST', headers: { [BOARD_HEADER]: '1', 'Content-Type': 'application/json', ...this.projectHeader() }, body: JSON.stringify(body), signal })
  }

  private projectHeader(): Record<string, string> {
    return this.project ? { [PROJECT_HEADER]: this.project } : {}
  }

  private async call<T>(path: string, init: RequestInit): Promise<T | null> {
    const slow = !this.saysWhenSlow ? undefined : setTimeout(() => this.waitingOn(path), SLOW_CALL_MILLISECONDS)
    // A call waiting for a restart is not waiting on a busy server, so it says nothing of being slow.
    const reached = await this.reachThroughRestart(path, init, () => clearTimeout(slow)).finally(() => clearTimeout(slow))
    if (!reached) {
      this.failures.serverDown(BOARD_SERVER_DOWN, this.contextOf(path))
      return null
    }
    const { response, text } = reached
    const body = this.parsed<T & { error?: string }>(text, path)
    if (body === undefined) return null
    if (response.ok) return this.accepted(body, path)
    this.refused(response.status, body?.error ?? `The server answered ${response.status}.`, path)
    return null
  }

  // An install restarts the cdd server and the board's own, so a call that finds either restarting waits and calls again
  // quietly, and says nothing unless it is still restarting once the waits are over.
  private async reachThroughRestart(path: string, init: RequestInit, restarting: () => void): Promise<Reached> {
    for (const wait of RESTART_WAITS_MILLISECONDS) {
      const reached = await this.reach(path, init)
      if (!isRestarting(reached, path)) return reached
      restarting()
      await waitForRestart(wait)
      if (init.signal?.aborted) throw init.signal.reason
    }
    return this.reach(path, init)
  }

  // fetch rejects only when no server answered at all, which is what BOARD_SERVER_DOWN says, or when the page let go of
  // the call, which is no failure and is thrown on to the wait that let go of it.
  private async reach(path: string, init: RequestInit): Promise<Reached> {
    const response = await this.send(`${API_ROOT}${path}`, init).catch((failure: unknown) => {
      if (init.signal?.aborted) throw failure
      return null
    })
    return response ? { response, text: await response.text() } : null
  }

  // A tool that answers nothing sends an empty body, which is null; a body that is not JSON is a failure the page shows,
  // answered as undefined so the call answers null.
  private parsed<Body>(text: string, path: string): Body | null | undefined {
    if (!text) return null
    try {
      return JSON.parse(text) as Body
    } catch (failure) {
      if (!(failure instanceof SyntaxError)) throw failure
      this.failures.fail(`The server answered ${path} with something that is not JSON: ${text.slice(0, SHOWN_BODY_CHARACTERS)}`, this.contextOf(path))
      return undefined
    }
  }

  private contextOf(path: string): string {
    return this.saysWhenSlow ? `Calling ${path} from the Kanban board` : `Waiting on ${path} on the Kanban board`
  }

  private waitingOn(path: string): void {
    this.store.toast(`Still waiting on ${path.slice(1)}: the cdd server is busy, so it can take a while.`)
  }

  // A route that reaches cdd answered, so cdd is back, and what failed in this call before has ended.
  private accepted<T>(body: T, path: string): T {
    if (this.store.state.serverFailure) this.store.change({ serverFailure: null })
    this.failures.answered(this.contextOf(path))
    return body
  }

  private refused(status: number, error: string, path: string): void {
    if (status === NOT_CONNECTED) this.failures.serverDown(error, this.contextOf(path))
    else this.failures.fail(error, this.contextOf(path))
  }
}
