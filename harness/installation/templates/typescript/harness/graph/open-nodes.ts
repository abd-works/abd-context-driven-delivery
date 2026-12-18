// The nodes one pane of a page shows open (OpenNodesShown), kept by the session for that page (OpenNodes, Python) so a
// page opened again draws its tree open as the person left it. The session answers them with the page's one whole read of
// the trees, each with the entries below it, so opening the page again reads no branch of its own; a node opened the
// first time reads its branch once, naming the page; nodes opened whose branch is held, and every node closed, are sent
// together once the person pauses, and a node closed reads nothing.
import type { ExplorerEntryData } from './graph';
import type { ExplorerTrees } from './explorer-trees';
import type { TreeFailed, TreeReadSaid } from './tree-reading';

// The session's keeping of a page's open nodes: the nodes opened and closed on page since it was last told, by their
// ids, answering every node the page shows open, by its practice and path.
export interface OpenNodesSent {
  graphNodesShown(page: string, opened: string[], closed: string[]): Promise<unknown>;
}

// The tree a pane shows: its trees, and the reading of a branch a closed entry left out, for the page it is opened on.
export interface OpenNodesTree {
  readonly trees: ExplorerTrees;
  openBranch(nodeId: string, openedOn?: string): Promise<void>;
}

// How long the person pauses, in milliseconds, before the nodes opened and closed since the last pause are sent together.
const SEND_PAUSE = 2000;

// A node the session says a page shows open: its practice and its path from the practice's root.
type OpenPlace = { practice: string; path: string };
// A node kept open as the session answers it: by the id the graph holds it at now, or by its place.
type KeptOpen = OpenPlace | { nodeId: string };

export class OpenNodesShown {
  // The ids of the nodes shown open, and the keys of the rows open that are no node, such as a node's metrics, which
  // open in the page alone.
  #nodes = new Set<string>();
  readonly #rows = new Set<string>();
  // The nodes opened and closed since the session was last told.
  readonly #opened = new Set<string>();
  readonly #closed = new Set<string>();
  #sending: ReturnType<typeof setTimeout> | null = null;
  // The nodes whose branch is being read, and the entry each open node's branch was last read for, so an open node whose
  // entries an answer left out is read once for that answer.
  readonly #opening = new Set<string>();
  readonly #readFor = new Map<string, ExplorerEntryData>();
  // Whether the session has said this page's open nodes: until then opens and closes are kept in the page alone, as a
  // cdd server older than the page keeps none; and whether it is being asked.
  #isAnswered = false;
  #isAsking = false;
  readonly #listeners = new Set<() => void>();
  #version = 0;

  constructor(
    // The page, as the session keeps its open nodes, such as knowledge-graph.
    readonly page: string,
    private readonly tree: () => OpenNodesTree,
    private readonly sent: () => OpenNodesSent,
    private readonly failed: TreeFailed,
    private readonly pause = SEND_PAUSE,
  ) {}

  // A number that changes each time a node opens, closes or ends opening, for a view to draw again on.
  get version(): number {
    return this.#version;
  }

  // listener is told of each change until the call answered is made.
  readonly changed = (listener: () => void): (() => void) => {
    this.#listeners.add(listener);
    return () => void this.#listeners.delete(listener);
  };

  // Whether the entry of key is shown open: a node by its id, or by the id it had before an edit gave it another, so a
  // renamed node stays open; a row by its key.
  isOpen(key: string): boolean {
    if (this.#rows.has(key) || this.#nodes.has(key)) return true;
    const first = this.tree().trees.firstIdOf(key);
    return first !== key && this.#nodes.has(first);
  }

  // Whether the branch of nodeId is being read, its entries not drawn yet.
  isOpening(nodeId: string): boolean {
    return this.#opening.has(nodeId);
  }

  // Opens each of keys not open yet: a node whose entry left its entries out reads its branch, naming the page; any other
  // node is sent with the next pause; a row opens in the page alone. Answers once the branches read have landed.
  async open(keys: string[]): Promise<void> {
    const opening = keys.filter((key) => !this.isOpen(key));
    if (!opening.length) return;
    const reads = opening.map((key) => this.#opens(key));
    this.#told();
    await Promise.all(reads);
  }

  // Closes key, reading nothing; a node is sent with the next pause.
  close(key: string): void {
    if (!this.isOpen(key)) return;
    const trees = this.tree().trees;
    const first = trees.firstIdOf(key);
    this.#rows.delete(key);
    if (trees.nodeOf(key)) {
      this.#nodes.delete(key);
      this.#nodes.delete(first);
      this.#readFor.delete(key);
      this.#sends(this.#opened, this.#closed, key);
    }
    this.#told();
  }

  // Closes key when open, else opens it, answering once its branch, when read, has landed.
  async toggle(key: string): Promise<void> {
    if (this.isOpen(key)) return this.close(key);
    await this.open([key]);
  }

  // A whole read of the trees for this page: the nodes the session says it shows open, with the opens and closes not
  // sent yet laid over them. A read for another page, or one the session said no open nodes with, changes nothing.
  answered(said: TreeReadSaid): void {
    if (said.page !== this.page || said.openNodeIds === null) return;
    this.#isAnswered = true;
    this.#nodes = new Set([...said.openNodeIds.filter((nodeId) => !this.#closed.has(nodeId)), ...this.#opened]);
    this.#told();
  }

  // The pane shows trees read for another page, such as the File Explorer on the Knowledge Graph's tree: its own open
  // nodes are asked of the session once, each found in the trees by the id the graph holds it at now, which names an
  // area of a practice's root too, kept at a place no entry's path names (card 17d7688e8ff0), or by its practice and
  // path, as a cdd server that answers no ids names them; each that left its entries out is read in turn, the entries
  // above first.
  async askedOwn(): Promise<void> {
    if (this.#isAnswered || this.#isAsking) return;
    this.#isAsking = true;
    try {
      const answer = (await this.sent().graphNodesShown(this.page, [], [])) as { open_nodes?: OpenPlace[]; open_node_ids?: string[] } | null;
      this.#isAnswered = true;
      await this.#openedAt([...(answer?.open_node_ids ?? []).map((nodeId) => ({ nodeId })), ...(answer?.open_nodes ?? [])]);
    } catch (cause) {
      this.failed(reasonOf(cause), `Reading the nodes ${this.page} shows open`);
    } finally {
      this.#isAsking = false;
    }
  }

  // The trees drawn changed: each node shown open whose entry left its entries out, as an entry an edit answered closed
  // does, reads its branch once for that entry, so it shows open with its entries again.
  drawn(trees: ExplorerTrees): void {
    const leftOut = openLeftOut(trees.entries, (key) => this.isOpen(key)).filter((entry) => !this.#opening.has(entry.node.node_id) && this.#readFor.get(entry.node.node_id) !== entry);
    for (const entry of leftOut) this.#readFor.set(entry.node.node_id, entry);
    if (leftOut.length) queueMicrotask(() => leftOut.forEach((entry) => void this.#readBranch(entry.node.node_id, undefined)));
  }

  #opens(key: string): Promise<void> {
    const trees = this.tree().trees;
    const entry = trees.entryOf(key);
    if (!entry || !trees.nodeOf(key)) return Promise.resolve(void this.#rows.add(key));
    this.#nodes.add(key);
    // A node whose branch is held, such as an area holding its epics, opens with no read; a node kept open under it whose
    // entry left its entries out, as one closed over it at the last whole read, reads them once (drawn).
    if (!entry.children_left_out) return Promise.resolve(void this.#sends(this.#closed, this.#opened, key)).then(() => this.drawn(trees));
    this.#closed.delete(key);
    this.#readFor.set(key, entry);
    return this.#readBranch(key, this.#isAnswered ? this.page : undefined);
  }

  // nodeId undoes a change not sent yet (undone), or is to be sent as one (kept), once the person pauses; nothing is sent
  // before the session has said this page's open nodes.
  #sends(undone: Set<string>, kept: Set<string>, nodeId: string): void {
    if (!this.#isAnswered || undone.delete(nodeId)) return;
    kept.add(nodeId);
    this.#sending ??= setTimeout(() => void this.#send(), this.pause);
  }

  async #send(): Promise<void> {
    this.#sending = null;
    const opened = [...this.#opened];
    const closed = [...this.#closed];
    this.#opened.clear();
    this.#closed.clear();
    if (!opened.length && !closed.length) return;
    try {
      await this.sent().graphNodesShown(this.page, opened, closed);
    } catch (cause) {
      this.failed(reasonOf(cause), `Keeping the nodes opened and closed on ${this.page}`);
    }
  }

  async #readBranch(nodeId: string, openedOn: string | undefined): Promise<void> {
    this.#opening.add(nodeId);
    this.#told();
    try {
      await this.tree().openBranch(nodeId, openedOn);
    } finally {
      this.#opening.delete(nodeId);
      this.#told();
    }
    // An answer dropped for trees read again while it was out, such as after a change of filter, is read again for them.
    this.drawn(this.tree().trees);
  }

  // The open nodes kept, each opened once the trees hold its entry, the entries above read first; an entry named both by
  // its id and by its place opens, and is read, once.
  async #openedAt(kept: KeptOpen[]): Promise<void> {
    let left = kept;
    while (left.length) {
      const trees = this.tree().trees;
      const found = left.map((each) => [each, placedAt(trees.entries, each)] as const);
      const held = [...new Map(found.flatMap(([, entry]) => (entry ? [[entry.node.node_id, entry] as const] : []))).values()];
      if (!held.length) return;
      for (const entry of held) this.#nodes.add(entry.node.node_id);
      this.#told();
      left = found.filter(([, entry]) => !entry).map(([place]) => place);
      await Promise.all(held.filter((entry) => entry.children_left_out > 0).map((entry) => this.#readBranch(entry.node.node_id, undefined)));
    }
  }

  #told(): void {
    this.#version += 1;
    for (const listener of [...this.#listeners]) listener();
  }
}

// The entries of the nodes shown open, under entries shown open, that their answer left the entries below out of; an
// entry a relationship places opens only when a person opens it.
function openLeftOut(entries: ExplorerEntryData[], isOpen: (key: string) => boolean): ExplorerEntryData[] {
  return entries.flatMap((entry) => {
    const nodeId = entry.node.node_id;
    if (entry.edge || !nodeId || !isOpen(nodeId)) return [];
    return entry.children_left_out > 0 ? [entry] : openLeftOut(entry.children, isOpen);
  });
}

// The entry of the node kept open, by its id or at its place, where it is placed under its parent, never where a
// relationship shows it.
function placedAt(entries: ExplorerEntryData[], kept: KeptOpen): ExplorerEntryData | null {
  const isIt = 'nodeId' in kept ? (entry: ExplorerEntryData) => entry.node.node_id === kept.nodeId : (entry: ExplorerEntryData) => entry.node.practice === kept.practice && entry.node.path === kept.path;
  for (const entry of entries) {
    if (entry.edge) continue;
    if (isIt(entry)) return entry;
    const below = placedAt(entry.children, kept);
    if (below) return below;
  }
  return null;
}

function reasonOf(cause: unknown): string {
  return cause instanceof Error ? cause.message : String(cause);
}
