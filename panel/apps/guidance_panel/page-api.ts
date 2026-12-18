import { BrowserApi, CallingAgain, isReadRoute, isUnanswered, READ_NOT_ANSWERED, ReadFailed, type Reached } from '@cdd/cdd-browser-api';
import { CddCallRefused, projectOfPage } from '@cdd/cdd-shared';

import { BUILD_HEADER, CUT_OFF_HEADER, PAGE_BUILD } from './answer-headers';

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

// What a page says once a newer build of its server answers it: the page still runs the older build's code, which may
// call routes the newer one changed, so only a reload makes the two agree.
export const serverUpdated = (app: string): string => `The ${app} app was updated: reload this page`;

// What a read sent again through a server restart and still unanswered says, because the app's server is not running, as
// when the cdd server that started it was ended with its whole process tree: which server is gone and how to start it,
// where the browser says only "Failed to fetch".
const serverNotRunning = (app: string, path: string, unanswered: TypeError): string =>
  `The ${app} app's server at ${pageAddress()} did not answer ${path}: it is not running. ` +
  `Open the ${app} app again (the app.open tool with app "${app}"), which starts its server, then reload this page. (${unanswered.message})`;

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
// The page's server answers these itself, with no tool behind them; every other read is the route of a tool the server
// marks @idempotent, as the install writes them, so a node's show cut off by a restart is sent again like every other read.
const PAGE_SERVER_READS = ['/cdd/progress', '/page-files'];
const isRead = (path: string): boolean => PAGE_SERVER_READS.includes(path) || isReadRoute(path);
// An answer the web server marks as cut off by the cdd server's restart (answer-headers.ts).
const isCutOff = (response: Response): boolean => Boolean(response.headers?.get(CUT_OFF_HEADER));
// A read that got no answer, or that the cdd server cut off, is sent again after each wait of RESTART_WAITS_MS: at once,
// as a browser does for a GET when the server closed the idle connection as it was sent, then through the few seconds a
// restart takes. Only a read is sent again: an edit whose answer was lost may already have run, and running it twice
// would make the change twice.
const READ_SENT_THROUGH_RESTART = new CallingAgain(
  (path, met) => isRead(path) && (isUnanswered(met) || isCutOff(met.response)),
  CallingAgain.atWaits(RESTART_WAITS_MS),
);

// build is the build of the server the page was loaded from (answer-headers.ts); pause waits between the sends of a read.
export type PageApiOptions = { build?: string; pause?: (ms: number) => Promise<void> };

export class PageApi extends BrowserApi {
  private readonly build: string;
  // Whether a server of another build answered, and who is told so; each is told once.
  private isServerUpdated = false;
  private readonly updatedListeners = new Set<(notice: string) => void>();

  // app is the label of the app the page belongs to, which its failures name.
  constructor(project: string = projectOfPage(), private readonly app: string = GRAPH_APP, { build = PAGE_BUILD, pause }: PageApiOptions = {}) {
    super(project, undefined, pause);
    this.build = build;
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

  // Names another checkout in every call from now on, as when the person opens a session that works in a checkout of its
  // own; the page's address follows, so a reload opens the same one.
  openOn(project: string): void {
    this.openProject = project;
    const address = new URL(window.location.href);
    address.searchParams.set('project', project);
    window.history.replaceState(null, '', address);
  }

  protected isRead(path: string): boolean {
    return isRead(path);
  }

  // A read the cdd server's restart failed, once it is sent no more, fails as such (ReadFailed), so what made it makes it
  // again after its waits and never says an edit was not saved.
  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    const met = await this.reached(path, body, READ_SENT_THROUGH_RESTART);
    const readFailed = this.readFailedOf(path, met);
    if (readFailed) throw readFailed.kind === READ_NOT_ANSWERED && isUnanswered(met) ? new ReadFailed(READ_NOT_ANSWERED, serverNotRunning(this.app, path, met.unanswered)) : readFailed;
    const { response, text: raw } = this.answered(path, met);
    this.heardBuildOf(response);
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

  // An edit with no answer may or may not have run, so it is never sent again.
  private answered(path: string, met: Reached): { response: Response; text: string } {
    if (!isUnanswered(met)) return met;
    throw new CallUnanswered(this.app, path, met.unanswered);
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
