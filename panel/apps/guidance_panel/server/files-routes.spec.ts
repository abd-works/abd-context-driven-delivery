// @vitest-environment node
// Which project a request is about, as the story Open Files In Files App asks of a page opened on another project: the
// folder its header names, refused when it is not there.
import { describe, expect, it } from 'vitest'
import { readFileSync, readdirSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import { CddConnection, ProjectConnections } from '@cdd/cdd-connection'
import { PROJECT_HEADER } from '@cdd/cdd-shared'

import type { PageApi } from '@cdd/cdd-page-api'

import type { DrawioOpening } from '../shared/files/files-paths'
import { SessionPatterns } from '../session-patterns'
import { LinkedFileNotThere, ProjectFolderMissingError, connectionOf, drawioPageOf, filesRoutes, pageFilesBaseOf, pageLinkedFrom, tellChat } from './files-routes'

// Seed: a folder that is there, and one that is not, such as a ticket's worktree removed while its page stays open.
const THERE = tmpdir()
const GONE = join(tmpdir(), 'cdd-files-project-removed')

const started = new CddConnection(THERE)
const naming = (project: string) => ({ get: (name: string) => (name === PROJECT_HEADER ? project : undefined) })

describe("a request to the page's server", () => {
  describe('that names a project folder that is there', () => {
    it("should be answered through that project's own connection", () => {
      expect(connectionOf(new ProjectConnections(started), naming(THERE))).not.toBe(started)
    })
  })

  describe('that names no project', () => {
    it('should be answered through the connection the server started with', () => {
      expect(connectionOf(new ProjectConnections(started), naming(''))).toBe(started)
    })
  })

  describe('that names a project folder that is not there', () => {
    it('should be refused, naming the folder as not there', () => {
      expect(() => connectionOf(new ProjectConnections(started), naming(GONE))).toThrow(new ProjectFolderMissingError(GONE))
    })

    it('should say so in words a person reads', () => {
      expect(new ProjectFolderMissingError(GONE).message).toBe(`The project folder ${GONE} is not there: it was moved or removed, such as a ticket's worktree closed since this page opened.`)
    })
  })
})

// The page calls a ticket and the board through their generated clients, whose every operation has an address; this server
// answers only those it names.
const APP = join(dirname(fileURLToPath(import.meta.url)), '..')
const sources = readdirSync(APP, { recursive: true, encoding: 'utf-8' }).filter(file => /\.tsx?$/.test(file) && !/node_modules|\.(test|spec)\./.test(file))
const addressed = (subject: string, prefix: string): string[] => {
  const called = sources.flatMap(file => [...readFileSync(join(APP, file), 'utf-8').matchAll(new RegExp(`\\.${subject}\\.([a-zA-Z]+)\\(`, 'g'))].map(match => match[1]!))
  return [...new Set(called)].map(operation => `${prefix}/${operation.replace(/[A-Z]/g, letter => `-${letter.toLowerCase()}`)}`)
}

describe("the addresses the page's server answers", () => {
  it('should hold every address the page calls of a ticket', () => {
    const called = addressed('ticket', '/ticket/:ticket')
    expect(called).toContain('/ticket/:ticket/files-under-workpath')
    expect(called.filter(path => !filesRoutes.some(route => route.path === path))).toEqual([])
  })

  it('should hold every address the page calls of where messages go', () => {
    const called = addressed('fixSending', '/fix-sending')
    expect(called).toContain('/fix-sending/send')
    expect(called.filter(path => !filesRoutes.some(route => route.path === path))).toEqual([])
  })

  // Defect 319: the panel read and turned the session's patterns through routes this server never answered, so Express
  // answered its 404 page and the panel said "Invalid JSON from /pattern-overlays/main/show (HTTP 404)". The panel's own
  // SessionPatterns makes every call it makes, through the real generated clients, and each address must be one served.
  it("should hold every address the panel calls of the session's patterns", async () => {
    const called: string[] = []
    const OVERLAYS = { session_file: 'main', every: [{ session_file: 'main', name: 'lern_domain_driven', icon: '', folder: 'cdd_guidance/patterns/lern_domain_driven', applied: false }] }
    const api = {
      post: async (path: string) => {
        called.push(path)
        if (path.endsWith('/choose-folder')) return 'C:\\dev\\patterns\\lern_domain_driven'
        return path.endsWith('/show') ? OVERLAYS : OVERLAYS.every[0]
      },
    } as unknown as PageApi
    const read = await new SessionPatterns(api, 'main').read()
    await read.toggled('lern_domain_driven')
    await read.withFolder()
    const served = (path: string) => filesRoutes.some(route => new RegExp(`^${route.path.replace(/:[^/]+/g, '[^/]+')}$`).test(path))
    expect([...new Set(called)].filter(path => !served(path))).toEqual([])
    expect(new Set(called)).toEqual(new Set(['/pattern-overlays/main/show', '/pattern-overlay/main/lern_domain_driven/apply', '/session/main/choose-folder', '/pattern-overlays/main/add-from-folder']))
  })
})

// Card 327a0824dc2a: a failure the server met serving a page, such as a draw.io link that leads nowhere, went to the chat
// in the page's ?chat= link, not the one chosen for messages.
describe("a failure the page's server meets", () => {
  const FAILURE = { failure: 'docs/missing.md is not there', context: 'Pressing the link docs/missing.md in the diagram model.drawio, in the draw.io viewer' }
  const told = async (chat: string): Promise<{ tool: string; args: Record<string, unknown> }[]> => {
    const calls: { tool: string; args: Record<string, unknown> }[] = []
    const cdd = { call: async (tool: string, args: Record<string, unknown>) => { calls.push({ tool, args }); return {} } } as unknown as CddConnection
    await tellChat(cdd, { query: { chat } }, FAILURE)
    return calls
  }

  it('should tell the chat chosen for messages, naming the chat whose link opened the page', async () => {
    expect(await told('chat-1')).toEqual([{ tool: 'fix-sending.tell_failure', args: { ...FAILURE, opened_from: 'chat-1' } }])
  })

  it('should tell the chat chosen for messages on a page no chat opened', async () => {
    expect(await told('')).toEqual([{ tool: 'fix-sending.tell_failure', args: { ...FAILURE, opened_from: '' } }])
  })
})

// A cdd server that answers each tool from answers and keeps each call, as the session's file tools answer them.
const cddAnswering = (answers: Record<string, (args: Record<string, unknown>) => unknown>) => {
  const calls: { tool: string; args: Record<string, unknown> }[] = []
  const cdd = {
    call: async (tool: string, args: Record<string, unknown>) => {
      calls.push({ tool, args })
      const answer = answers[tool]
      if (!answer) throw new Error(`${tool} was not expected`)
      return answer(args)
    },
  } as unknown as CddConnection
  return { cdd, calls }
}

// Card 7dad85186164: the page's server read and showed any path on disk a request named; the session now says which file a
// diagram's link names and which folder a page's files come from, and refuses one outside its folders.
describe("a press on a link in a diagram the draw.io viewer shows", () => {
  const PRESS = { diagram: '.context/story-map.drawio', link: 'story-map.md#s-author----register', project: THERE, ticket: 'ui-fixes', chat: 'chat-1' }
  const linking = (exists: boolean) =>
    cddAnswering({ 'session.diagram_link': () => ({ path: '.context/story-map.md', anchor: 's-author----register', exists }) })

  it("should ask the ticket's session which file the link names", async () => {
    const { cdd, calls } = linking(true)
    await pageLinkedFrom(cdd, PRESS)
    expect(calls).toEqual([{ tool: 'session.diagram_link', args: { session: 'ui-fixes', diagram: PRESS.diagram, link: PRESS.link } }])
  })

  it('should open the Files app on that file at the heading its anchor names, for the ticket and chat named', async () => {
    const page = new URLSearchParams((await pageLinkedFrom(linking(true).cdd, PRESS)).slice(2))
    expect([page.get('session'), page.get('panes'), page.get('file'), page.get('anchor'), page.get('chat'), page.get('project')]).toEqual(['ui-fixes', 'file-explorer,content-viewer', '.context/story-map.md', 's-author----register', 'chat-1', THERE])
  })

  it('should say which link of which diagram names a file that is not there', async () => {
    await expect(pageLinkedFrom(linking(false).cdd, PRESS)).rejects.toThrow(new LinkedFileNotThere(PRESS, '.context/story-map.md'))
  })

  it('should pass on the session refusing a link to a file outside its folders', async () => {
    const { cdd } = cddAnswering({ 'session.diagram_link': () => { throw new Error('PathOutsideRootsError: ../../secrets.md') } })
    await expect(pageLinkedFrom(cdd, PRESS)).rejects.toThrow('PathOutsideRootsError')
  })

  describe('that names no ticket', () => {
    const unnamed = { ...PRESS, ticket: '' }
    const answering = () =>
      cddAnswering({ 'sessions.current': () => ({ session_file: '.sessions/main/session.json' }), 'session.diagram_link': () => ({ path: '.context/story-map.md', anchor: '', exists: true }) })

    it('should read the link in the session open in the project', async () => {
      const { cdd, calls } = answering()
      await pageLinkedFrom(cdd, unnamed)
      expect(calls.map(call => call.args.session ?? call.tool)).toEqual(['sessions.current', '.sessions/main/session.json'])
    })

    it('should name no session, so the one open in the project shows', async () => {
      expect(new URLSearchParams((await pageLinkedFrom(answering().cdd, unnamed)).slice(2)).get('session')).toBeNull()
    })
  })
})

describe("the files of an HTML page the Files app shows", () => {
  const keyed = { baseOf: (folder: string) => `/page-files/key-of-${folder}/` }

  it('should be served from the folder the session says its pages find their files in', async () => {
    const { cdd, calls } = cddAnswering({ 'session.page_files_folder': () => 'C:/dev/bookshop' })
    expect([await pageFilesBaseOf(cdd, 'ui-fixes', keyed), calls]).toEqual(['/page-files/key-of-C:/dev/bookshop/', [{ tool: 'session.page_files_folder', args: { session: 'ui-fixes' } }]])
  })

  it('should serve nothing when the session refuses, as for a folder no session works in', async () => {
    const { cdd } = cddAnswering({ 'session.page_files_folder': () => { throw new Error('NoSessionWorksInError: C:/Users') } })
    await expect(pageFilesBaseOf(cdd, 'ui-fixes', keyed)).rejects.toThrow('NoSessionWorksInError')
  })
})

// Card 5684d2fd2d2f: the Files route started the draw.io viewer on any path a request named; the session now says
// first whether the diagram is one it works on, refusing one outside its folders or inside .git, so the viewer is not
// started for it (Open Files In Files App, 'Refuse to open a diagram outside the session's folders in the draw.io editor').
describe("a request for the draw.io editor on a diagram", () => {
  const OPENING = { project: THERE, opener: 'http://127.0.0.1:5173', chat: 'chat-1', ticket: 'ui-fixes' }
  const viewer = () => {
    const started: string[] = []
    return { started, drawio: { urlOf: async (path: string) => { started.push(path); return `http://127.0.0.1:8791/edit?f=${path}` } } }
  }

  describe('that the session works on', () => {
    const reading = () => cddAnswering({ 'session.read_file': ({ path }) => ({ path, text: '<mxfile/>', version: 'v1', exists: true }) })

    it("should ask the ticket's session for the diagram first", async () => {
      const { cdd, calls } = reading()
      await drawioPageOf(cdd, '.context/story-map.drawio', OPENING, viewer().drawio)
      expect(calls).toEqual([{ tool: 'session.read_file', args: { session: 'ui-fixes', path: '.context/story-map.drawio' } }])
    })

    it('should open the draw.io editor on it', async () => {
      expect(await drawioPageOf(reading().cdd, '.context/story-map.drawio', OPENING, viewer().drawio)).toBe('http://127.0.0.1:8791/edit?f=.context/story-map.drawio')
    })
  })

  // Card 62336674eb5e: a Files page opened without ?project= named no project, so the viewer read the path in whichever
  // project it was started from.
  describe('from a page that names no project', () => {
    const SERVER_PROJECT = 'C:/dev/files-server-project'
    const opened = () => {
      const openings: DrawioOpening[] = []
      const { cdd } = cddAnswering({ 'session.read_file': ({ path }) => ({ path, text: '<mxfile/>', version: 'v1', exists: true }) })
      return { openings, cdd: Object.assign(cdd, { project: SERVER_PROJECT }), drawio: { urlOf: async (_path: string, opening: DrawioOpening = {}) => { openings.push(opening); return '' } } }
    }

    it('should open the diagram in the project the Files server started in', async () => {
      const { openings, cdd, drawio } = opened()
      await drawioPageOf(cdd, '.context/story-map.drawio', { ...OPENING, project: '' }, drawio)
      expect(openings.map(opening => opening.project)).toEqual([SERVER_PROJECT])
    })
  })

  // Card 62336674eb5e: a session that works in the sub-folder src names its files from the project's top, so the diagram is
  // asked for and opened in the project the page names, by the path the page names.
  describe('of a session that works in a sub-folder', () => {
    const IN_SRC = 'src/.context/story-map.drawio'
    const opened = () => {
      const openings: { path: string; opening: DrawioOpening }[] = []
      const { cdd, calls } = cddAnswering({ 'session.read_file': ({ path }) => ({ path, text: '<mxfile/>', version: 'v1', exists: true }) })
      return { openings, calls, cdd, drawio: { urlOf: async (path: string, opening: DrawioOpening = {}) => { openings.push({ path, opening }); return '' } } }
    }

    it('should ask the session for the diagram by the path the page names', async () => {
      const { calls, cdd, drawio } = opened()
      await drawioPageOf(cdd, IN_SRC, OPENING, drawio)
      expect(calls.map(call => call.args.path)).toEqual([IN_SRC])
    })

    it('should open it in the project the page names, by the same path', async () => {
      const { openings, cdd, drawio } = opened()
      await drawioPageOf(cdd, IN_SRC, OPENING, drawio)
      expect(openings.map(each => [each.path, each.opening.project])).toEqual([[IN_SRC, THERE]])
    })
  })

  describe('that lies outside every folder the session works in', () => {
    const refusing = () => cddAnswering({ 'session.read_file': () => { throw new Error("C:/Users/Public/plan.drawio is outside the session's roots") } })

    it("should be refused, saying the diagram is outside the session's roots", async () => {
      await expect(drawioPageOf(refusing().cdd, 'C:/Users/Public/plan.drawio', OPENING, viewer().drawio)).rejects.toThrow("C:/Users/Public/plan.drawio is outside the session's roots")
    })

    it('should not start the draw.io viewer', async () => {
      const { started, drawio } = viewer()
      await drawioPageOf(refusing().cdd, 'C:/Users/Public/plan.drawio', OPENING, drawio).catch(() => undefined)
      expect(started).toEqual([])
    })
  })
})
