// @vitest-environment node
/**
 * Open Diagram In Files App, the page tier: which project a diagram's link names and which project the Files server opens
 * it in, from the address the page builds (FilesLink, drawioPageOf) to the draw.io editor's address the Files route sends
 * the tab on to (serveFiles, drawioPageOf of files-routes.ts). The route is the real one, given an app that keeps its
 * handlers; the cdd connections stand in for the cdd server's session.read_file and the viewer for one that answers on
 * its port, as DrawioViewer.urlOf does once it is running. Run by the guidance panel app's vitest.
 *
 * Story: Open Diagram In Files App (.context/story-map.md, Open Files In Files App).
 */
import { tmpdir } from 'node:os'
import { describe, expect, it } from 'vitest'

import type { CddConnection } from '@cdd/cdd-connection'
import { ProjectConnections } from '@cdd/cdd-connection'

import { drawioEditorUrl, drawioPageOf, type DrawioOpening } from '../../../../panel/apps/guidance_panel/shared/files/files-paths'
import { FilesLink } from '../../../../panel/apps/guidance_panel/shared/files/files-link'
import { serveFiles, type FilesServing } from '../../../../panel/apps/guidance_panel/server/files-routes'

// Seed: the project the Files app is opened on, a folder that is there; and the one its Files server started in.
const OPENED_ON = tmpdir()
const SERVER_PROJECT = 'C:/dev/files-server-project'
const DIAGRAM = '.context/story-map.drawio'
const FILES_APP = 'http://127.0.0.1:5173'

type Asked = { project: string; tool: string; args: Record<string, unknown> }

// A cdd connection for project that answers session.read_file with the diagram, keeping each call with its project.
const connectionTo = (project: string, asked: Asked[]): CddConnection =>
  ({
    project,
    call: async (tool: string, args: Record<string, unknown>) => {
      asked.push({ project, tool, args })
      return { path: args.path, text: '<mxfile/>', version: 'v1', exists: true }
    },
  }) as unknown as CddConnection

// The Files server's routes on an app that keeps each handler, answering a GET of address with where it sends the tab.
class FilesServer {
  readonly asked: Asked[] = []
  private readonly handlers = new Map<string, (request: unknown, response: unknown) => Promise<unknown>>()

  constructor() {
    const app = { get: (path: string, handler: never) => this.handlers.set(path, handler), post: () => undefined }
    const drawio = { urlOf: async (path: string, opening: DrawioOpening) => drawioEditorUrl(path, opening) }
    const pageFiles = { serveOn: () => undefined, baseOf: () => '' }
    const projects = new ProjectConnections(connectionTo(SERVER_PROJECT, this.asked), folder => connectionTo(folder, this.asked))
    serveFiles(app as never, { projects, drawio, opener: FILES_APP, pageFiles } as unknown as FilesServing)
  }

  async sentOn(address: string): Promise<string> {
    const [path, search] = address.split('?')
    const query = Object.fromEntries(new URLSearchParams(search))
    let location = ''
    let said = ''
    const response = { redirect: (_status: number, to: string) => { location = to }, status: () => response, type: () => response, send: (text: string) => { said = text } }
    await this.handlers.get(path!)!({ query, get: () => undefined }, response)
    if (!location) throw new Error(said)
    return location
  }
}

const fileOpened = (editor: string): string => new URL(editor).searchParams.get('f') ?? ''

// The session files, as the guidance panel hands it to the page (session-files.ts): its root is the folder it works in.
const sessionWorkingIn = (folder: string) => ({ name: 'files', root: folder, session_file: '.sessions/files/session.json' })

describe('Open Diagram In Files App', () => {
  describe('Open a diagram of a session that works in a sub-folder', () => {
    const server = new FilesServer()
    let address = ''
    let editor = ''

    it('Given the session works in the sub-folder *src* of the project the Files app is opened on, and the Files app lists *src/.context/story-map.drawio*', () => {
      const link = new FilesLink(sessionWorkingIn(`${OPENED_ON}/src`), `?project=${encodeURIComponent(OPENED_ON)}&session=files`)
      address = drawioPageOf(`src/${DIAGRAM}`, link)
    })

    it('When the Person opens *src/.context/story-map.drawio*', async () => {
      editor = await server.sentOn(address)
    })

    it("Then the draw.io editor shows *src/.context/story-map.drawio* from the project's top, the file the session checked, not a *src/src/.context/story-map.drawio* that is not there", () => {
      expect(fileOpened(editor)).toBe(`${OPENED_ON.replace(/[\\/]+$/, '')}/src/${DIAGRAM}`)
    })

    it('And the session is asked for *src/.context/story-map.drawio* through the project the Files app is opened on, never through *src* as if it were a project of its own', () => {
      expect(server.asked).toEqual([{ project: OPENED_ON, tool: 'session.read_file', args: { session: 'files', path: `src/${DIAGRAM}` } }])
    })
  })

  describe('Open a diagram from a Files page opened without its project', () => {
    const server = new FilesServer()
    let address = ''
    let editor = ''

    it('Given the Files app is opened with no project in its address, so it shows the project its Files server started in, and lists *.context/story-map.drawio*', () => {
      address = drawioPageOf(DIAGRAM, new FilesLink(sessionWorkingIn(SERVER_PROJECT), '?session=files'))
    })

    it('When the Person opens *.context/story-map.drawio*', async () => {
      editor = await server.sentOn(address)
    })

    it('Then the draw.io editor is asked for *.context/story-map.drawio* by its whole path in the project the Files server started in, so a viewer already running from a folder of its own still opens that file', () => {
      expect(fileOpened(editor)).toBe(`${SERVER_PROJECT}/${DIAGRAM}`)
    })
  })
})
