import type { HeldCallAnswered, HeldCallLetGo, HeldCallSent } from '@cdd/cdd-browser-api'

// A page's socket to this server, as the ws package's WebSocket is one.
export interface PageSocket {
  on(event: 'message', listener: (data: unknown) => void): void
  on(event: 'close', listener: () => void): void
  send(text: string): void
}

// How the relay reaches this server's own routes: a POST to the route's path.
export type OwnRoute = (path: string, init: RequestInit) => Promise<Response>

// The calls a page holds open on its one socket (HeldCallsChannel in cdd-browser-api.ts), each posted to this server's
// own route as the page would have posted it, so it is answered by the same route, refusals and cut-offs as every other
// call, and its answer sent back on the socket. A held call takes one of the six connections a browser keeps to a
// server for its whole wait, and three tabs' held calls took all six (card cde6a821b69f); a socket takes none of them.
export class HeldCallsRelay {
  constructor(private readonly ownRoute: OwnRoute) {}

  // Serves one page's socket until it closes, when every call it still holds is let go of.
  serve(socket: PageSocket): void {
    const out = new Map<number, AbortController>()
    socket.on('message', data => {
      const message = JSON.parse(String(data)) as HeldCallSent | HeldCallLetGo
      if ('letGo' in message) {
        out.get(message.id)?.abort()
        out.delete(message.id)
        return
      }
      const letGo = new AbortController()
      out.set(message.id, letGo)
      void this.answered(message, letGo.signal).then(answer => {
        if (letGo.signal.aborted) return
        out.delete(message.id)
        socket.send(JSON.stringify(answer))
      }, () => out.delete(message.id))
    })
    socket.on('close', () => {
      for (const letGo of out.values()) letGo.abort()
      out.clear()
    })
  }

  private async answered(call: HeldCallSent, signal: AbortSignal): Promise<HeldCallAnswered> {
    const response = await this.ownRoute(call.path, { method: 'POST', headers: call.headers, body: call.body, signal })
    return { id: call.id, status: response.status, headers: Object.fromEntries(response.headers.entries()), text: await response.text() }
  }
}

const PAGE_HOSTS = ['127.0.0.1', 'localhost', '[::1]']

// Whether a socket was opened by a page this machine serves: a browser lets any site open a socket to this machine,
// with no question asked first as for a call, and names the site it was opened from in Origin, which a page of another
// site cannot change.
export function isPageOfThisMachine(origin: string | undefined): boolean {
  if (!origin || !URL.canParse(origin)) return false
  const page = new URL(origin)
  return page.protocol.startsWith('http') && PAGE_HOSTS.includes(page.hostname)
}
