import { PROJECT_HEADER, projectOfPage, type CddApi } from '@cdd/cdd-shared'

// Where the board's server answers the page's calls; the page is served beside it, under STORY_MAP_PAGE.
const STORY_MAP_API = '/api'
// The board's server refuses a changing call without this header, so a page on another site cannot post to it.
const BOARD_HEADER = 'X-CDD-Board'
const NOT_CONNECTED = 503
// How much of a body that is not JSON the failure quotes.
const SHOWN_BODY_CHARACTERS = 200
export const SERVER_DOWN = 'The cdd server is not answering, so nothing was saved. Start it again with /cdd-restart in a chat, or open the Kanban from the chat bar, then try again.'

// The failure Python names an edit refused only because another edit changed the story map's file since the page showed
// it (StoryMapChangedSinceShown in opened_story_map.py).
const CHANGED_SINCE_SHOWN = 'StoryMapChangedSinceShown'

// An edit refused only because another edit changed the story map's file since the page showed it. An edit names its
// nodes by identity, so the page shows the map again and repeats it; the page shows this failure only when that is
// refused too.
export class ChangedSinceShown extends Error {
  constructor(message: string, readonly context: string) {
    super(message)
  }
}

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
  ) {}

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    const headers = { [BOARD_HEADER]: 'story-ui', 'Content-Type': 'application/json', ...(this.project ? { [PROJECT_HEADER]: this.project } : {}) }
    const init = { method: 'POST', headers, body: JSON.stringify(body) }
    // fetch rejects only when no server answered at all, which is what SERVER_DOWN says and how to fix it.
    const response = await this.send(`${STORY_MAP_API}${path}`, init).catch(() => null)
    if (!response) return this.refused(SERVER_DOWN, path, body)
    const text = await response.text()
    const answer = this.parsed<Result & { error?: string }>(text, path)
    if (answer === undefined) return null
    if (response.ok) return answer
    return this.refused(response.status === NOT_CONNECTED ? SERVER_DOWN : answer?.error ?? `The server answered ${response.status} to ${path}.`, path, body)
  }

  // A tool that answers nothing sends an empty body, which is null; a body that is not JSON is a failure the page shows,
  // answered as undefined so the call answers null.
  private parsed<Body>(text: string, path: string): Body | null | undefined {
    if (!text) return null
    try {
      return JSON.parse(text) as Body
    } catch (failure) {
      if (!(failure instanceof SyntaxError)) throw failure
      this.refused(`The server answered ${path} with something that is not JSON: ${text.slice(0, SHOWN_BODY_CHARACTERS)}`, path)
      return undefined
    }
  }

  // The chat told of a refused call is told the call itself, its path and what it sent, so it can fix the cause and
  // make the same call again, which saves the edit the person made.
  // An edit refused only because the file changed since it was shown is thrown to the edit, which shows the map again
  // and repeats it, instead of being shown.
  private refused(message: string, path: string, body: Record<string, unknown> = {}): null {
    const context = `Calling ${path} with ${JSON.stringify(body)} from the Story UI. The edit was not saved: fix the cause, then make this call again so the person's edit is saved.`
    if (message.includes(CHANGED_SINCE_SHOWN)) throw new ChangedSinceShown(message, context)
    this.failed(message, context)
    return null
  }
}
