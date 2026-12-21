import path from 'node:path';
import { fileURLToPath } from 'node:url';
import express, { type NextFunction, type Request, type Response } from 'express';
import { WebSocketServer } from 'ws';

import { HELD_CALLS_PATH } from '@cdd/cdd-browser-api';
import { CddConnection, ProjectConnections } from '@cdd/cdd-connection';
import { BUILD_HEADER, CddCallRefused, CddRequestError, CUT_OFF_HEADER, cddProgressRoutes, type CddRoute } from '@cdd/cdd-shared';
import { chatRoutes } from '../../../harness/chat/web/generated/chat';
import { graphRoutes } from '../../../harness/graph/web/generated/graph';
import { paneRoutes } from '../../../harness/panes/web/generated/pane';
import { paneLayoutRoutes } from '../../../harness/panes/web/generated/pane-layout';
import { windowsRoutes } from '../../../harness/windows/web/generated/windows';
import { fileManagerRoutes } from '../../../space/session/files/web/generated/file-manager';
import { BDD_NODE_ROUTES } from '@practices/bdd/web/served';
import { CLEAN_ENGINEERING_NODE_ROUTES } from '@practices/clean_engineering/web/served';
import { DDD_NODE_ROUTES } from '@practices/ddd/web/served';
import { STORIES_NODE_ROUTES } from '@practices/stories/web/served';
import { UX_NODE_ROUTES } from '@practices/ux/web/served';
import { sessionsRoutes } from '../../../space/session/web/generated/sessions';
import ports from './ports.json';
import { DrawioViewer } from './server/drawio-viewer';
import { HeldCallsRelay, isPageOfThisMachine } from './server/held-calls';
import { ProjectFolderMissingError, connectionOf, filesRoutes, serveFiles, textOf } from './server/files-routes';
import { PageFiles } from './server/page-files';
import { SERVER_BUILD } from './server/server-build';
import { catchingUpKindOf, cutOffKindOf } from './server/cut-off';
import { keepConnectionsOpen } from './server/keep-alive';
import { isFromThisMachine } from './server/this-machine';
import { DRAWIO_PORT } from './shared/files/files-paths';
import { storyMapBuild, storyMapRoutes as storyUiRoutes } from '../story_ui/story-map-routes';
import { STORY_MAP_PAGE } from '../story_ui/story-map-page';

const here = path.dirname(fileURLToPath(import.meta.url));
const python = process.env.PYTHON || 'python';
const API_ROOT = '/api';
const BAD_REQUEST = 400;
const FORBIDDEN = 403;
const FAILED = 500;
// A call the cdd server cut off as it restarted: the page sends a read again once it is back.
const CUT_OFF = 503;
// The chat route the page needs: sending the chat that opened it (?chat=) each failure the page meets.
const CHAT_ROUTES = ['/chat/:chat/send'];
// What the guidance panel reads and changes of the sessions a person can open; the open one's own routes are the files'.
const SESSIONS_ROUTES = ['/sessions/show', '/sessions/open'];
// A read of a file (session.file) sends the path of every file the File Explorer lists, which for a session working on a
// whole repository runs well past Express's default 100 KB; under that limit Express refuses the read with 413.
const REPOSITORY_PATHS_BODY_LIMIT = '50mb';
// This file sits three folders below the repository's root, which the draw.io viewer runs from.
const repository = path.resolve(here, '..', '..', '..');

// One cdd server holds the graph. A route reaches it on the connection of the project the page names (?project=, sent
// as the project header), so the call works in the session open in that project, the one the board shows as active;
// a page naming none works on the project the explorer was started on (GRAPH_PROJECT, set by scripts/start.py).
const projects = new ProjectConnections(new CddConnection(process.env.GRAPH_PROJECT));

// A tool's refusal (CddCallRefused) is answered as the others are, so the page shows it where the call was made.
const REFUSALS = [CddRequestError, ProjectFolderMissingError, CddCallRefused];

// What a person pastes to an agent of a graph operation that failed: the operation, the folder it ran on, and what cdd
// answered. Any other failure is said in cdd's own words, since the page that shows it says what it was doing.
function diagnosis(route: CddRoute, request: Request, failure: unknown): string {
  const body = (request.body ?? {}) as Record<string, unknown>;
  const operation = route.path.split('/').pop()?.replace(/-/g, '_') ?? route.path;
  const database = String(body.database || body.folder || 'the loaded graph');
  return `I just encountered an error doing ${operation} on ${database}. Please diagnose and fix.\n\n${textOf(failure)}`;
}

async function answer(route: CddRoute, request: Request, response: Response): Promise<void> {
  try {
    response.json((await route.run(connectionOf(projects, request), request)) ?? null);
  } catch (failure) {
    const cutOff = cutOffKindOf(failure);
    if (cutOff) {
      response.status(CUT_OFF).setHeader(CUT_OFF_HEADER, '1').json({ error: textOf(failure), kind: cutOff });
      return;
    }
    const catchingUp = catchingUpKindOf(failure);
    if (catchingUp) {
      response.status(CUT_OFF).json({ error: textOf(failure), kind: catchingUp });
      return;
    }
    const status = REFUSALS.some((refusal) => failure instanceof refusal) ? BAD_REQUEST : FAILED;
    const isOfGraph = graphRoutes.some((each) => each.path === route.path);
    response.status(status).json({ error: textOf(failure), ...(isOfGraph ? { diagnosis: diagnosis(route, request, failure) } : {}) });
  }
}

// This server can delete a session's files and put words into a live chat, so only this machine's own page may reach it. A
// page of another site can post only a body that is no JSON without asking first, which this server never allows.
function onlyThisMachinesPage(request: Request, response: Response, next: NextFunction): void {
  const isForeignPost = request.method === 'POST' && !request.is('application/json');
  if (isFromThisMachine(request) && !isForeignPost) return next();
  response.status(FORBIDDEN).json({ error: 'Refused: this server answers only its own page on this machine.' });
}

// Every answer names the build of this server, so a page left open while app.open started it again from newer code
// learns that it runs the older build and says to reload (cdd-page-api.ts).
function namingTheBuild(_request: Request, response: Response, next: NextFunction): void {
  response.setHeader(BUILD_HEADER, SERVER_BUILD);
  next();
}

const app = express();
app.use(onlyThisMachinesPage);
app.use(namingTheBuild);
app.use(express.json({ limit: REPOSITORY_PATHS_BODY_LIMIT }));

// A failure answering a request the request can no longer be told of, as when the answer was half sent, is written
// to stderr whole, so it is seen where the server runs.
function unanswered(route: string, failure: unknown): void {
  console.error(`Error: the Graph web server could not answer ${route}:`, failure);
}

// The Stories nodes' own routes, so the explorer edits a story map node through its generated client, and the file
// manager's, which each node view's source field reads its file through.
const storiesRoutes = [...STORIES_NODE_ROUTES, ...fileManagerRoutes];
// The nodes of every other practice the Knowledge Graph edits through their generated clients: UX, DDD, Clean Engineering
// and BDD.
const practiceNodeRoutes = [...UX_NODE_ROUTES, ...DDD_NODE_ROUTES, ...CLEAN_ENGINEERING_NODE_ROUTES, ...BDD_NODE_ROUTES];
const panelRoutes = [...paneLayoutRoutes, ...paneRoutes, ...sessionsRoutes.filter((route) => SESSIONS_ROUTES.includes(route.path))];
const routes = [...graphRoutes, ...storiesRoutes, ...practiceNodeRoutes, ...windowsRoutes, ...cddProgressRoutes, ...panelRoutes, ...filesRoutes, ...chatRoutes.filter((route) => CHAT_ROUTES.includes(route.path))];
// The Story UI pane is the Story UI editor's own page, framed under the panel and served here, so its calls reach this
// server: every route it calls that the page's own routes do not already answer, such as the formats chosen for a fidelity.
const pageRoutes = new Set(routes.map((route) => route.path));
routes.push(...storyUiRoutes.filter((route) => !pageRoutes.has(route.path)));
for (const route of routes) {
  app.post(`${API_ROOT}${route.path}`, (request, response) => {
    answer(route, request, response).catch((failure) => unanswered(route.path, failure));
  });
}

const explorerUi = process.env.EXPLORER_UI_URL || `http://localhost:${ports.app[0]}`;
const port = Number(process.env.PORT || ports.web[0]);
serveFiles(app, { projects, drawio: new DrawioViewer(repository, python, process.env.DRAWIO_PORT ? Number(process.env.DRAWIO_PORT) : DRAWIO_PORT), opener: explorerUi, pageFiles: new PageFiles(express.static) });

app.use(STORY_MAP_PAGE, express.static(storyMapBuild));
app.get(`${STORY_MAP_PAGE}/*`, (_request, response) => {
  response.sendFile(path.join(storyMapBuild, 'index.html'));
});

app.get('/', (_request, response) => {
  response.redirect(302, explorerUi);
});

app.get('/ping', (_request, response) => {
  response.json({
    ok: true,
    ping: 'pong',
    service: 'graph_web',
    url: `http://127.0.0.1:${port}`,
    port,
  });
});

// A port another process holds is the usual reason the Graph does not start, often a Graph server another checkout
// started on its own (`npm run server`): say so in one line the chat bar shows, instead of a stack.
const listening = app.listen(port);
keepConnectionsOpen(listening);

// The socket a page holds its calls that wait for news on (HeldCallsChannel), so they take none of the connections a
// browser keeps to this server; each call it carries is posted to this server's own route. Only this machine's own page
// may open it, as for every call.
const heldCalls = new HeldCallsRelay((route, init) => fetch(`http://127.0.0.1:${port}${route}`, init));
const sockets = new WebSocketServer({ noServer: true });
listening.on('upgrade', (request, socket, head) => {
  if (request.url !== HELD_CALLS_PATH || !isFromThisMachine(request) || !isPageOfThisMachine(request.headers.origin)) {
    socket.destroy();
    return;
  }
  sockets.handleUpgrade(request, socket, head, (pageSocket) => heldCalls.serve(pageSocket));
});
listening.on('error', (failure: NodeJS.ErrnoException) => {
  const held = failure.code === 'EADDRINUSE' ? `port ${port} is held by another process, often another Graph server; stop it, or set PORT` : failure.message;
  console.error(`Error: the Graph web server did not start: ${held}`);
  process.exit(1);
});
