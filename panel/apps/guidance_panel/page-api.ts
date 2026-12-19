import { HeldCallsChannel } from '@cdd/cdd-browser-api';
import { PageApi } from '@cdd/cdd-page-api';

// The build the page was served from: vite writes the build of the server it serves the page with into the page
// (__CDD_PAGE_BUILD__, vite.config.ts), which the page api holds each answer's build to.
declare const __CDD_PAGE_BUILD__: string | undefined;
const PAGE_BUILD: string = typeof __CDD_PAGE_BUILD__ === 'string' ? __CDD_PAGE_BUILD__ : '';

// The app whose pages this folder builds: the Graph app, the master app of every CDD UI (harness/graph/graph_app.py).
const GRAPH_APP = 'Graph';

// The reads the page's server (server.ts) answers itself, with no tool behind them.
const PAGE_SERVER_READS = ['/cdd/progress', '/page-files'];

// The page's one way to its server, shared by the panel and every pane: the calls it holds open until there is news go
// on one socket of the page's own, so they never hold the connections every other call of every tab of it needs.
export const pageApi = new PageApi({ app: GRAPH_APP, build: PAGE_BUILD, ownReads: PAGE_SERVER_READS, send: new HeldCallsChannel().send });
