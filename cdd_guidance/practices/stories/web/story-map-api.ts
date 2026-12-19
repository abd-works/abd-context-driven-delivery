import { BrowserApi, CallingAgain, isUnanswered, namesARestart, routePattern, type Reached, type Send } from '@cdd/cdd-browser-api'
import { projectOfPage } from '@cdd/cdd-shared'
import { storyMapPaths } from '@practices/stories/web/generated/model/story-map'

export type { Send }
// What the page does with a failure: StoryMapFailures.fail hands it to the error icon of the guidance page framing it.
export type Fail = (failure: string, context: string) => void

// The board's server refuses a changing call without this header, so a page on another site cannot post to it.
const BOARD_HEADER = 'X-CDD-Board'
const NOT_CONNECTED = 503
// How much of a body that is not JSON the failure quotes.
const SHOWN_BODY_CHARACTERS = 200
export const SERVER_DOWN = 'The cdd server is not answering, so nothing was saved. Start it again with /cdd-restart in a chat, or open the Kanban from the chat bar, then try again.'

// Whether a call was refused only because the cdd server was away, down or restarting: the page repeats what failed so
// once the server answers again.
export const isServerAway = (refusal: string): boolean => namesARestart(refusal) || refusal === SERVER_DOWN
// How long the page waits before calling again a call refused while the server restarts.
export const CALL_AGAIN_MS = 5_000
// How long a restart for a repin or an install takes at most; an edit still refused after it shows its refusal.
export const RESTART_MS = 120_000

// The read of the map of the session open in the project, the only call the cdd server can answer that the map is
// catching up (StoryMap.open_in_session through ShownMaps), and the one read sent again while no server answers: a map
// read by its file (/story-map/<file>/show) shows a server that is down at once, and the page's own reading reads it again
// after growing waits, so calling it again here too would hold the failure back for as long as a restart takes.
const SESSION_MAP_READ = storyMapPaths.openInSession
const MAP_READ_BY_FILE = routePattern(storyMapPaths.show)
// The page's own two reads of the story map, which its ReadInTurn read makes again by itself: the map of the session
// open in the project, and a map read by its file; each named by the generated operation it calls, never by a path
// written here.
const isMapRead = (path: string): boolean => path === SESSION_MAP_READ || MAP_READ_BY_FILE.test(path)
// What the cdd server answers a read of the session's map with once its graph's nodes changed and other calls held the
// graph for the whole of the longest wait (StoryMapCatchingUp in shown_maps.py): no map, since the one from before
// those edits is wrong, and no failure either, since nothing failed. The board's server answers it 503 with this kind
// (http-exception.ts), and the server's words follow the kind in its text.
const CATCHING_UP = 'StoryMapCatchingUp'
// What the cdd server refuses a read of the session's map with when the session has no story map where it writes one
// (SessionHasNoStoryMap in story_map.py): nothing failed and nothing will change by reading again, so the page says the
// session has no story map and how to make one, and reads no more. Every server passes the tool's words on.
const NO_STORY_MAP = 'SessionHasNoStoryMap'
const wordsAfterKind = (said: string, kind: string = CATCHING_UP): string => said.slice(said.indexOf(`${kind}: `) + kind.length + 2)
const namesNoStoryMap = (said: string): boolean => said.includes(`${NO_STORY_MAP}: `)

// A call the server answered with a failure, said as the page shows it, and its kind when the server names one.
class Refusal {
  constructor(readonly message: string, readonly kind: string = '') {}
}

// A tool that answers nothing sends an empty body, which is null; a body that is not JSON is a failure the page shows.
const parsed = <Body>(text: string, path: string): Body | null | Refusal => {
  if (!text) return null
  try {
    return JSON.parse(text) as Body
  } catch (failure) {
    if (!(failure instanceof SyntaxError)) throw failure
    return new Refusal(`The server answered ${path} with something that is not JSON: ${text.slice(0, SHOWN_BODY_CHARACTERS)}`)
  }
}

// What one send of a call answers the page: what the server sent, or why it was refused. No answer at all is what
// SERVER_DOWN says and how to fix it.
const answerOf = <Result>(path: string, met: Reached): Result | null | Refusal => {
  if (isUnanswered(met)) return new Refusal(SERVER_DOWN)
  const answer = parsed<Result & { error?: string; kind?: string }>(met.text, path)
  if (answer instanceof Refusal || met.response.ok) return answer
  if (answer?.kind === CATCHING_UP) return new Refusal(answer.error ?? '', CATCHING_UP)
  return new Refusal(met.response.status === NOT_CONNECTED ? SERVER_DOWN : answer?.error ?? `The server answered ${met.response.status} to ${path}.`)
}

// A call refused as restarting, or, where the page says so, one no server answered: every call is sent again while the
// cdd server restarts, since a call it refused or cut off kept nothing.
const refusedAway = (whileUnreachable: (path: string) => boolean) => (path: string, met: Reached): boolean => {
  const answer = answerOf(path, met)
  return answer instanceof Refusal && (namesARestart(answer.message) || (whileUnreachable(path) && answer.message === SERVER_DOWN))
}

// Every Story UI call is sent again every CALL_AGAIN_MS for as long as a restart takes. A read of the session's map changes
// nothing, so one no server answered, as while app.open or cdd.restart starts the board's server again, is sent again too.
// An edit is not: it may have reached the server before it stopped, and saving it twice could make it twice.
export const CALLED_AGAIN_FOR_A_RESTART = new CallingAgain(refusedAway(path => path === SESSION_MAP_READ), CallingAgain.every(CALL_AGAIN_MS, RESTART_MS))

// Every call the Story UI makes to the board's server, which reaches the cdd server. A failed call shows the person
// what failed and how to fix it, through the page's fail, and answers null, so the page keeps showing the story map as
// Python last sent it rather than an edit that was never saved. One board server serves every repository,
// so each call names the repository the page's ?project= link names, as the board's own page does.
export class StoryMapApi extends BrowserApi {
  constructor(
    private readonly failed: Fail,
    send?: Send,
    project: string = projectOfPage(),
    private readonly callingAgain: CallingAgain = CALLED_AGAIN_FOR_A_RESTART,
  ) {
    super(project, send)
  }

  // What the last read of the map said while the map catches up with edits, in the server's words; null once a read
  // brings the map.
  catchingUp: string | null = null

  // What the last read of the session's map said when the session has no story map, in the server's words; null once a
  // read brings the map. The page's reading reads no more while it says so (useRootReading).
  notThere: string | null = null

  // What the server said when it last refused a call, as the page shows it: the reason an edit the Story UI drew was
  // not saved (StoryMapClient.edited).
  refusal: string | null = null

  // A read is a route the cdd server marks as one (the base's), or one of the page's own reads of the map.
  protected isRead(path: string): boolean {
    return isMapRead(path) || super.isRead(path)
  }

  protected headers(): Record<string, string> {
    return { [BOARD_HEADER]: 'story-ui' }
  }

  // A call refused while the server restarts is called again once it is back, as callingAgain says, before its
  // refusal is shown. A read the restart failed, once sent no more, is thrown as the base's ReadFailed, which says no
  // edit was lost, except the page's own reads of the map, which read again by themselves. A read answered that the map
  // is catching up answers no map, and says so in catchingUp.
  async post<Result>(path: string, body: Record<string, unknown> = {}, signal?: AbortSignal): Promise<Result | null> {
    const met = await this.reached(path, body, this.callingAgain, signal)
    const readFailed = isMapRead(path) ? null : this.readFailedOf(path, met)
    if (readFailed) throw readFailed
    const answer = answerOf<Result>(path, met)
    if (!(answer instanceof Refusal)) {
      if (path === SESSION_MAP_READ) [this.catchingUp, this.notThere] = [null, null]
      return answer
    }
    const catchingUp = answer.kind === CATCHING_UP
    const noMap = path === SESSION_MAP_READ && namesNoStoryMap(answer.message)
    if (path === SESSION_MAP_READ) {
      this.catchingUp = catchingUp ? wordsAfterKind(answer.message) : null
      this.notThere = noMap ? wordsAfterKind(answer.message, NO_STORY_MAP) : null
    }
    return catchingUp || noMap ? null : this.refused(answer.message, path, body)
  }

  // The chat told of a refused call is told the call itself, its path and what it sent, so it can fix the cause. A
  // refused edit is the person's edit not saved, made again once the cause is fixed; a refused read saved nothing and
  // lost nothing, since the page reads the map again by itself.
  private refused(message: string, path: string, body: Record<string, unknown> = {}): null {
    this.refusal = message
    const outcome = this.isRead(path)
      ? 'The story map could not be read; the page reads it again by itself. Fix the cause so the next read brings the map.'
      : "The edit was not saved: fix the cause, then make this call again so the person's edit is saved."
    this.failed(message, `Calling ${path} with ${JSON.stringify(body)} from the Story UI. ${outcome}`)
    return null
  }
}
