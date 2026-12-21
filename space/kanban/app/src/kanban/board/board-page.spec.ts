import { createElement } from 'react'
import { renderToString } from 'react-dom/server'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { BoardData } from '../../../../web/generated/board'

import { BoardPage } from './board-page'
import { BoardPageView, UnreadableBandView } from './board-page-view'

// A cdd server that has not answered yet: every request the page sends stays pending, and each one is counted.
function slowServer() {
  const asked: string[] = []
  const send = (path: string) => {
    asked.push(path)
    return new Promise<Response>(() => undefined)
  }
  return { asked, send }
}

describe('Board Page', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  // A slow cdd server answers no wait yet: the page holds one call on each thing it waits on and asks for nothing else.
  describe('that waits on a cdd server that answers slowly', () => {
    it('should hold one wait on the board and one on where messages go, and ask for nothing else', () => {
      const server = slowServer()
      const stop = new BoardPage(server.send).start()
      vi.advanceTimersByTime(20_000)
      stop()
      expect(server.asked).toEqual(['/api/board/show-after', '/api/fix-sending/show-after'])
    })
  })

  // A page left open in a tab nobody looks at holds its first wait on the board, and none after it until it is shown, so
  // several such tabs pile no reads on the cdd server.
  describe('that is open in a tab nobody is looking at', () => {
    afterEach(() => vi.unstubAllGlobals())

    function answeringServer() {
      const asked: string[] = []
      const send = (path: string) => {
        asked.push(path)
        return Promise.resolve(new Response('null', { status: 200 }))
      }
      return { asked, send }
    }

    it('should hold no wait on the board after its first until the tab is shown', async () => {
      vi.stubGlobal('document', { visibilityState: 'hidden', addEventListener: () => undefined, removeEventListener: () => undefined })
      const server = answeringServer()
      const stop = new BoardPage(server.send).start()
      await vi.advanceTimersByTimeAsync(20_000)
      stop()
      expect(server.asked.filter(path => path.includes('board/show'))).toEqual(['/api/board/show-after'])
    })

    it('should read the board at once when the tab is shown again', async () => {
      const listeners: (() => void)[] = []
      const page = { visibilityState: 'hidden', shown: () => listeners.forEach(shown => shown()), addEventListener: (_: string, shown: () => void) => void listeners.push(shown), removeEventListener: () => undefined }
      vi.stubGlobal('document', page)
      const server = answeringServer()
      const stop = new BoardPage(server.send).start()
      page.visibilityState = 'visible'
      page.shown()
      await vi.advanceTimersByTimeAsync(0)
      stop()
      expect(server.asked.some(path => path.includes('board/show'))).toBe(true)
    })
  })

  // Card 3950cfa1e48b: an idle page read the board and the chosen chat's messages every 2 s and where messages go every
  // 500 ms, about 210 calls a minute; it holds one wait on each instead, each answered unchanged after 25 s.
  describe('that sits still for a minute with a chat chosen', () => {
    it('should make these calls and no others', async () => {
      const server = stillServer()
      const stop = new BoardPage(server.send, '').start()
      await vi.advanceTimersByTimeAsync(60_000)
      stop()
      expect(server.counted()).toEqual({ '/': 3, '/api/board/show-after': 4, '/api/chat/billing-chat/messages-after': 4, '/api/fix-sending/show-after': 4 })
    })
  })

  // The views read the board many times in one render, so one read of the board is one tree of clients, made once.
  describe('that has read one board', () => {
    function readPage(): BoardPage {
      const page = new BoardPage(slowServer().send)
      page.store.change({ board: boardRead() })
      return page
    }

    it('should answer the same board while the board read is unchanged', () => {
      const page = readPage()
      expect(page.board).toBe(page.board)
    })

    it('should answer a new board once the board is read again', () => {
      const page = readPage()
      const before = page.board
      page.store.change({ board: boardRead() })
      expect(page.board).not.toBe(before)
    })

    it('should answer the same practice each time it is named', () => {
      const page = readPage()
      expect(page.board.practiceNamed('stories')).toBe(page.board.practiceNamed('stories'))
    })

    it('should answer the same ticket each time it is listed', () => {
      const page = readPage()
      expect(page.board.tickets[0]).toBe(page.board.tickets[0])
    })

    it("should answer the same progress each time a ticket's fidelity is named", () => {
      const ticket = readPage().board.tickets[0]!
      expect(ticket.work.progressNamed('stories-story-map')).toBe(ticket.work.progressNamed('stories-story-map'))
    })
  })
})

// Refactor Kanban Board To Web Domain Access: a board whose cdd server is down says so instead of drawing old state.
describe('Refactor Kanban Board To Web Domain Access', () => {
  describe('A board whose cdd server is down says so instead of drawing old state', () => {
    function drawnWithCddDown(): string {
      const page = new BoardPage(slowServer().send)
      page.store.change({ board: boardRead(), serverFailure: 'The cdd server is not connected: connect.py failed' })
      return renderToString(createElement(BoardPageView, { page }))
    }

    it('should say the cdd server is not answering and how to start it', () => {
      expect(drawnWithCddDown()).toContain('The cdd server is not answering: start it again with /cdd-restart in a chat')
    })

    it('should show no column as current', () => {
      expect(drawnWithCddDown()).not.toContain('IN PROGRESS')
    })

    it("should show none of the last read's tickets", () => {
      expect(drawnWithCddDown()).not.toContain('Sign up')
    })
  })
})

// Display Board, "Show the other tickets when one ticket's session file does not read": board.show answers, in
// unreadable, each session.json it could not read with what is wrong in it. That the other tickets show beside the
// notice is the browser story test's (show-tickets-on-board.story.ui.spec.ts).
describe('Display Board', () => {
  describe("with one ticket's session file that does not read", () => {
    const UNREADABLE = { file: '.sessions/broken/session.json', error: 'C:/shop/.sessions/broken/session.json is not a readable JSON object (Expecting property name enclosed in double quotes: line 1 column 2 (char 1))' }
    const drawn = (): string => renderToString(createElement(UnreadableBandView, { files: [UNREADABLE] }))

    it('should name the file it could not read', () => {
      expect(drawn()).toContain('.sessions/broken/session.json was not read')
    })

    it('should say what is wrong in it', () => {
      expect(drawn()).toContain('is not a readable JSON object (Expecting property name enclosed in double quotes: line 1 column 2 (char 1))')
    })
  })
})

// One board read as Python sends it, cut down to what the page's clients read: one stage holding one ticket with one
// fidelity's progress, and one practice.
function boardRead(): BoardData {
  const progress = { fidelity: { slug: 'stories-story-map' }, stage: { name: 'Discovery' }, state: 'not_started', is_enabled: true }
  const ticket = { name: 'sign-up', title: 'Sign up', column: { name: 'Discovery' }, progress: [progress], stage_work: [], next: null }
  const practice = { practice: { key: 'stories' }, short_name: 'Stories', colour: '#000', editor: null }
  return {
    project: 'shop',
    practices: [practice],
    fidelities: [{ fidelity: { slug: 'stories-story-map' }, practice: { key: 'stories' }, label: 'Story map', skill: '/x' }],
    open_tickets: [],
    active: null,
    columns: [{ name: 'Discovery', kind: 'stage', in_progress: [ticket], done: [] }],
  } as unknown as BoardData
}

// A server nothing changes on: a wait that names the version it reads as is answered unchanged after 25 s, or let go of
// when the page stops; one naming any other version is answered at once; the page's index answers its build.
function stillServer() {
  const asked: string[] = []
  const VERSION = 7
  const WAIT_MILLISECONDS = 25_000
  const chat = { id: 'billing-chat', name: 'Billing', is_busy: false, folder: '' }
  const answers: Record<string, unknown> = {
    '/api/board/show-after': { ...boardRead(), version: VERSION },
    '/api/fix-sending/show-after': { chat, chats: [chat], sends_directly: false, version: VERSION },
    '/api/chat/billing-chat/messages-after': { messages: [], version: VERSION },
  }
  const send = (path: string, init: RequestInit = {}): Promise<Response> => {
    asked.push(path)
    if (path === '/') return Promise.resolve(new Response('<script src="/assets/index-1.js"></script>', { status: 200 }))
    const answer = new Response(JSON.stringify(answers[path] ?? null), { status: 200 })
    const { version } = JSON.parse(String(init.body ?? '{}')) as { version?: number }
    if (version !== VERSION) return Promise.resolve(answer)
    return new Promise<Response>((resolve, reject) => {
      const answered = setTimeout(() => resolve(answer), WAIT_MILLISECONDS)
      init.signal?.addEventListener('abort', () => {
        clearTimeout(answered)
        reject(init.signal?.reason)
      })
    })
  }
  const counted = (): Record<string, number> => Object.fromEntries([...new Set(asked)].sort().map(path => [path, asked.filter(each => each === path).length]))
  return { send, counted }
}
