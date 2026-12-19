// @vitest-environment node
import { describe, expect, it } from 'vitest'

import { HeldCallsRelay, isPageOfThisMachine, type PageSocket } from './held-calls'

// Card cde6a821b69f: the page holds each call of a @waits_for_news tool on one socket (HeldCallsChannel in
// cdd-browser-api.ts), which takes none of the six connections a browser keeps to this server. The server posts each call
// the socket carries to its own route, as the page would have, so the call is answered by the same route, refusals and
// cut-offs as every other, and sends the page the answer.

// A page's socket, as a spec drives it: what the page sends, what the server sent it back, and its closing.
class SocketOfPage implements PageSocket {
  readonly sent: Record<string, unknown>[] = []
  private heard: ((data: unknown) => void) | null = null
  private closed: (() => void) | null = null

  on(event: 'message' | 'close', listener: (data: unknown) => void): void {
    if (event === 'message') this.heard = listener
    else this.closed = listener as () => void
  }

  send(text: string): void {
    this.sent.push(JSON.parse(text))
  }

  pageSends(message: Record<string, unknown>): void {
    this.heard?.(Buffer.from(JSON.stringify(message)))
  }

  pageCloses(): void {
    this.closed?.()
  }
}

type Posted = { path: string; init: RequestInit }

// This server's own routes, as the relay posts to them: each post waits until the example answers it.
class OwnRoutes {
  readonly posted: Posted[] = []
  private readonly answers: ((response: Response) => void)[] = []
  readonly post = (path: string, init: RequestInit): Promise<Response> => {
    this.posted.push({ path, init })
    return new Promise((resolve, reject) => {
      this.answers.push(resolve)
      init.signal?.addEventListener('abort', () => reject(init.signal?.reason))
    })
  }

  answer(index: number, status: number, text: string): void {
    this.answers[index](new Response(text, { status, headers: { 'x-cdd-build': 'b1' } }))
  }
}

const settled = async (): Promise<void> => {
  for (let turn = 0; turn < 5; turn += 1) await new Promise(resolve => setImmediate(resolve))
}

const CALL = { id: 1, path: '/api/session/s/graph-changes-after', headers: { 'Content-Type': 'application/json', 'X-Cdd-Project': 'C:/dev/shop' }, body: '{"position":3}' }

describe('a page holding its calls on a socket to this server', () => {
  describe('with a call held', () => {
    it("should post it to this server's own route, as the page would have", async () => {
      const routes = new OwnRoutes()
      const socket = new SocketOfPage()
      new HeldCallsRelay(routes.post).serve(socket)
      socket.pageSends(CALL)
      await settled()
      expect([routes.posted[0].path, routes.posted[0].init.method, routes.posted[0].init.body, routes.posted[0].init.headers]).toEqual([CALL.path, 'POST', CALL.body, CALL.headers])
    })

    it('should send the page what the route answered, by the call it answers', async () => {
      const routes = new OwnRoutes()
      const socket = new SocketOfPage()
      new HeldCallsRelay(routes.post).serve(socket)
      socket.pageSends(CALL)
      await settled()
      routes.answer(0, 503, '{"kind":"ToolCallStopped"}')
      await settled()
      expect(socket.sent).toEqual([{ id: 1, status: 503, headers: { 'content-type': 'text/plain;charset=UTF-8', 'x-cdd-build': 'b1' }, text: '{"kind":"ToolCallStopped"}' }])
    })
  })

  describe('with a call the page let go of', () => {
    it('should let go of its post', async () => {
      const routes = new OwnRoutes()
      const socket = new SocketOfPage()
      new HeldCallsRelay(routes.post).serve(socket)
      socket.pageSends(CALL)
      await settled()
      socket.pageSends({ id: 1, letGo: true })
      expect(routes.posted[0].init.signal?.aborted).toBe(true)
    })

    it('should send the page nothing for it', async () => {
      const routes = new OwnRoutes()
      const socket = new SocketOfPage()
      new HeldCallsRelay(routes.post).serve(socket)
      socket.pageSends(CALL)
      await settled()
      socket.pageSends({ id: 1, letGo: true })
      await settled()
      expect(socket.sent).toEqual([])
    })
  })

  describe('that the page closed', () => {
    it('should let go of every post still out', async () => {
      const routes = new OwnRoutes()
      const socket = new SocketOfPage()
      new HeldCallsRelay(routes.post).serve(socket)
      socket.pageSends(CALL)
      socket.pageSends({ ...CALL, id: 2 })
      await settled()
      socket.pageCloses()
      expect(routes.posted.map(posted => posted.init.signal?.aborted)).toEqual([true, true])
    })
  })
})

describe('a socket opened to this server', () => {
  it.each(['http://127.0.0.1:6173', 'http://localhost:5173', 'http://[::1]:5173'])('should be taken from the page %s of this machine', origin => {
    expect(isPageOfThisMachine(origin)).toBe(true)
  })

  it.each(['https://example.com', 'http://127.0.0.1.example.com', '', 'null'])('should be refused from %s, which another site opened', origin => {
    expect(isPageOfThisMachine(origin)).toBe(false)
  })
})
