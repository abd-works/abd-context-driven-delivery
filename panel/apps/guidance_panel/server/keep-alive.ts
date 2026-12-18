import type { Server } from 'node:http';

// How long a server keeps an idle connection open. Node's default is 5 s, and a request sent just as a connection closes
// fails with "Failed to fetch" in the browser (a POST is not retried by it) and "socket hang up" in the proxy between
// the page's server and the web server. Longer than any client keeps a connection idle, so the client closes first.
export const KEEP_ALIVE_MS = 120_000;

// headersTimeout stays above the keep-alive time, as Node requires, or the server closes connections before it.
export function keepConnectionsOpen(server: Server): void {
  server.keepAliveTimeout = KEEP_ALIVE_MS;
  server.headersTimeout = KEEP_ALIVE_MS + 5_000;
}
