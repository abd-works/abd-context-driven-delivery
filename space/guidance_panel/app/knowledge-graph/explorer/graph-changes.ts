import { useEffect, useRef } from 'react';
import type { NodePlaces } from '@cdd/harness/graph/drawn-edits';
import type { ExplorerEntryData } from '@cdd/harness/graph/graph';
import type { ChangedNodeData, GraphChangesData, SessionClientGenerated } from '@cdd/space/session/session';
import { reasonOf } from '@cdd/cdd-page-failures';
import type { ExplorerTrees } from '../../shared/graph/explorer-trees';
import { failures } from '../graph/graph-page';

// How long the pane waits before asking again after a call that failed, so a server that is down is not asked in a loop.
const RETRY_MILLISECONDS = 5000;
// How long the pane waits before asking again after a call that answered no edit: the server holds a call open for 25
// seconds before it answers none, so this only keeps a server that answers at once from being asked in a loop.
const QUIET_MILLISECONDS = 1000;

// The entries of trees to read again for the nodes an edit changed (session.graph_changes_after): the entry of a node
// edited where it stands, which may hold a new child or a new field, and the entry above a node renamed, moved or removed,
// where it stood and where it stands now; above a node at the top of a practice, the practice's root. An entry the trees
// do not show needs no read, since the tree reads it when it is opened. Each entry is found by its practice and its path,
// the identity the change log keeps, and only where it is placed under its parent, never where a relationship shows it.
// The trees are never read whole for an edit the log names, which closed every open entry (card ad6c6621f2ec). The trees
// draw a renamed or moved node's children as they were read, so an entry is found at the path the page's record of
// places (places, NodePlaces) names it by now, the path the change log gives it.
export function entriesToReadAgain(trees: ExplorerTrees, changed: ChangedNodeData[], places: NodePlaces): string[] {
  const found = new Set<string>();
  for (const node of changed) {
    for (const path of pathsToReadAgain(node)) {
      const entry = path ? placedAt(trees.entries, node.practice, path, places) : rootOf(trees.entries, node.practice);
      if (entry) found.add(entry.node.node_id);
    }
  }
  return [...found];
}

// The entry the trees show nodeId under, placed there, never where a relationship shows it; null for a root or an entry
// the trees do not show.
export function entryAbove(trees: ExplorerTrees, nodeId: string): ExplorerEntryData | null {
  const search = (entries: ExplorerEntryData[], above: ExplorerEntryData | null): ExplorerEntryData | null | undefined => {
    for (const entry of entries) {
      if (entry.edge) continue;
      if (entry.node.node_id === nodeId) return above;
      const found = search(entry.children, entry);
      if (found !== undefined) return found;
    }
    return undefined;
  };
  return search(trees.entries, null) ?? null;
}

// The root of each practice the trees show, the top entry of its tree, never an entry a relationship shows.
export function practiceRoots(trees: ExplorerTrees): string[] {
  return trees.entries.filter((entry) => !entry.edge).map((entry) => entry.node.node_id);
}

// The root of practice the trees show, the top entry of its tree.
function rootOf(entries: ExplorerEntryData[], practice: string): ExplorerEntryData | null {
  return entries.find((entry) => !entry.edge && entry.node.practice === practice) ?? null;
}

// The paths whose entries show what one edit changed: its own, for an edit that left it where it was; else the one
// above where it was and the one above where it is now.
function pathsToReadAgain({ path, path_after }: ChangedNodeData): string[] {
  if (path_after === path) return [path];
  const above = [parentOf(path)];
  return path_after === null ? above : [...above, parentOf(path_after)];
}

function parentOf(path: string): string {
  return path.slice(0, Math.max(path.lastIndexOf('/'), 0));
}

function placedAt(entries: ExplorerEntryData[], practice: string, path: string, places: NodePlaces): ExplorerEntryData | null {
  for (const entry of entries) {
    if (entry.edge) continue;
    if (entry.node.practice === practice && places.pathNow(entry.node.path) === path) return entry;
    const below = placedAt(entry.children, practice, path, places);
    if (below) return below;
  }
  return null;
}

// What the pane does with the nodes an edit changed: reads again the entries that show them; and, when the change log
// cannot say which nodes changed, the root of each practice it shows.
export interface ChangesShown {
  changedAt(changed: ChangedNodeData[]): Promise<void>;
  rootsChanged(): Promise<void>;
}

// The pane's one call held open on the session's graph (session.graph_changes_after), so a node a chat edits shows in an
// open Knowledge Graph in a fraction of a second, where it showed only once the person read the graph again by hand (card
// ba34e08d0c61). It first asks where the change log stands, then waits past that position, and tells shown each node
// changed after it; a log that went back, as after the cdd server started again, or that names no node past it, has the
// root of each practice read again, never the trees whole, which closed every open entry (from the review of card
// ad6c6621f2ec).
export class GraphChangesFollowed {
  #isStopped = false;
  #hasFailed = false;

  constructor(
    private readonly session: SessionClientGenerated,
    private readonly shown: () => ChangesShown,
  ) {}

  async follow(): Promise<void> {
    let position = -1;
    while (!this.#isStopped) {
      const answer = await this.#asked(position);
      if (this.#isStopped) return;
      if (!answer) {
        await waited(RETRY_MILLISECONDS);
        continue;
      }
      const was = position;
      position = answer.position;
      if (was < 0) continue;
      if (answer.position === was) await waited(QUIET_MILLISECONDS);
      else if (answer.position < was || answer.changed.length === 0) await this.shown().rootsChanged();
      else await this.shown().changedAt(answer.changed);
    }
  }

  stop(): void {
    this.#isStopped = true;
  }

  // The answer past position, or null when the call failed: the first failure of a run of them is shown on the page and
  // sent to the chat that opened it, and the pane goes on asking.
  async #asked(position: number): Promise<GraphChangesData | null> {
    try {
      const answer = await this.session.graphChangesAfter(position);
      if (typeof answer?.position !== 'number' || !Array.isArray(answer.changed)) throw new Error(`session.graph_changes_after answered no position and no nodes changed: ${JSON.stringify(answer)}`);
      this.#hasFailed = false;
      return answer;
    } catch (cause) {
      this.#failed(cause);
      return null;
    }
  }

  #failed(cause: unknown): void {
    if (!this.#isStopped && !this.#hasFailed) failures.fail(reasonOf(cause), 'Following the edits of the session\'s graph in the Graph app, calling session.graph_changes_after');
    this.#hasFailed = true;
  }
}

function waited(milliseconds: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

// Follows the edits of the page's session's graph while the pane shows it, telling the pane as it is now each change.
export function useGraphChangesFollowed(session: SessionClientGenerated, shown: ChangesShown): void {
  const latest = useRef(shown);
  latest.current = shown;
  useEffect(() => {
    const followed = new GraphChangesFollowed(session, () => latest.current);
    void followed.follow();
    return () => followed.stop();
  }, [session]);
}
