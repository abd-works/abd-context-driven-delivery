import path from 'node:path'
import { fileURLToPath } from 'node:url'
import express, { type NextFunction, type Request, type Response } from 'express'
import { createServer } from 'vite'

import { API_ROOT } from '@cdd/cdd-browser-api'
import { CddConnection, ProjectConnections } from '@cdd/cdd-connection'
import { CddCallRefused, type CddRoute } from '@cdd/cdd-shared'
{{routeImports*}}
import ports from './ports.json'

// The server of the {{title}} app (CDD tool pattern, cddAppServer): one process on one port, which answers each generated
// route with the connection of the request's project and serves the page through Vite. Fill it in by the pattern's rules:
// - one-class-per-object: list the generated routes of each domain object the app and its panes show; write no route of
//   your own for a domain object and name no MCP tool.
// - domain-lives-in-python: decide nothing here. Where several apps need server logic the generator cannot produce,
//   scaffold a hand-written adapter (cdd-generated-adapter.new_cdd_hand_written_adapter).
const routes: CddRoute[] = [
  {{routes*}}
]

const BAD_REQUEST = 400
const FORBIDDEN = 403
const FAILED = 500
const here = path.dirname(fileURLToPath(import.meta.url))
// A request names its project in the project header (the page's ?project=); one naming none works on CDD_PROJECT, or
// on the folder the server was started in.
const projects = new ProjectConnections(new CddConnection(process.env.CDD_PROJECT))

async function answer(route: CddRoute, request: Request, response: Response): Promise<void> {
  try {
    response.json((await route.run(projects.of(request), request)) ?? null)
  } catch (failure) {
    const status = failure instanceof CddCallRefused ? BAD_REQUEST : FAILED
    response.status(status).json({ error: failure instanceof Error ? failure.message : String(failure) })
  }
}

// A page of another site may post only a body that is no JSON without asking first, which this server never answers.
function onlyJsonPosts(request: Request, response: Response, next: NextFunction): void {
  if (request.method !== 'POST' || request.is('application/json')) return next()
  response.status(FORBIDDEN).json({ error: 'Refused: this server answers only its own page.' })
}

const app = express()
app.use(onlyJsonPosts)
app.use(express.json())
for (const route of routes) {
  app.post(`${API_ROOT}${route.path}`, (request, response) => {
    answer(route, request, response).catch((failure) => console.error(`Error: the {{title}} app could not answer ${route.path}:`, failure))
  })
}

const vite = await createServer({ root: here, configFile: path.join(here, 'vite.config.ts'), server: { middlewareMode: true }, appType: 'spa' })
app.use(vite.middlewares)

// Only this machine is answered: the server changes the person's files through the cdd server.
const port = Number(process.env.PORT || ports.app[0])
app.listen(port, '127.0.0.1', () => console.log(`The {{title}} app answers at http://127.0.0.1:${port}/`))
