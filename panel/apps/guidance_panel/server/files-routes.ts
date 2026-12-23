import type { Express, Request } from 'express'
import { statSync } from 'node:fs'

import type { CddConnection, ProjectConnections } from '@cdd/cdd-connection'
import { CddCallRefused, PROJECT_HEADER, type CddRoute } from '@cdd/cdd-shared'
import { failureRoutes, type FailureData } from '../../../../tools/error_display/web/generated/failure'
import { failureFixRoutes } from '../../../../tools/error_display/web/generated/failure-fix'
import { formatAlignmentRoutes } from '../../../../align/web/generated/format-alignment'
import { fidelityProgressRoutes } from '../../../../space/kanban/web/generated/fidelity-progress'
import { ticketRoutes } from '../../../../space/kanban/web/generated/ticket'
import { commentRoutes } from '../../../../harness/chat/web/generated/comment'
import { commentsRoutes } from '../../../../harness/chat/web/generated/comments'
import { FixSendingAdapter, fixSendingRoutes } from '../../../../space/session/web/generated/fix-sending'
import { practiceRoutes } from '../../../../harness/guidance/web/generated/practice'
import { patternOverlayRoutes } from '../../../../harness/graph/web/generated/pattern-overlay'
import { patternOverlaysRoutes } from '../../../../harness/graph/web/generated/pattern-overlays'
import { SessionAdapter, sessionRoutes } from '../../../../space/session/web/generated/session'
import { SessionsAdapter } from '../../../../space/session/web/generated/sessions'

import { API_ROOT, DRAWIO_LINK, DRAWIO_PAGE, PAGE_FILES, filesPageOf, type DrawioOpening } from '../shared/files/files-paths'
import type { DrawioViewer } from './drawio-viewer'
import type { PageFiles } from './page-files'

const BAD_REQUEST = 400
const NOT_FOUND = 404
const FAILED = 500

// The ticket routes the page lists its files through, every fidelity's files in one call, and reads the violations the
// file menu displays through.
const TICKET_ROUTES = ['/ticket/:ticket/files-under-workpath', '/ticket/:ticket/violations-of']

// The Files app reads a session's files, a fidelity's files, and the comments on them, follows the cdd server's progress
// while its graph view reads the graph, turns the session's practices on or off, tells the chat chosen for messages,
// asks for the most common causes of a failure its Fix button sends that chat (failure.describe) and how far that chat's
// fix has come (failure-fix.of), and reads and turns where every message goes (fix-sending: the chat chosen and Send
// directly, which the CDD Kanban turns too) and sends through it, and the guidance panel reads the session's pattern
// overlays, turns one on or off and adds one from a folder (pattern-overlays, pattern-overlay); it never reads a whiteboard file, which only points at
// its board in Claude.
export const filesRoutes: CddRoute[] = [
  ...sessionRoutes,
  ...formatAlignmentRoutes,
  ...commentsRoutes,
  ...commentRoutes,
  ...fidelityProgressRoutes,
  ...practiceRoutes,
  ...failureRoutes,
  ...failureFixRoutes,
  ...ticketRoutes.filter(route => TICKET_ROUTES.includes(route.path)),
  ...fixSendingRoutes,
  ...patternOverlaysRoutes,
  ...patternOverlayRoutes,
]

// A request naming a project folder that is not there, such as a ticket's worktree removed while its Files tab stays
// open. Without it the cdd connection starts its connect script in that folder, and Node words the failure as the
// Python program not found, which sends the person to repair a Python and a cdd server that are both fine.
export class ProjectFolderMissingError extends Error {
  constructor(readonly folder: string) {
    super(`The project folder ${folder} is not there: it was moved or removed, such as a ticket's worktree closed since this page opened.`)
    this.name = 'ProjectFolderMissingError'
  }
}

// The connection of the project the request names in its header, refused when that folder is not there; the connection
// the server started with for a request naming none.
export function connectionOf(projects: ProjectConnections, request: { get(name: string): string | undefined }): CddConnection {
  const named = request.get(PROJECT_HEADER)?.trim()
  if (named && !statSync(named, { throwIfNoEntry: false })?.isDirectory()) throw new ProjectFolderMissingError(named)
  return projects.of(request)
}

export const textOf = (failure: unknown): string => (failure instanceof Error ? failure.message : String(failure))

// A failure the server meets serving the page, told to the chat chosen for messages (FixSending.tell_failure), which
// shows it on its chat bar; the chat whose ?chat= link opened the page is chosen first while none is. A chat that cannot
// be told is written to the server's log beside the failure the tab already shows.
export async function tellChat(cdd: CddConnection, request: Pick<Request, 'query'>, failure: Pick<FailureData, 'failure' | 'context'>): Promise<void> {
  await new FixSendingAdapter(cdd)
    .tellFailure(failure.failure, failure.context, String(request.query.chat ?? ''))
    .catch(reason => console.error(`The chat chosen for messages was not told "${failure.failure}": ${textOf(reason)}`))
}

// A press on a link in a diagram the draw.io viewer shows, as the viewer sends it: the diagram, the link its cell carries,
// the project whose diagram it is, the ticket whose session the Files app opens, and the chat that opened the diagram.
export type DiagramLinkPress = { diagram: string; link: string; project: string; ticket: string; chat: string }

export class LinkedFileNotThere extends Error {
  constructor(press: Pick<DiagramLinkPress, 'diagram' | 'link'>, path: string) {
    super(`The link ${press.link} in ${press.diagram} names ${path}, which is not there`)
    this.name = 'LinkedFileNotThere'
  }
}

const pressOf = (query: Request['query']): DiagramLinkPress => ({
  diagram: String(query.diagram ?? ''),
  link: String(query.link ?? ''),
  project: String(query.project ?? ''),
  ticket: String(query.ticket ?? ''),
  chat: String(query.chat ?? ''),
})

// The session a press is read in: the ticket's the press names, or the one open in the project.
async function sessionPressedIn(cdd: CddConnection, ticket: string): Promise<SessionAdapter> {
  return new SessionAdapter(cdd, ticket || (await new SessionsAdapter(cdd).current()).session_file)
}

// The guidance page a press on a diagram's link opens: the Files app on the file the session says the link names, at the
// heading its anchor names. The session refuses a link to a file outside its folders; a file not there is refused here.
export async function pageLinkedFrom(cdd: CddConnection, press: DiagramLinkPress): Promise<string> {
  const linked = await (await sessionPressedIn(cdd, press.ticket)).diagramLink(press.diagram, press.link)
  if (!linked.exists) throw new LinkedFileNotThere(press, linked.path)
  return filesPageOf(linked.path, { anchor: linked.anchor, project: press.project, ticket: press.ticket, chat: press.chat })
}

// Where an HTML page of session finds its own files: the address pageFiles serves the folder the session names under.
export async function pageFilesBaseOf(cdd: CddConnection, session: string, pageFiles: Pick<PageFiles, 'baseOf'>): Promise<string> {
  return pageFiles.baseOf(await new SessionAdapter(cdd, session).pageFilesFolder())
}

// The draw.io editor's address for a diagram, path named from the project: the session the request's ticket names, or the
// one open in the project, reads the diagram first, so one outside its folders or inside .git is refused before the viewer
// is started, as the viewer itself refuses it. A page that names no project shows the project cdd's connection was made
// for, the one this server started in, so the viewer is given that project, never left to read path in whichever project
// it was started from.
export async function drawioPageOf(cdd: CddConnection, path: string, opening: DrawioOpening, drawio: Pick<DrawioViewer, 'urlOf'>): Promise<string> {
  await (await sessionPressedIn(cdd, opening.ticket ?? '')).readFile(path)
  return drawio.urlOf(path, { ...opening, project: opening.project || cdd.project })
}

const isRefusal = (failure: unknown): boolean => [CddCallRefused, ProjectFolderMissingError, LinkedFileNotThere].some(refusal => failure instanceof refusal)

// What the panes ask of their server that no cdd route answers: a .drawio file's editor and its links, and the files an
// HTML page names. opener is the address the page itself is open at, which the draw.io viewer sends a press on a
// diagram's link back to. Which file a link names and which folder a page's files come from are the session's to say.
export type FilesServing = { projects: ProjectConnections; drawio: DrawioViewer; opener: string; pageFiles: PageFiles }

export function serveFiles(app: Express, { projects, drawio, opener, pageFiles }: FilesServing): void {
  // A .drawio file's link: start the viewer on the file and send the tab on to it, once the session says the file is one it
  // works on. A diagram the session refuses, or a viewer that does not start, is shown in the tab and told to the chat
  // chosen for messages, as the page tells every failure.
  app.get(`${API_ROOT}${DRAWIO_PAGE}`, async (request, response) => {
    const path = String(request.query.path ?? '')
    const opening = { project: String(request.query.project ?? ''), opener, chat: String(request.query.chat ?? ''), ticket: String(request.query.ticket ?? '') }
    const naming = { get: (name: string) => (name === PROJECT_HEADER ? opening.project : undefined) }
    try {
      response.redirect(302, await drawioPageOf(connectionOf(projects, naming), path, opening, drawio))
    } catch (failure) {
      const said = `${path} did not open in the draw.io viewer: ${textOf(failure)}`
      response.status(isRefusal(failure) ? NOT_FOUND : FAILED).type('text/plain').send(said)
      await tellChat(projects.of(request), request, { failure: said, context: `Opening ${path} from the Files app` })
    }
  })
  // A press on a link in a diagram the draw.io viewer shows: the file it names opens in the Files app at the heading its
  // anchor names. A link the session refuses, or to a file that is not there, is shown in the tab and told to the chat,
  // whose bar offers to fix it.
  app.get(`${API_ROOT}${DRAWIO_LINK}`, async (request, response) => {
    const press = pressOf(request.query)
    const naming = { get: (name: string) => (name === PROJECT_HEADER ? press.project : undefined) }
    try {
      return response.redirect(302, await pageLinkedFrom(connectionOf(projects, naming), press))
    } catch (failure) {
      response.status(isRefusal(failure) ? NOT_FOUND : FAILED).type('text/plain').send(`${textOf(failure)}. The chat chosen for messages has been told, and its chat bar can fix the link.`)
      await tellChat(projects.of(request), request, { failure: textOf(failure), context: `Pressing the link ${press.link} in the diagram ${press.diagram}, in the draw.io viewer` })
    }
  })
  // Where an HTML page of the session the body names finds its own files, which the server then serves to its frame.
  app.post(`${API_ROOT}${PAGE_FILES}`, async (request, response) => {
    try {
      response.json({ base: await pageFilesBaseOf(connectionOf(projects, request), String(request.body?.session ?? ''), pageFiles) })
    } catch (failure) {
      response.status(isRefusal(failure) ? BAD_REQUEST : FAILED).json({ error: textOf(failure) })
    }
  })
  pageFiles.serveOn(app)
}
