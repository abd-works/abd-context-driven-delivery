import express, { type Express, type NextFunction, type Request, type Response } from 'express'
import { join } from 'node:path'

import type { ProjectConnections } from '@cdd/cdd-connection'
import { CddRequestError, cddProgressRoutes, type CddRoute } from '@cdd/cdd-shared'
import { chatRoutes } from '@cdd/harness/chat/chat'
import { windowsRoutes } from '@cdd/harness/windows/windows'

import type { DrawioViewer } from '../../../space/guidance_panel/app/server/drawio-viewer'
import { ProjectFolderMissingError, connectionOf, filesRoutes, serveFiles, textOf } from '../../../space/guidance_panel/app/server/files-routes'
import { PageFiles } from '../../../space/guidance_panel/app/server/page-files'
import { API_ROOT, FILES_HEADER } from '../../../space/guidance_panel/app/shared/files/files-paths'

const CHANGING_METHODS = ['POST', 'PUT', 'PATCH', 'DELETE']
const BAD_REQUEST = 400
const FORBIDDEN = 403
const FAILED = 500
// A read of a file (session.file) sends the paths of every file the page lists, which for a session working on a whole
// repository runs well past Express's default 100 KB; under that limit Express refuses the read with 413 and an HTML page.
const REPOSITORY_PATHS_BODY_LIMIT = '50mb'
// The one chat route the page needs: telling the chat that opened it a failure, and sending it a failure's fix.
const CHAT_ROUTES = ['/chat/:chat/send']

const servedRoutes: CddRoute[] = [...filesRoutes, ...windowsRoutes, ...cddProgressRoutes, ...chatRoutes.filter(route => CHAT_ROUTES.includes(route.path))]

const REFUSALS = [CddRequestError, ProjectFolderMissingError]

// This server can put a person's comments into a live chat, so only this machine's own page may reach it. The Host check
// stops a site pointing its own domain name at 127.0.0.1; the header forces a preflight, which this server never answers.
function onlyThisMachine(port: number) {
  return (request: Request, response: Response, next: NextFunction): void => {
    const isLocalHost = [`127.0.0.1:${port}`, `localhost:${port}`].includes(request.headers.host ?? '')
    const isForeignPost = CHANGING_METHODS.includes(request.method) && !request.headers[FILES_HEADER]
    if (isLocalHost && !isForeignPost) return next()
    response.status(FORBIDDEN).json({ error: 'Refused: this server answers only its own page on this machine.' })
  }
}

// What a route's operation answered, or the failure it raised, a refused request told apart from a failed one.
async function answer(running: () => Promise<unknown>, response: Response): Promise<void> {
  try {
    response.json((await running()) ?? null)
  } catch (failure) {
    response.status(REFUSALS.some(refusal => failure instanceof refusal) ? BAD_REQUEST : FAILED).json({ error: textOf(failure) })
  }
}

export function createFilesApp(projects: ProjectConnections, port: number, staticRoot: string, drawio: DrawioViewer): Express {
  const app = express()
  app.use(onlyThisMachine(port))
  app.use(express.json({ limit: REPOSITORY_PATHS_BODY_LIMIT }))
  for (const route of servedRoutes) app.post(`${API_ROOT}${route.path}`, (request, response) => void answer(async () => route.run(connectionOf(projects, request), request), response))
  serveFiles(app, { projects, drawio, opener: `http://127.0.0.1:${port}`, pageFiles: new PageFiles(express.static) })
  app.use(express.static(staticRoot))
  app.get('*', (_request, response) => response.sendFile(join(staticRoot, 'index.html')))
  return app
}
