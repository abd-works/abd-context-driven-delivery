import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { CddConnection, ProjectConnections } from '@cdd/cdd-connection'

// Every app's server reads its port the same way; the Graph app's folder holds how.
import { serveLaneHome, servePort } from '../../../../../panel/apps/guidance_panel/serve-port'

import { createApp } from './app'
// The board's port, written once for this server and for the Python that reports it to a chat.
import ports from './ports.json'

const HOST = '127.0.0.1'

const here = dirname(fileURLToPath(import.meta.url))
const appRoot = resolve(here, '..', '..')
serveLaneHome(process.argv)
const port = servePort(process.argv, Number(process.env.BOARD_PORT ?? ports.board[0]))
// A call that names no project is about BOARD_PROJECT, which defaults to the checkout cdd was installed from.
const projects = new ProjectConnections(new CddConnection(process.env.BOARD_PROJECT))
const app = createApp(projects, port, join(appRoot, 'dist'))

const server = app.listen(port, HOST, () => {
  console.log(`Session board at http://${HOST}:${port}`)
})

for (const signal of ['SIGINT', 'SIGTERM'] as const) {
  process.on(signal, () => {
    server.close()
    // No request waits on the close, so a failure to close the cdd connections goes to stderr before the server exits.
    projects
      .close()
      .catch((failure: unknown) => console.error('The session board server did not close its cdd connections:', failure))
      .finally(() => process.exit(0))
  })
}
