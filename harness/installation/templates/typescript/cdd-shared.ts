import type { CddConnection } from './cdd-connection'

// What a request sent, in whatever framework received it.
export type CddRequest = { params?: unknown; query?: unknown; body?: unknown }

// How a browser object reaches the server: the page hands its own, so the install needs no HTTP package.
// It answers null once it has shown the person a failure, so the object keeps its state and the page stops there.
// signal, given for a call held open until there is news, lets go of the call: the api closes it and fails it with the signal's reason, so nothing it answered is kept.
export type CddApi = { post<Result>(path: string, body: Record<string, unknown>, signal?: AbortSignal): Promise<Result | null> }

// One tool's route, as plain data any server framework can mount.
export type CddRoute = { path: string; run: (cdd: CddConnection, request: CddRequest) => Promise<unknown> }

// One operation of one object as graph.batch is sent it: its tool's published name and its arguments, the object's
// identity among them. Each object's client builds its own ({Object}Edits), so a page sends no tool's name itself.
export type BatchEdit = { tool: string; arguments: Record<string, unknown> }

// The repository a page shows, which its ?project= link names; every call the page makes names it in this header, so
// the server answers the call on that repository's cdd connection (ProjectConnections), in the session open there.
export const PROJECT_QUERY = 'project'
export const PROJECT_HEADER = 'x-cdd-project'

// What a page's web server says of each answer beyond its body, in headers the page's api reads (cdd-page-api.ts).
// BUILD_HEADER names the build of the server: the folder it runs from, such as a lane's runtime-6e4857dd1c6a, which
// app.open moves to when it starts the server again from newer code, so a page left open across that restart learns it
// runs older code. CUT_OFF_HEADER marks an answer to a call the cdd server cut off before it finished, as when it
// restarts for a repin or an install (ToolCallStopped), or that it stopped answering: the web server answers it as such
// (HTTP 503) rather than leaving the page with no answer, and the page sends a read again once the server is back.
export const BUILD_HEADER = 'X-CDD-Build'
export const CUT_OFF_HEADER = 'X-CDD-Cut-Off'

// The folder the page's ?project= link names; empty for a page opened without one, which shows the server's own project.
export const projectOfPage = (search: string = (globalThis as { location?: { search: string } }).location?.search ?? ''): string => new URLSearchParams(search).get(PROJECT_QUERY) ?? ''

// The chat a page was opened beside, which its ?chat= link names, so the page can show a file in that chat's file viewer
// (Chat.send open_file); empty for a page no chat opened.
export const CHAT_QUERY = 'chat'
export const chatOfPage = (search: string = (globalThis as { location?: { search: string } }).location?.search ?? ''): string => new URLSearchParams(search).get(CHAT_QUERY) ?? ''

// The newest step a running call has reported, such as which file a long load is reading.
export type CddProgress = { tool: string; message: string }

// What the running calls are doing, for a page waiting on one. Mount it beside the objects' routes.
export const cddProgressRoutes: CddRoute[] = [{ path: '/cdd/progress', run: async cdd => cdd.progress() }]

// The part of a tool's published JSON Schema that says what one argument may be.
export type ArgumentSchema = { type?: string; items?: ArgumentSchema; anyOf?: ArgumentSchema[] }

export class CddRequestError extends Error {
  constructor(detail: string) {
    super(`The request does not fit the operation: ${detail}`)
    this.name = 'CddRequestError'
  }
}

// A call the server refused, as a tool refuses an edit its node cannot take (a failure whose kind ends in Refused, such as
// StoryMapEditRefused), in the server's own words. It is the call's answer, not a fault: a page shows it where the call
// was made, as a node view's form does, while any other failure goes on to the page's failure pane.
export class CddCallRefused extends Error {
  constructor(said: string) {
    super(said)
    this.name = 'CddCallRefused'
  }
}

// How much of an answer of the wrong shape a failure shows; a text answer, such as a server's error, is shown whole.
const SHOWN_ANSWER_LENGTH = 200

// A browser call's answer that is not the shape its tool answers: no object where an object's data was asked for, or no
// list where a list was, such as a bare 'ok' a route or an older server answered. Thrown at the call, naming its route,
// so the page shows what failed instead of failing later on a field that is not there.
export class CddAnswerNotData extends Error {
  constructor(route: string, answer: unknown, expected: 'object' | 'list') {
    super(`${route} answered ${typeof answer === 'string' ? answer : String(JSON.stringify(answer)).slice(0, SHOWN_ANSWER_LENGTH)} where ${expected === 'list' ? 'a list of data' : "an object's data"} was asked for`)
    this.name = 'CddAnswerNotData'
  }
}

// The answer of a browser call whose tool answers an object's data or a list of them, once it is that shape; null, the
// answer of a call whose failure the page has shown, stays null.
export async function dataAnswered<Answer>(answer: Promise<Answer | null>, route: string, expected: 'object' | 'list'): Promise<Answer | null> {
  const answered: unknown = await answer
  if (answered === null) return null
  const isShaped = expected === 'list' ? Array.isArray(answered) : typeof answered === 'object' && !Array.isArray(answered)
  if (!isShaped) throw new CddAnswerNotData(route, answered, expected)
  return answered as Answer
}

export class CddNotReadError extends Error {
  constructor(object: string) {
    super(`This ${object} has no state yet: call one of its operations before reading it.`)
    this.name = 'CddNotReadError'
  }
}

const FITS_TYPE: Record<string, (value: unknown) => boolean> = {
  string: value => typeof value === 'string',
  integer: value => Number.isInteger(value),
  number: value => typeof value === 'number',
  boolean: value => typeof value === 'boolean',
  null: value => value === null,
  object: value => typeof value === 'object' && value !== null && !Array.isArray(value),
  array: value => Array.isArray(value),
}

const fits = (value: unknown, schema: ArgumentSchema): boolean => {
  if (schema.anyOf) return schema.anyOf.some(option => fits(value, option))
  if (!schema.type) return true
  if (!(FITS_TYPE[schema.type]?.(value) ?? true)) return false
  const items = schema.items
  return schema.type !== 'array' || !items || (value as unknown[]).every(item => fits(item, items))
}

const recordOf = (sent: unknown): Record<string, unknown> => (typeof sent === 'object' && sent !== null ? (sent as Record<string, unknown>) : {})

// The path wins over the query and the body, so an address in the path cannot be overridden by what was posted.
export function readArguments<Arguments>(request: CddRequest, properties: Record<string, ArgumentSchema>, required: string[]): Arguments {
  const sent = { ...recordOf(request.body), ...recordOf(request.query), ...recordOf(request.params) }
  const missing = required.filter(name => sent[name] === undefined)
  if (missing.length > 0) throw new CddRequestError(`missing ${missing.join(', ')}`)
  const wrong = Object.keys(properties).filter(name => sent[name] !== undefined && !fits(sent[name], properties[name] ?? {}))
  if (wrong.length > 0) throw new CddRequestError(`wrong type for ${wrong.join(', ')}`)
  return Object.fromEntries(Object.keys(properties).map(name => [name, sent[name]])) as Arguments
}
