// The one following of the session's graph a page keeps (GraphChangesFollowed): one call held open on
// session.graph_changes_after, whatever number of panes follow it, telling each pane joined the nodes an edit changed,
// such as a node a chat edits, so each reads again only those and a node shown in two panes changes in both.
import { useEffect, useRef } from 'react';

// How long the page waits before asking again after a call that failed, so a server that is down is not asked in a loop.
const RETRY_MILLISECONDS = 5000;
// How long the page waits before asking again after a call that answered no edit: the server holds a call open for 25
// seconds before it answers none, so this only keeps a server that answers at once from being asked in a loop.
const QUIET_MILLISECONDS = 1000;

// Where the change log stands, with the nodes changed past the position asked, as session.graph_changes_after answers
// them. Changed is the node an edit changed as the app's session answers it (the session's ChangedNodeData), given by
// the app that makes the following, so the base names nothing of the session.
export type GraphChangesAnswered<Changed> = { position: number; changed: Changed[] };

// The session's call that waits past a position of its change log.
export interface GraphChangesAsked<Changed> {
  graphChangesAfter(position: number): Promise<GraphChangesAnswered<Changed> | null>;
}

// What a pane does with the nodes an edit changed: reads again what shows them; and, when the change log cannot say
// which nodes changed, as after the cdd server started again, the root of each practice it shows.
export interface ChangesShown<Changed> {
  changedAt(changed: Changed[]): Promise<void>;
  rootsChanged(): Promise<void>;
}

// The page's one call held open on the session's graph. It first asks where the change log stands, then waits past that
// position, and tells every pane joined each node changed after it; a log that went back, or that names no node past it,
// has each pane read again the root of each practice it shows. It follows while a pane is joined, and stops when the
// last one leaves. The first failure of a run of them is told, and it goes on asking.
export class GraphChangesFollowed<Changed> {
  readonly #panes = new Set<{ shown: ChangesShown<Changed> }>();
  #running: { isStopped: boolean } | null = null;
  #hasFailed = false;

  // app names the app the page is in, as its failures say it, such as "the Graph app".
  constructor(
    private readonly asked: () => GraphChangesAsked<Changed>,
    private readonly fail: (reason: string, doing: string) => void,
    private readonly app: string,
  ) {}

  // Tells shown each change from now on, until the function answered is called; the newest shown it is handed.
  join(shown: ChangesShown<Changed>): { now: (shown: ChangesShown<Changed>) => void; leave: () => void } {
    const pane = { shown };
    this.#panes.add(pane);
    if (!this.#running) void this.#follow((this.#running = { isStopped: false }));
    return {
      now: (newest) => void (pane.shown = newest),
      leave: () => {
        this.#panes.delete(pane);
        if (this.#panes.size || !this.#running) return;
        this.#running.isStopped = true;
        this.#running = null;
      },
    };
  }

  async #follow(running: { isStopped: boolean }): Promise<void> {
    let position = -1;
    while (!running.isStopped) {
      const answer = await this.#answered(position, running);
      if (running.isStopped) return;
      if (!answer) {
        await waited(RETRY_MILLISECONDS);
        continue;
      }
      const was = position;
      position = answer.position;
      if (was < 0) continue;
      if (answer.position === was) await waited(QUIET_MILLISECONDS);
      else await this.#told(answer.position < was || answer.changed.length === 0 ? null : answer.changed);
    }
  }

  // Tells every pane joined the nodes changed, or, with null, that the log cannot say which.
  async #told(changed: Changed[] | null): Promise<void> {
    await Promise.all([...this.#panes].map(({ shown }) => (changed ? shown.changedAt(changed) : shown.rootsChanged())));
  }

  async #answered(position: number, running: { isStopped: boolean }): Promise<GraphChangesAnswered<Changed> | null> {
    try {
      const answer = await this.asked().graphChangesAfter(position);
      if (typeof answer?.position !== 'number' || !Array.isArray(answer.changed)) throw new Error(`session.graph_changes_after answered no position and no nodes changed: ${JSON.stringify(answer)}`);
      this.#hasFailed = false;
      return answer;
    } catch (cause) {
      if (!running.isStopped && !this.#hasFailed) this.fail(cause instanceof Error ? cause.message : String(cause), `Following the edits of the session's graph in ${this.app}, calling session.graph_changes_after`);
      this.#hasFailed = true;
      return null;
    }
  }
}

function waited(milliseconds: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

// Joins shown, as it is at each render, to the page's following of the graph while the component shows.
export function useGraphChangesFollowed<Changed>(followed: GraphChangesFollowed<Changed>, shown: ChangesShown<Changed>): void {
  const joined = useRef<ReturnType<GraphChangesFollowed<Changed>['join']> | null>(null);
  joined.current?.now(shown);
  useEffect(() => {
    const joining = followed.join(shown);
    joined.current = joining;
    return () => {
      joining.leave();
      joined.current = null;
    };
  }, [followed]);
}
