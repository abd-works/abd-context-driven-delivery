// The trees of nodes a pane shows, read the one way every app reads them (NodeTree): the roots of each practice once,
// with session.graph_trees, a node's branch only when a person opens it, with session.graph_branch, and, after an edit
// of the graph, only the entries the edit changed, never the trees whole again. Each read is numbered through the pane's
// sending of edits (DrawnEdits), so an edit sent while a read is out is drawn again on what the read answers.
import type { ExplorerEntryData } from './graph';
import type { DrawnEdits, NodePlaces } from './drawn-edits';
import { ExplorerTrees } from './explorer-trees';
import type { ChangesShown } from './graph-changes-followed';
import type { ChangedNodeData } from '../../space/session/session';

// The two reads of the session's graph a tree makes: its roots for the files listed, kept to a filter, and one node's
// branch for the same files and filter, null when the graph no longer holds that node.
export interface TreeReads {
  graphTrees(paths: string[], filter: Record<string, unknown>): Promise<unknown>;
  graphBranch(nodeId: string, paths: string[], filter: Record<string, unknown>): Promise<ExplorerEntryData | null>;
}

// What the trees shown were read with, which a branch opened later is read with too.
export type TreeReadWith = { filter: Record<string, unknown>; paths: string[] };

// What a whole read said of the session's graph besides its trees: why it was read whole again, and how many of the
// files listed it has not read yet.
export type TreeReadSaid = { trees: ExplorerEntryData[]; rebuiltBecause: string; filesWaiting: number };

// What a failed read is told to: the page's failures, shown on the guidance panel's error icon and sent to the chat.
export type TreeFailed = (reason: string, doing: string) => void;

// The trees session.graph_trees answered, or none for no answer; an answer that names no trees throws, saying what it
// answered, so a broken answer is told and never shown as an empty graph.
export function treesAnswered(answer: unknown): TreeReadSaid {
  if (answer === null || answer === undefined) return { trees: [], rebuiltBecause: '', filesWaiting: 0 };
  const answered = (typeof answer === 'object' ? answer : {}) as { trees?: unknown; rebuilt_because?: unknown; files_waiting?: unknown };
  if (!Array.isArray(answered.trees)) throw new Error(`session.graph_trees answered no trees: ${JSON.stringify(answer)}`);
  const rebuiltBecause = typeof answered.rebuilt_because === 'string' ? answered.rebuilt_because : '';
  const filesWaiting = Array.isArray(answered.files_waiting) ? answered.files_waiting.length : 0;
  return { trees: answered.trees as ExplorerEntryData[], rebuiltBecause, filesWaiting };
}

// The trees of one pane and how they are read. A whole read reads the roots and, with them, every branch the trees held,
// each put in its place before the trees are shown, so no entry the person opened closes or opens again one level at a
// time; it is made only on opening the pane and on a change of the files or of a filter the trees do not already
// answer. A branch is read the first time its node opens. An edit of the graph reads again only the entries it changed,
// each in place, and an entry the graph no longer holds has the entry above it read again; the trees are read whole
// only once no entry above it is held either.
export class NodeTree implements ChangesShown {
  #shown: TreeReadWith | null = null;
  // The entries whose read again after an edit failed: each is read again at the next edit, until a read of it answers
  // or the trees are read whole, and each entry's run of failures is told once.
  readonly #stale = new Set<string>();
  // The read again of each entry under way, so two entries that walk up to the same entry above them read it once.
  readonly #underWay = new Map<string, Promise<boolean>>();

  constructor(
    // The pane's sending of edits, which draws every read and every edit on the trees.
    readonly drawn: DrawnEdits<ExplorerTrees>,
    // The trees shown now, with every edit sent since drawn on them.
    private readonly treesNow: () => ExplorerTrees,
    // The session's reads, as the page has them now.
    private readonly reads: () => TreeReads,
    private readonly fail: TreeFailed,
    // The pane, as its failures name it, such as "the Graph app's tree".
    private readonly pane: string,
    // Reads the trees whole again, saying the pane reads, for an edit no entry shown can hold.
    private readonly readWhole: () => Promise<void>,
    // What the trees the pane's sending holds already were read with, null when it holds none read yet.
    readWithGiven: TreeReadWith | null = null,
  ) {
    this.#shown = readWithGiven;
  }

  get trees(): ExplorerTrees {
    return this.treesNow();
  }

  // What the trees shown were read with; null before a read has answered, or after one read for nothing.
  get shown(): TreeReadWith | null {
    return this.#shown;
  }

  // Reads the trees whole for readWith, with every branch the trees held, while isStill says the pane still wants that
  // read; answers what the read said, or null when the pane wanted another read by the time it answered, which the
  // pane then makes. readWith null reads nothing and shows no trees.
  async read(readWith: TreeReadWith | null, isStill: () => boolean): Promise<TreeReadSaid | null> {
    const started = this.drawn.reading();
    try {
      const reads = this.reads();
      const said = treesAnswered(readWith ? await reads.graphTrees(readWith.paths, readWith.filter) : null);
      const branches = readWith ? await Promise.all(this.trees.branchesHeld.map((nodeId) => reads.graphBranch(nodeId, readWith.paths, readWith.filter))) : [];
      if (!isStill()) return null;
      this.#shown = readWith;
      this.drawn.read(branches.reduce((read, branch) => (branch ? read.withBranch(branch) : read), new ExplorerTrees(said.trees)), started);
      this.#stale.clear();
      return said;
    } finally {
      this.drawn.abandoned(started);
    }
  }

  // Shows no trees, as after a read that failed, so an edit sent after it is drawn on no trees, never on those read
  // before.
  readNothing(): void {
    this.#shown = null;
    this.drawn.read(ExplorerTrees.NONE, this.drawn.reading());
  }

  // The entries a closed entry left out, read with what the trees were read with, put in its place. An answer is
  // dropped when it started before the trees shown now were read (DrawnEdits.readInto), or when the trees were read
  // with another filter or files since.
  async openBranch(nodeId: string): Promise<void> {
    const started = this.drawn.reading();
    try {
      const current = this.#shown;
      const branch = current && (await this.reads().graphBranch(nodeId, current.paths, current.filter));
      if (branch && current === this.#shown) this.drawn.readInto((trees) => trees.withBranch(branch), started);
    } catch (cause) {
      this.fail(reasonOf(cause), `Opening ${nodeId} in ${this.pane}`);
    } finally {
      this.drawn.abandoned(started);
    }
  }

  // Reads again the entries that show the nodes an edit changed, with every entry whose read again failed before: an
  // entry open stays open, so the tree keeps its open entries and where it is scrolled to.
  async changedAt(changed: ChangedNodeData[]): Promise<void> {
    const stale = [...this.#stale].filter((nodeId) => this.trees.nodeOf(nodeId));
    await this.#readEachAgain([...entriesToReadAgain(this.trees, changed, this.drawn.places), ...stale]);
  }

  // Reads again the root of each practice the trees show, for a change log that cannot say which nodes changed.
  async rootsChanged(): Promise<void> {
    await this.#readEachAgain(practiceRoots(this.trees));
  }

  // While no read has answered, no entry can show the edit, and the read out may have begun before it, so the trees are
  // read whole again; once a read has answered, the entries are read again even when it answered none.
  async #readEachAgain(nodeIds: string[]): Promise<void> {
    if (this.#shown === null) return this.readWhole();
    const read = await Promise.all([...new Set(nodeIds)].map((nodeId) => this.#readAgainOrAbove(nodeId)));
    if (read.includes(false)) await this.readWhole();
  }

  async #readAgainOrAbove(nodeId: string): Promise<boolean> {
    for (let reading: string | undefined = nodeId; reading; reading = entryAbove(this.trees, reading)?.node.node_id) {
      if (await this.#readAgain(reading)) return true;
    }
    return false;
  }

  #readAgain(nodeId: string): Promise<boolean> {
    const underWay = this.#underWay.get(nodeId);
    if (underWay) return underWay;
    const reading = this.#readOnce(nodeId).finally(() => this.#underWay.delete(nodeId));
    this.#underWay.set(nodeId, reading);
    return reading;
  }

  // Reads the entry of nodeId again and puts it in place; false when the graph no longer holds the node. A read that
  // fails is told, the first of each entry's run of failures, and leaves the entry stale.
  async #readOnce(nodeId: string): Promise<boolean> {
    const started = this.drawn.reading();
    try {
      const current = this.#shown;
      const branch = current && (await this.reads().graphBranch(nodeId, current.paths, current.filter));
      this.#stale.delete(nodeId);
      if (current !== this.#shown) return true;
      if (!branch) return current === null;
      this.drawn.readInto((trees) => trees.withReplaced(nodeId, branch), started);
      return true;
    } catch (cause) {
      if (!this.#stale.has(nodeId)) this.fail(reasonOf(cause), `Reading ${nodeId} again in ${this.pane} after an edit of the graph`);
      this.#stale.add(nodeId);
      return true;
    } finally {
      this.drawn.abandoned(started);
    }
  }
}

// The entries of trees to read again for the nodes an edit changed: the entry of a node edited where it stands, and the
// entry above a node renamed, moved or removed, where it stood and where it stands now; above a node at the top of a
// practice, the practice's root. An entry the trees do not show needs no read, since the tree reads it when it is
// opened. Each entry is found by its practice and its path as the page's record of places names it now, only where it is
// placed under its parent, never where a relationship shows it.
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

// The entry the trees show nodeId under, placed there; null for a root or an entry the trees do not show.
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

// The root of each practice the trees show, never an entry a relationship shows.
export function practiceRoots(trees: ExplorerTrees): string[] {
  return trees.entries.filter((entry) => !entry.edge).map((entry) => entry.node.node_id);
}

function rootOf(entries: ExplorerEntryData[], practice: string): ExplorerEntryData | null {
  return entries.find((entry) => !entry.edge && entry.node.practice === practice) ?? null;
}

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

function reasonOf(cause: unknown): string {
  return cause instanceof Error ? cause.message : String(cause);
}
