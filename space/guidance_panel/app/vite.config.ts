import type { IncomingMessage, ServerResponse } from 'node:http';
import { fileURLToPath } from 'node:url';
import react from '@vitejs/plugin-react';
import type { ViteDevServer } from 'vite';
import { defineConfig, type Plugin } from 'vitest/config';
// The app's ports, written once for this config, the web server, and the Python that reports and starts the app.
import ports from './ports.json';
import { servedByWeb } from './server/served-by-web';
import { SERVER_BUILD } from './server/server-build';
import { isFromThisMachine } from './server/this-machine';

const resolved = (path: string): string => fileURLToPath(new URL(path, import.meta.url));

// The generated graph classes and views sit in the install, outside this package, as do the views of the sessions and the
// panes beside their own classes, so they take React and Monaco from here.
const aliases = {
  '@cdd': resolved('../../../.claude/language-adapters/typescript'),
  '@comment-box': resolved('../../../harness/chat/app/comment-box'),
  '@graph-app': resolved('./knowledge-graph'),
  '@guidance-app': resolved('../../../harness/guidance/app'),
  '@panes-app': resolved('../../../harness/panes/app'),
  '@session-app': resolved('../../session/app'),
  '@session-practices': resolved('../../session/practices/app'),
  '@stories-client': resolved('../../../cdd_guidance/practices/stories/client'),
  '@ux-client': resolved('../../../cdd_guidance/practices/ux/client'),
  '@ddd-client': resolved('../../../cdd_guidance/practices/ddd/client'),
  '@clean-engineering-client': resolved('../../../cdd_guidance/practices/clean_engineering/client'),
  '@bdd-client': resolved('../../../cdd_guidance/practices/bdd/client'),
  react: resolved('./node_modules/react'),
  // The story tests of the page's stories sit in story_tests, outside this package, and take its test libraries from here.
  '@testing-library/react': resolved('./node_modules/@testing-library/react'),
  '@monaco-editor/react': resolved('./node_modules/@monaco-editor/react'),
};

// The ping a page or a script asks to learn the app answers: where it listens, as a page would reach it.
function pingAnswer(listening: ReturnType<NonNullable<ViteDevServer['httpServer']>['address']> | undefined): string {
  const heard = typeof listening === 'object' && listening ? listening.port : ports.app[0];
  const host = typeof listening === 'object' && listening ? listening.address : '127.0.0.1';
  const origin = host === '::1' || host === '::' ? `http://localhost:${heard}` : `http://127.0.0.1:${heard}`;
  return JSON.stringify({ ok: true, ping: 'pong', service: 'graph_app', url: origin, port: heard });
}

function ping(): Plugin {
  return {
    name: 'cdd-ping',
    configureServer(server) {
      server.middlewares.use('/ping', (req: IncomingMessage, res: ServerResponse, next: () => void) => {
        if (req.method !== 'GET' && req.method !== 'HEAD') {
          next();
          return;
        }
        res.statusCode = 200;
        res.setHeader('content-type', 'application/json');
        res.end(req.method === 'HEAD' ? undefined : pingAnswer(server.httpServer?.address()));
      });
    },
  };
}

// The page reaches a server that changes this person's files and chats, so only this machine is answered.
function onlyThisMachine(): Plugin {
  return {
    name: 'cdd-only-this-machine',
    configureServer(server) {
      server.middlewares.use((req: IncomingMessage, res: ServerResponse, next: () => void) => {
        if (isFromThisMachine(req)) return next();
        res.statusCode = 403;
        res.end('Refused: the guidance page answers only this machine.');
      });
    },
  };
}

export default defineConfig({
  plugins: [onlyThisMachine(), react(), ping()],
  resolve: { alias: aliases },
  // The build the page is served from, which page-api.ts holds each answer's build to (answer-headers.ts).
  define: { __CDD_PAGE_BUILD__: JSON.stringify(SERVER_BUILD) },
  test: {
    // The page's own specs, and the UI story tests in story_tests that its stories hold (*.story.ui.test.tsx; the Story UI's
    // *.story.ui.spec.ts there are Playwright's).
    include: ['**/*.{test,spec}.?(c|m)[jt]s?(x)', '../../../story_tests/**/*.story.ui.test.tsx'],
    environment: 'jsdom',
    // Node 26 makes its own localStorage, empty without a file, which hides jsdom's; the tests use jsdom's.
    poolOptions: { forks: { execArgv: ['--no-experimental-webstorage'] } },
  },
  server: {
    host: '::',
    port: ports.app[0],
    // The story tests in story_tests are served to the test run from the repository's top.
    fs: { allow: [resolved('../../..')] },
    proxy: servedByWeb(ports.web[0]),
  },
});
