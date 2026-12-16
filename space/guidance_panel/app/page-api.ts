import { PROJECT_HEADER, projectOfPage, type CddApi } from '@cdd/cdd-shared';

const API_ROOT = '/api';

type Failure = { error?: string; diagnosis?: string };

class PageCallFailure extends Error {
  constructor(diagnosis: string) {
    super(diagnosis);
    this.name = 'PageCallFailure';
  }
}

// The app whose pages this folder builds: the Graph app, the master app of every CDD UI (harness/graph/graph_app.py).
const GRAPH_APP = 'Graph';

// How the page's app is started again when its server is gone: opening the app starts its server.
const startedAgain = (app: string): string =>
  `If its server is not running, open the ${app} app again (the app.open tool with app "${app}"), which starts it, then reload this page.`;

const pageAddress = (): string => globalThis.location?.origin ?? "this page's address";

// A read sent once more and still unanswered, because the app's server is not running, as when the cdd server that started
// it was ended with its whole process tree: the page says which server is gone and how to start it, where the browser says
// only "Failed to fetch".
class ServerNotRunning extends PageCallFailure {
  constructor(app: string, path: string, unanswered: TypeError) {
    super(
      `The ${app} app's server at ${pageAddress()} did not answer ${path}: it is not running. ` +
        `Open the ${app} app again (the app.open tool with app "${app}"), which starts its server, then reload this page. (${unanswered.message})`,
    );
  }
}

// A call sent once whose answer never came: the server may have stopped, or the connection closed after it ran the call,
// so the page cannot tell whether an edit was made, and says to check before sending it again rather than make it twice.
class CallUnanswered extends PageCallFailure {
  constructor(app: string, path: string, unanswered: TypeError) {
    super(
      `The ${app} app's server at ${pageAddress()} did not answer ${path}, so it may or may not have run: check whether its change ` +
        `was made before sending it again. ${startedAgain(app)} (${unanswered.message})`,
    );
  }
}

// Every call the page and its panes make to their server. The page shows a failure where the operation that met it was
// started, so a failed call throws its diagnosis instead of answering null.
// Every call names the project the page is open on, a checkout, so it works in the session open there.
// The reads the page sends, which change nothing, so each is safe to send again: one that got no answer is sent once more,
// as a browser does for a GET, and a second silence means the server is not running. Every other call may change
// something, so one with no answer is never sent again.
// The page's server answers these itself, with no tool behind them.
const PAGE_SERVER_READS = ['/cdd/progress', '/page-files'];
// The routes of the tools the server marks @idempotent that the page sends, each named as its tool is, toolset first and
// operation last; a :name stands for one part of the path, such as the session's name. The generated routes carry no
// mark of which are reads, so they are listed here, and mcp_host_calls_spec.py holds this list to the server's marks.
const READ_ROUTES = [
  '/graph/correction-prompt',
  '/graph/editable-facts',
  '/graph/explorer-branch',
  '/graph/explorer-trees',
  '/graph/filter-choices',
  '/graph/inventory',
  '/graph/load-practice-roots',
  '/graph/overlay-of',
  '/graph/practice-names',
  '/graph/return-nodes',
  '/graph/source',
  '/pane-layout/show',
  '/windows/since',
  '/sessions/current',
  '/sessions/show',
  '/session/:session/all-files',
  '/session/:session/area-nodes',
  '/session/:session/areas',
  '/session/:session/file',
  '/session/:session/file-nodes',
  '/session/:session/graph-branch',
  '/session/:session/graph-filter',
  '/session/:session/graph-filter-choices',
  '/session/:session/graph-fix-prompt',
  '/session/:session/graph-members',
  '/session/:session/graph-node-ranges',
  '/session/:session/graph-trees',
  '/session/:session/guidance-selection',
  '/session/:session/guidance-selection-after',
  '/session/:session/hand-edit-refusal',
  '/session/:session/list-cdrs',
  '/session/:session/matching-nodes',
  '/session/:session/read-file',
  '/session/:session/read-loop',
  '/session/:session/show',
  '/file-comments/:session/about',
  '/file-comments/:session/on',
  '/file-comments/:session/show',
  '/format-alignment/:session/diagnose-alignment',
  '/fidelity-progress/:ticket/:fidelity/files',
  '/fidelity-progress/:ticket/:fidelity/help',
  '/fidelity-progress/:ticket/:fidelity/report',
  '/ticket/:ticket/fidelity-files',
  '/ticket/:ticket/files-under-workpath',
  '/ticket/:ticket/violations-of',
  '/ticket/:ticket/overlay-choices',
  '/failure/describe',
  '/failure-fix/of',
  '/fix-sending/show',
];
const READS = [...PAGE_SERVER_READS, ...READ_ROUTES].map((route) => new RegExp(`^${route.replace(/:[^/]+/g, '[^/]+')}$`));
const isRead = (path: string): boolean => READS.some((read) => read.test(path));

export class PageApi implements CddApi {
  private openProject: string;

  // app is the label of the app the page belongs to, which its failures name.
  constructor(project: string = projectOfPage(), private readonly app: string = GRAPH_APP) {
    this.openProject = project;
  }

  get project(): string {
    return this.openProject;
  }

  // Names another checkout in every call from now on, as when the person opens a session that works in a checkout of its
  // own; the page's address follows, so a reload opens the same one.
  openOn(project: string): void {
    this.openProject = project;
    const address = new URL(window.location.href);
    address.searchParams.set('project', project);
    window.history.replaceState(null, '', address);
  }

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    const response = await this.sent(path, body);
    const raw = await response.text();
    if (!raw.trim()) {
      throw new PageCallFailure(
        `Empty response from ${path} (HTTP ${response.status}). The server may have restarted during a long load — try Reload working copy.`,
      );
    }
    const answer = this.parsed(path, response.status, raw);
    if (!response.ok) {
      const failure = (answer ?? {}) as Failure;
      throw new PageCallFailure(failure.diagnosis || failure.error || `${path} failed (HTTP ${response.status})`);
    }
    return answer as Result | null;
  }

  // A read that got no answer, because the server closed the idle connection as it was sent, is sent once more, as a
  // browser does for a GET; a second silence is the failure. Only a read is sent again: an edit whose answer was lost may
  // already have run, and running it twice would make the change twice.
  private async sent(path: string, body: Record<string, unknown>): Promise<Response> {
    const send = (): Promise<Response> =>
      fetch(`${API_ROOT}${path}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...(this.project ? { [PROJECT_HEADER]: this.project } : {}) },
        body: JSON.stringify(body),
      });
    try {
      return await send();
    } catch (unanswered) {
      if (!(unanswered instanceof TypeError)) throw unanswered;
      if (!isRead(path)) throw new CallUnanswered(this.app, path, unanswered);
      return send().catch((again: unknown) => {
        throw again instanceof TypeError ? new ServerNotRunning(this.app, path, again) : again;
      });
    }
  }

  private parsed(path: string, status: number, raw: string): unknown {
    try {
      return JSON.parse(raw);
    } catch (cause) {
      const detail = cause instanceof Error ? cause.message : String(cause);
      throw new PageCallFailure(`Invalid JSON from ${path} (HTTP ${status}): ${detail}`);
    }
  }
}

// The page's one way to its server, shared by the panel and every pane.
export const pageApi = new PageApi();
