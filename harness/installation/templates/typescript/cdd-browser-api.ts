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
