import { PROJECT_HEADER, projectOfPage, type CddApi } from '@cdd/cdd-shared';

const API_ROOT = '/api';

type Failure = { error?: string; diagnosis?: string };

class PageCallFailure extends Error {
  constructor(diagnosis: string) {
    super(diagnosis);
    this.name = 'PageCallFailure';
  }
}

// A call nothing answered, because the Graph app's server is not running, as when the cdd server that started it was
// ended with its whole process tree: the page says which server is gone and how to start it, where the browser says only
// "Failed to fetch".
class ServerNotRunning extends PageCallFailure {
  constructor(path: string, unanswered: TypeError) {
    super(
      `The Graph app's server at ${globalThis.location?.origin ?? 'this page\'s address'} did not answer ${path}: it is not running. ` +
        `Open the Graph app again (the app.open tool with app "Graph"), which starts its server, then reload this page. (${unanswered.message})`,
    );
  }
}

// Every call the page and its panes make to their server. The page shows a failure where the operation that met it was
// started, so a failed call throws its diagnosis instead of answering null.
// Every call names the project the page is open on, a checkout, so it works in the session open there.
// The reads the page sends often enough to meet a closing idle connection, and safe to send again.
const RESENT_READS = new Set(['/cdd/progress']);

export class PageApi implements CddApi {
  private openProject: string;

  constructor(project: string = projectOfPage()) {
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
      if (!RESENT_READS.has(path)) throw new ServerNotRunning(path, unanswered);
      return send().catch((again: unknown) => {
        throw again instanceof TypeError ? new ServerNotRunning(path, again) : again;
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
