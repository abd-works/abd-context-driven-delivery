import type { IncomingMessage } from 'node:http'

const THIS_MACHINE = ['127.0.0.1', '::1', '::ffff:127.0.0.1']
const LOCAL_NAMES = ['localhost', '127.0.0.1', '[::1]']

// Whether a request comes from this machine and asks for it by a name of its own: a site that points its own domain at
// 127.0.0.1 asks by that domain's name, and another machine on the network comes from its own address.
export function isFromThisMachine(request: Pick<IncomingMessage, 'headers'> & { socket: { remoteAddress?: string } }): boolean {
  const name = (request.headers.host ?? '').replace(/:\d+$/, '')
  return THIS_MACHINE.includes(request.socket.remoteAddress ?? '') && LOCAL_NAMES.includes(name)
}
