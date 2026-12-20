import { describe, expect, it } from 'vitest'

import type { CddApi } from '@cdd/cdd-shared'
import type { AppData } from '../../../../../../harness/apps/web/generated/app'

import { BoardStore } from '../shared/board-store'
import { EditorAppClient } from './editor-app-client'
import { PageFailures } from './page-failures'

const PROJECT = 'C:/dev/checkout-flow'
// The project the board shows, whose .sessions folder holds each ticket's session.json.
const BOARD_PROJECT = 'C:/dev/shop'
const SERVER = { folder: 'space/kanban/app', command: ['node', '--import', 'tsx', 'packages/session-board/serve.ts'] }
// An app running on port, as Python's app.open answers it, with no server of an earlier start left running.
const running = (label: string, port: number, url: string): AppData => ({ label, status: 'running', port, url, server: SERVER, left_running: null })
// The Story UI editor as BoardFidelity.editor sends it for the Stories story-map row.
const STORY_UI = running('Story UI', 8778, 'http://127.0.0.1:8778/story-map')
const GRAPH = running('Graph', 5173, 'http://127.0.0.1:5173/')

// What Python's app.open answers for an app, as the generated client posts it.
const answering = (app: AppData, status: AppData['status']): { api: CddApi; posted: string[] } => {
  const posted: string[] = []
  const api: CddApi = {
    post: async <Result>(path: string) => {
      posted.push(path)
      return { ...app, status } as unknown as Result
    },
  }
  return { api, posted }
}

async function opened(app: AppData, status: AppData['status'], open: (client: EditorAppClient) => Promise<void>) {
  const windows: string[] = []
  const store = new BoardStore()
  const { api, posted } = answering(app, status)
  await open(new EditorAppClient(new PageFailures(store, fetch, ''), api, () => BOARD_PROJECT, url => windows.push(url)))
  return { posted, windows, toasts: store.state.toasts.map(toast => toast.text) }
}

// The story-map row's editor widget opens the Story UI editor on the ticket's worktree, where the ticket's session is
// the open one, so the editor shows the ticket's story map.
describe('Open Story UI On Ticket Scope', () => {
  const fromRow = (client: EditorAppClient) => client.openOn(client.editorOf(STORY_UI), PROJECT)

  describe('with the Story UI editor running', () => {
    it("should open the Story UI editor's page on the ticket's worktree", async () => {
      const { posted, windows } = await opened(STORY_UI, 'running', fromRow)
      expect([posted, windows]).toEqual([['/app/Story%20UI/open'], ['http://127.0.0.1:8778/story-map?project=C%3A%2Fdev%2Fcheckout-flow']])
    })
  })

  // (S) Refactor Story UI App To Web Domain Access: the editor names the ticket's chat, whose file viewer shows a story's
  // acceptance tests.
  describe("on a ticket with a chat", () => {
    it("should name the ticket's chat in the Story UI editor's page link", async () => {
      const { windows } = await opened(STORY_UI, 'running', client => client.openOn(client.editorOf(STORY_UI), PROJECT, 'ad6c04ab-chat'))
      expect(windows).toEqual(['http://127.0.0.1:8778/story-map?project=C%3A%2Fdev%2Fcheckout-flow&chat=ad6c04ab-chat'])
    })
  })

  describe('with the Story UI editor not running', () => {
    it("should open nothing and say to open it from the chat bar's status row", async () => {
      const { windows, toasts } = await opened(STORY_UI, 'not running', fromRow)
      expect([windows, toasts]).toEqual([[], ["The Story UI app is not running: open it from the chat bar's status row, which starts it for that chat."]])
    })
  })
})

// A ticket's graph widget, or the board header, opens the Graph app on a project, so the graph shows the session open there.
describe('Filter Knowledge Graph To Ticket Scope', () => {
  const fromWidget = (client: EditorAppClient) => client.openOn(client.graph, PROJECT)

  describe('with the Graph app running', () => {
    it("should open its page on the ticket's worktree", async () => {
      const { posted, windows } = await opened(GRAPH, 'running', fromWidget)
      expect([posted, windows]).toEqual([['/app/Graph/open'], ['http://127.0.0.1:5173/?project=C%3A%2Fdev%2Fcheckout-flow']])
    })
  })

  describe('with the Graph app not running', () => {
    it("should open nothing and say to open it from the chat bar's status row", async () => {
      const { windows, toasts } = await opened(GRAPH, 'not running', fromWidget)
      expect([windows, toasts]).toEqual([[], ["The Graph app is not running: open it from the chat bar's status row, which starts it for that chat."]])
    })
  })
})

// The board shows no file itself: every link to a ticket's files opens the guidance page on its session (proposal 24).
describe("Open A Ticket's Files In The Guidance Page", () => {
  const TICKET = { name: 'checkout-flow', workingChat: { id: 'chat-7' } }
  const PANES = 'file-explorer,content-viewer'
  const query = (windows: string[]) => Object.fromEntries(new URL(windows[0]!).searchParams)

  describe("with the ticket's files asked for", () => {
    it("should open the page on the ticket's session with both file panes on, in the board's project, for its chat", async () => {
      const { posted, windows } = await opened(GRAPH, 'running', client => client.openFilesOn(TICKET))
      expect([posted, query(windows)]).toEqual([['/app/Graph/open'], { project: BOARD_PROJECT, chat: 'chat-7', session: 'checkout-flow', panes: PANES }])
    })
  })

  describe("with a violation's place asked for", () => {
    it('should open its file at its line', async () => {
      const { windows } = await opened(GRAPH, 'running', client => client.openFilesOn(TICKET, { file: 'src/order.py', line: 42 }))
      expect([query(windows).file, query(windows).line]).toEqual(['src/order.py', '42'])
    })
  })

  describe('with the handoff in the session folder asked for', () => {
    it("should open the handoff on the ticket's session", async () => {
      const { windows } = await opened(GRAPH, 'running', client => client.openFilesOn(TICKET, { file: '.sessions/checkout-flow/handoff.md' }))
      expect([query(windows).session, query(windows).file, query(windows).line]).toEqual(['checkout-flow', '.sessions/checkout-flow/handoff.md', undefined])
    })
  })

  describe('with the Graph app not running', () => {
    it("should open nothing and say to open it from the chat bar's status row", async () => {
      const { windows, toasts } = await opened(GRAPH, 'not running', client => client.openFilesOn(TICKET))
      expect([windows, toasts]).toEqual([[], ["The Graph app is not running: open it from the chat bar's status row, which starts it for that chat."]])
    })
  })
})
