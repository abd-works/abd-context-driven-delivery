import { CddCallRefused, PROJECT_HEADER, projectOfPage, type CddApi } from '@cdd/cdd-shared';

import { BUILD_HEADER, CUT_OFF_HEADER, PAGE_BUILD } from './answer-headers';

const API_ROOT = '/api';
// What the page's server answers a call it refused with (server.ts): the request, or the tool, would not take it.
const REFUSED = 400;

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

// The waits between the sends of a read that got no answer, in milliseconds: the first is sent again at once, as when the
// server closed an idle connection, and the rest wait out a restart, as app.open stops the app's server and starts it
// again, which takes a few seconds; about 8 seconds in all, so a server that is not coming back is said within 10.
export const RESTART_WAITS_MS = [0, 250, 500, 750, 1000, 1500, 2000, 2000];

const paused = (ms: number): Promise<void> => new Promise((resume) => setTimeout(resume, ms));

// What a page says once a newer build of its server answers it: the page still runs the older build's code, which may
// call routes the newer one changed, so only a reload makes the two agree.
export const serverUpdated = (app: string): string => `The ${app} app was updated: reload this page`;

// A read sent again through a server restart and still unanswered, because the app's server is not running, as when the cdd server that started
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
// An answer the web server marks as cut off by the cdd server's restart (answer-headers.ts).
const isCutOff = (response: Response): boolean => Boolean(response.headers?.get(CUT_OFF_HEADER));

// build is the build of the server the page was loaded from (answer-headers.ts); pause waits between the sends of a read.
export type PageApiOptions = { build?: string; pause?: (ms: number) => Promise<void> };

export class PageApi implements CddApi {
  private openProject: string;
  private readonly build: string;
  private readonly pause: (ms: number) => Promise<void>;
  // Whether a server of another build answered, and who is told so; each is told once.
  private isServerUpdated = false;
  private readonly updatedListeners = new Set<(notice: string) => void>();

  // app is the label of the app the page belongs to, which its failures name.
  constructor(project: string = projectOfPage(), private readonly app: string = GRAPH_APP, { build = PAGE_BUILD, pause = paused }: PageApiOptions = {}) {
    this.openProject = project;
    this.build = build;
    this.pause = pause;
  }

  // Tells listener, once, that a newer build of the page's server answers, at once when one already has; answers how to stop listening.
  onServerUpdated(listener: (notice: string) => void): () => void {
    if (this.isServerUpdated) {
      listener(serverUpdated(this.app));
      return () => undefined;
    }
    this.updatedListeners.add(listener);
    return () => this.updatedListeners.delete(listener);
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
    this.heardBuildOf(response);
    const raw = await response.text();
    if (!raw.trim()) {
      throw new PageCallFailure(
        `Empty response from ${path} (HTTP ${response.status}). The server may have restarted during a long load — try Reload working copy.`,
      );
    }
    const answer = this.parsed(path, response.status, raw);
    if (!response.ok) {
      const failure = (answer ?? {}) as Failure;
      // The server answers a call it refused with 400 and the refusal's words, which are the call's answer: a node view's
      // form shows them, where a failure goes on to the failure pane (issue 266).
      if (response.status === REFUSED && failure.error) throw new CddCallRefused(failure.error);
      throw new PageCallFailure(failure.diagnosis || failure.error || `${path} failed (HTTP ${response.status})`);
    }
    return answer as Result | null;
  }

  // A server that names a build other than the page's was started again from newer code while the page stayed open.
  // A page served with no build named (tests, a page built without the define) or a server that names none says nothing.
  private heardBuildOf(response: Response): void {
    const heard = response.headers?.get(BUILD_HEADER);
    if (this.isServerUpdated || !heard || !this.build || heard === this.build) return;
    this.isServerUpdated = true;
    for (const listener of this.updatedListeners) listener(serverUpdated(this.app));
    this.updatedListeners.clear();
  }

  // A read that got no answer is sent again after each wait of RESTART_WAITS_MS: at once, as a browser does for a GET when
  // the server closed the idle connection as it was sent, then through the few seconds a restart takes; silence after
  // the last is the failure. Only a read is sent again: an edit whose answer was lost may already have run, and running
  // it twice would make the change twice.
  private async sent(path: string, body: Record<string, unknown>): Promise<Response> {
    const send = (): Promise<Response> =>
      fetch(`${API_ROOT}${path}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...(this.project ? { [PROJECT_HEADER]: this.project } : {}) },
        body: JSON.stringify(body),
      });
    let first: Response;
    try {
      first = await send();
    } catch (unanswered) {
      if (!(unanswered instanceof TypeError)) throw unanswered;
      if (!isRead(path)) throw new CallUnanswered(this.app, path, unanswered);
      return this.sentThroughRestart(path, send, unanswered);
    }
    return isCutOff(first) && isRead(path) ? this.sentThroughRestart(path, send, first) : first;
  }

  // Sends a read again after each wait while it gets no answer or the cdd server cut it off. Still unanswered after the
  // last wait, the app's server is not running; still cut off, the server's own words say why.
  private async sentThroughRestart(path: string, send: () => Promise<Response>, first: TypeError | Response): Promise<Response> {
    let last = first;
    for (const wait of RESTART_WAITS_MS) {
      if (wait) await this.pause(wait);
      try {
        last = await send();
        if (!isCutOff(last)) return last;
      } catch (again) {
        if (!(again instanceof TypeError)) throw again;
        last = again;
      }
    }
    if (last instanceof TypeError) throw new ServerNotRunning(this.app, path, last);
    return last;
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
