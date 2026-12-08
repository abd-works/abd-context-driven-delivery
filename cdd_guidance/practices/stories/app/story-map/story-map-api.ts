import { PROJECT_HEADER, projectOfPage, type CddApi } from '@cdd/cdd-shared'

// Where the board's server answers the page's calls; the page is served beside it, under STORY_MAP_PAGE.
const STORY_MAP_API = '/api'
// The board's server refuses a changing call without this header, so a page on another site cannot post to it.
const BOARD_HEADER = 'X-CDD-Board'
const NOT_CONNECTED = 503
// How much of a body that is not JSON the failure quotes.
const SHOWN_BODY_CHARACTERS = 200
export const SERVER_DOWN = 'The cdd server is not answering, so nothing was saved. Start it again with /cdd-restart in a chat, or open the Kanban from the chat bar, then try again.'

// The failures the cdd server answers a call with while a repin or an install restarts it: refused before it started
// (ServerStopping in restart_gate.py) or cut off before it finished, keeping nothing (ToolCallStopped in tool_calls.py).
// Neither call ran, so the page calls it again once the server is back.
const RESTARTING = ['ServerStopping', 'ToolCallStopped']
const isRestarting = (refusal: string): boolean => RESTARTING.some(kind => refusal.includes(kind))
// Whether a call was refused only because the cdd server was away, down or restarting: the page repeats what failed so
// once the server answers again.
export const isServerAway = (refusal: string): boolean => isRestarting(refusal) || refusal === SERVER_DOWN
// How long the page waits before calling again a call refused while the server restarts.
export const CALL_AGAIN_MS = 5_000
// How long a restart for a repin or an install takes at most; an edit still refused after it shows its refusal.
export const RESTART_MS = 120_000

// Which refused calls an api calls again, and for how long. Every api calls again a call the cdd server refused while
// it restarts, for as long as a restart takes; the api that tells the chat of a failure also calls again a call no
// server answered, and goes on until the chat has it, since a failure the chat never hears is never fixed.
export class CallingAgain {
  constructor(
    private readonly forMs: number,
    private readonly whileUnreachable: boolean,
  ) {}

  isCalledAgain(refusal: string, waitedMs: number): boolean {
    if (waitedMs >= this.forMs) return false
    return isRestarting(refusal) || (this.whileUnreachable && refusal === SERVER_DOWN)
  }
}

export const CALLED_AGAIN_FOR_A_RESTART = new CallingAgain(RESTART_MS, false)
// A read of the story map changes nothing, so one no server answered, as while app.open or cdd.restart starts the
// board's server again, is called again for as long as a restart takes. An edit is not: it may have reached the server
// before it stopped, and saving it twice could make it twice.
const CALLED_AGAIN_WHILE_UNREACHABLE = new CallingAgain(RESTART_MS, true)
const READS = ['/story-map/open-in-session', '/story-map/show']
export const CALLED_AGAIN_UNTIL_DELIVERED = new CallingAgain(Number.POSITIVE_INFINITY, true)

const waitToCallAgain = (): Promise<void> => new Promise(resolve => setTimeout(resolve, CALL_AGAIN_MS))

// A call the server answered with a failure, said as the page shows it.
class Refusal {
  constructor(readonly message: string) {}
}

// The failure Python names an edit refused only because another edit changed the story map's file since the page showed
// it (StoryMapChangedSinceShown in opened_story_map.py).
const CHANGED_SINCE_SHOWN = 'StoryMapChangedSinceShown'

// An edit refused only because another edit changed the story map's file since the page showed it. An edit names its
// nodes by path, so the page shows the map again and repeats it; the page shows this failure only when that is
// refused too.
export class ChangedSinceShown extends Error {
  constructor(message: string, readonly context: string) {
    super(message)
  }
}

// The failure Python names an edit refused because the story map's file changed outside the knowledge graph, as by
// hand (StoryMapChangedOutside in opened_story_map.py): the person chooses to keep that change or overwrite it.
const CHANGED_OUTSIDE = 'StoryMapChangedOutside'

// An edit refused because the story map's file changed outside the knowledge graph since it was read, as by hand. The
// page asks the person to keep that change or overwrite it with the map as shown, then makes the edit again.
export class ChangedOutside extends Error {}

export type Send = (path: string, init: RequestInit) => Promise<Response>
// What the page does with a failure: StoryMapFailures.fail shows it and sends it to the chat that opened the page.
export type Fail = (failure: string, context: string) => void

// Every call the Story UI makes to the board's server, which reaches the cdd server. A failed call shows the person
// what failed and how to fix it, through the page's fail, and answers null, so the page keeps showing the story map as
// Python last sent it rather than an edit that was never saved. One board server serves every repository,
// so each call names the repository the page's ?project= link names, as the board's own page does.
export class StoryMapApi implements CddApi {
  constructor(
    private readonly failed: Fail,
    private readonly send: Send = (path, init) => fetch(path, init),
    private readonly project: string = projectOfPage(),
    private readonly callingAgain: CallingAgain = CALLED_AGAIN_FOR_A_RESTART,
  ) {}

  // A call refused while the server restarts is called again once it is back, as callingAgain says, before its
  // refusal is shown.
  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    let waitedMs = 0
    const callingAgain = READS.includes(path) && this.callingAgain === CALLED_AGAIN_FOR_A_RESTART ? CALLED_AGAIN_WHILE_UNREACHABLE : this.callingAgain
    let answer = await this.answerOnce<Result>(path, body)
    while (answer instanceof Refusal && callingAgain.isCalledAgain(answer.message, waitedMs)) {
      await waitToCallAgain()
      waitedMs += CALL_AGAIN_MS
      answer = await this.answerOnce<Result>(path, body)
    }
    return answer instanceof Refusal ? this.refused(answer.message, path, body) : answer
  }

  private async answerOnce<Result>(path: string, body: Record<string, unknown>): Promise<Result | null | Refusal> {
    const headers = { [BOARD_HEADER]: 'story-ui', 'Content-Type': 'application/json', ...(this.project ? { [PROJECT_HEADER]: this.project } : {}) }
    const init = { method: 'POST', headers, body: JSON.stringify(body) }
    // fetch rejects only when no server answered at all, which is what SERVER_DOWN says and how to fix it.
    const response = await this.send(`${STORY_MAP_API}${path}`, init).catch(() => null)
    if (!response) return new Refusal(SERVER_DOWN)
    const text = await response.text()
    const answer = this.parsed<Result & { error?: string }>(text, path)
    if (answer instanceof Refusal || response.ok) return answer
    return new Refusal(response.status === NOT_CONNECTED ? SERVER_DOWN : answer?.error ?? `The server answered ${response.status} to ${path}.`)
  }

  // A tool that answers nothing sends an empty body, which is null; a body that is not JSON is a failure the page shows.
  private parsed<Body>(text: string, path: string): Body | null | Refusal {
    if (!text) return null
    try {
      return JSON.parse(text) as Body
    } catch (failure) {
      if (!(failure instanceof SyntaxError)) throw failure
      return new Refusal(`The server answered ${path} with something that is not JSON: ${text.slice(0, SHOWN_BODY_CHARACTERS)}`)
    }
  }

  // The chat told of a refused call is told the call itself, its path and what it sent, so it can fix the cause and
  // make the same call again, which saves the edit the person made.
  // An edit refused only because the file changed since it was shown is thrown to the edit, which shows the map again
  // and repeats it, instead of being shown; one refused because the file changed outside the knowledge graph is thrown
  // to the edit too, which asks the person what the file keeps.
  private refused(message: string, path: string, body: Record<string, unknown> = {}): null {
    const context = `Calling ${path} with ${JSON.stringify(body)} from the Story UI. The edit was not saved: fix the cause, then make this call again so the person's edit is saved.`
    if (message.includes(CHANGED_SINCE_SHOWN)) throw new ChangedSinceShown(message, context)
    if (message.includes(CHANGED_OUTSIDE)) throw new ChangedOutside(message)
    this.failed(message, context)
    return null
  }
}
