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
import { wholePageReload } from './server/whole-page-reload';

const resolved = (path: string): string => fileURLToPath(new URL(path, import.meta.url));

// The panes of this page, each a folder of its own beside this one in panel/apps, built, served and tested as part of it.
const PANES = ['../node_editor', '../content_viewer', '../file_explorer', '../knowledge_graph'];

// The generated graph classes and views sit in the install, and each practice's in its web package, outside this package,
// as do the views of the sessions, the panes beside their own classes and this page's panes in panel/apps, so they take
// React, Monaco and the page's other packages from here, and a pane reaches what the page shares by @guidance-panel.
const aliases = {
  '@guidance-panel': resolved('../guidance_panel'),
  '@cdd': resolved('../../../.claude/language-adapters/typescript'),
  '@practices': resolved('../../../cdd_guidance/practices'),
  '@comment-box': resolved('../../../harness/chat/web/comment-box'),
  '@guidance-web': resolved('../../../harness/guidance/web'),
  '@panes-web': resolved('../../../harness/panes/web'),
  '@session-web': resolved('../../../space/session/web'),
  '@session-practices-web': resolved('../../../space/session/practices/web'),
  react: resolved('./node_modules/react'),
  // The story tests of the page's stories sit in story_tests, outside this package, and take its test libraries from here.
  '@testing-library/react': resolved('./node_modules/@testing-library/react'),
  '@monaco-editor/react': resolved('./node_modules/@monaco-editor/react'),
  '@testing-library/user-event': resolved('./node_modules/@testing-library/user-event'),
  'monaco-editor': resolved('./node_modules/monaco-editor'),
  dompurify: resolved('./node_modules/dompurify'),
  marked: resolved('./node_modules/marked'),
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
  plugins: [onlyThisMachine(), react(), ping(), wholePageReload()],
  resolve: { alias: aliases },
  // The build the page is served from, which the page api holds each answer's build to (page-api.ts, BUILD_HEADER in cdd-shared.ts).
  define: { __CDD_PAGE_BUILD__: JSON.stringify(SERVER_BUILD) },
  test: {
    // The page's own specs, its panes', and the UI story tests in story_tests that its stories hold (*.story.ui.test.tsx; the
    // Story UI's *.story.ui.spec.ts there are Playwright's).
    include: [
      '**/*.{test,spec}.?(c|m)[jt]s?(x)',
      ...PANES.map(pane => `${pane}/**/*.{test,spec}.?(c|m)[jt]s?(x)`),
      '../../../story_tests/**/*.story.ui.test.tsx',
      // The base templates' own tests, beside what each tests, run against the files the install writes from them.
      '../../../harness/installation/templates/typescript/**/*.{test,spec}.?(c|m)[jt]s?(x)',
    ],
    environment: 'jsdom',
    // A page's calls that wait for news go on a socket, which the specs answer through the fetches they answer.
    setupFiles: ['./held-calls-socket-for-tests.ts'],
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
