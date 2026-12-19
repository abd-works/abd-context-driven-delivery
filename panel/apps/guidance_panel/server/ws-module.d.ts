// The part of the ws package (a dependency of this page's server, which ships no types of its own) the server uses to
// take the socket a page holds its calls that wait for news on (held-calls.ts).
declare module 'ws' {
  import type { IncomingMessage } from 'node:http'
  import type { Duplex } from 'node:stream'

  export class WebSocket {
    on(event: 'message', listener: (data: unknown) => void): void
    on(event: 'close', listener: () => void): void
    send(text: string): void
  }

  export class WebSocketServer {
    constructor(options: { noServer: true })
    handleUpgrade(request: IncomingMessage, socket: Duplex, head: Buffer, done: (socket: WebSocket) => void): void
  }
}
