import http from 'node:http';
import { describe, expect, it } from 'vitest';

import { KEEP_ALIVE_MS, keepConnectionsOpen } from './keep-alive';

describe('A server kept open for the page', () => {
  it('should keep an idle connection longer than the default 5 seconds, with the header time above it', () => {
    const server = http.createServer();
    keepConnectionsOpen(server);
    expect(server.keepAliveTimeout).toBe(KEEP_ALIVE_MS);
    expect(server.headersTimeout).toBeGreaterThan(server.keepAliveTimeout);
  });
});
