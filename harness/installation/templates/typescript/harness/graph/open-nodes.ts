// The nodes one pane of a page shows open (OpenNodesShown), kept by the session for that page (OpenNodes, Python) so a
// page opened again draws its tree open as the person left it. The session answers them with the page's one whole read of
// the trees, each with the entries below it, so opening the page again reads no branch of its own; a node opened the
// first time reads its branch once, naming the page; nodes opened whose branch is held, and every node closed, are sent
// together once the person pauses, and a node closed reads nothing.
import type { ExplorerEntryData } from './graph';
import type { ExplorerTrees } from './explorer-trees';
import type { TreeFailed, TreeReadSaid } from './tree-reading';

// The session's keeping of a page's open nodes: the nodes opened and closed on page since it was last told, by their
// ids, and the entries opened and closed that are no node, by the key the page names each with, answering the id of
// every node the page shows open (open_node_ids).
export interface OpenNodesSent {
  graphNodesShown(page: string, opened: string[], closed: string[], openedEntries?: string[], closedEntries?: string[]): Promise<unknown>;
}

// The tree a pane shows: its trees, and the reading of a branch a closed entry left out, for the page it is opened on.
export interface OpenNodesTree {
  readonly trees: ExplorerTrees;
  openBranch(nodeId: string, openedOn?: string): Promise<void>;
}

// What hands the nodes a page opened and closed to the panes synced with it, such as its window of the windows hub
// (WindowSync), which opens and closes them there too (card 1a0d457442ba); none while the page shares them with no pane.
export interface OpenNodesShared {
  opened(opened: string[], closed: string[]): void;
}

// How long the person pauses, in milliseconds, before the nodes opened and closed since the last pause are sent together.
const SEND_PAUSE = 2000;
// How long the person pauses, in milliseconds, before the panes synced with the page are handed the nodes opened and
// closed since: short, so a synced pane follows at once, and still one hand-over for a burst such as Expand All.
const SHARE_PAUSE = 300;

// The ids of the nodes the session keeps a page showing open and showing closed, and the keys of the entries that are
// no node it keeps open and closed, none when the page keeps no such entry.
export type OpenNodesHeldIds = { openNodeIds: string[]; closedNodeIds: string[]; openEntries?: string[]; closedEntries?: string[] };

// The open and closed nodes and entries the session keeps for one page, as a read answers them for each page it named,
// such as a whole root's read answering the pages its nodes are shown on (its pages_open_nodes).
export type PageHeldData = { page: string; open_node_ids: string[]; closed_node_ids: string[]; open_entries: string[]; closed_entries: string[] };

// What the session keeps one page showing, as a read answered it: under the page's name as the session gave it, which
// for a root read by its file is a page of its own, named for the file.
export function heldOf(held: PageHeldData): OpenNodesHeldIds {
  return { openNodeIds: held.open_node_ids, closedNodeIds: held.closed_node_ids, openEntries: held.open_entries, closedEntries: held.closed_entries };
}

// The nodes the session keeps page showing open and closed, among those a read answered for the pages it named; none when
// it named no such page.
export function heldOn(pages: readonly PageHeldData[], page: string): OpenNodesHeldIds | null {
  const held = pages.find((each) => each.page === page);
  return held ? heldOf(held) : null;
}

// The nodes a page shows open and those it shows closed, by their ids, kept by the session for that page (OpenNodes,
// Python), so a page opened again draws them as the person left them: what any tree of nodes a page shows keeps, an
// explorer's (OpenNodesShown) or a whole root's, whose nodes may show closed until opened or open until closed. A node kept neither open nor closed shows as its page draws it at first. The opens and closes since the
// session was last told are sent together once the person pauses, never one call for each; until the session has said
// the page's nodes, they are kept in the page alone, since what it says is laid under them. An entry the page shows that
// is no node, such as a band of a tree that groups nodes under no node of its own, is kept the same way by the key the
// page names it with. A page synced with other panes hands them its nodes opened and closed after a pause of their own,
// shorter than the session's (shared), and shows those another pane opened and closed (followed) without sending them
// on, so two panes never answer each other.
export class PageOpenNodes {
  #open = new Set<string>();
  #closed = new Set<string>();
  #openEntries = new Set<string>();
  #closedEntries = new Set<string>();
  // The nodes and the entries opened and closed since the session was last told.
  readonly #openedSince = new Set<string>();
  readonly #closedSince = new Set<string>();
  readonly #entriesOpenedSince = new Set<string>();
  readonly #entriesClosedSince = new Set<string>();
  // The nodes opened and closed since the panes synced with this page were last handed them.
  readonly #sharedOpened = new Set<string>();
  readonly #sharedClosed = new Set<string>();
  readonly #followers = new Set<(opened: string[], closed: string[]) => void>();
  #sending: ReturnType<typeof setTimeout> | null = null;
  #sharing: ReturnType<typeof setTimeout> | null = null;
  #isAnswered = false;
  readonly #listeners = new Set<() => void>();
  #version = 0;

  constructor(
    // The page, as the session keeps its open nodes, such as knowledge-graph.
    readonly page: string,
    private readonly sent: () => OpenNodesSent,
    private readonly failed: TreeFailed,
    private readonly pause = SEND_PAUSE,
    private readonly sharing: () => OpenNodesShared | null = () => null,
    private readonly sharePause = SHARE_PAUSE,
  ) {}

  // A number that changes each time a node opens or closes, for a view to draw again on.
  get version(): number {
    return this.#version;
  }

  // listener is told of each change until the call answered is made.
  readonly changed = (listener: () => void): (() => void) => {
    this.#listeners.add(listener);
    return () => void this.#listeners.delete(listener);
  };

  // Whether the session has said this page's nodes, so the changes from now on are sent.
  get isAnswered(): boolean {
    return this.#isAnswered;
  }

  isOpen(nodeId: string): boolean {
    return this.#open.has(nodeId);
  }

  isClosed(nodeId: string): boolean {
    return this.#closed.has(nodeId);
  }

  isEntryOpen(key: string): boolean {
    return this.#openEntries.has(key);
  }

  isEntryClosed(key: string): boolean {
    return this.#closedEntries.has(key);
  }

  // Shows each of nodeIds not open yet open, sent and shared with the next pause; one the call that read it kept already
  // (isKept), as a branch read naming the page does, is not sent again.
  open(nodeIds: string[], isKept = false): void {
    for (const nodeId of nodeIds.filter((each) => !this.#open.has(each))) {
      this.#open.add(nodeId);
      this.#closed.delete(nodeId);
      if (isKept) this.#closedSince.delete(nodeId);
      else this.#sends(this.#closedSince, this.#openedSince, nodeId);
      this.#shares(this.#sharedClosed, this.#sharedOpened, nodeId);
    }
    this.changedInPage();
  }

  // Shows each of nodeIds not closed yet closed, sent and shared with the next pause.
  close(nodeIds: string[]): void {
    for (const nodeId of nodeIds.filter((each) => !this.#closed.has(each))) {
      this.#open.delete(nodeId);
      this.#closed.add(nodeId);
      this.#sends(this.#openedSince, this.#closedSince, nodeId);
      this.#shares(this.#sharedOpened, this.#sharedClosed, nodeId);
    }
    this.changedInPage();
  }

  // Another pane synced with this page opened and closed these nodes: each changed shows so here, sent to neither the
  // session nor the panes, and each follower is told those that changed, for a page that draws them its own way.
  followed(opened: string[], closed: string[]): void {
    const opening = opened.filter((nodeId) => !this.#open.has(nodeId));
    const closing = closed.filter((nodeId) => !this.#closed.has(nodeId));
    if (!opening.length && !closing.length) return;
    for (const nodeId of opening) {
      this.#open.add(nodeId);
      this.#closed.delete(nodeId);
    }
    for (const nodeId of closing) {
      this.#open.delete(nodeId);
      this.#closed.add(nodeId);
    }
    for (const follower of [...this.#followers]) follower(opening, closing);
    this.changedInPage();
  }

  // follower is told the nodes each follow of another pane opened and closed, until the call answered is made.
  onFollowed(follower: (opened: string[], closed: string[]) => void): () => void {
    this.#followers.add(follower);
    return () => void this.#followers.delete(follower);
  }

  // The nodes shown open now, by their ids, against those shown open before: each opened since is opened and each
  // closed since is closed, sent together with the next pause; how a page that holds its open nodes itself, as a whole
  // root's page does, tells the session of a change.
  openNow(before: Iterable<string>, now: Iterable<string>): void {
    const [opened, closed] = changedFrom(before, now);
    if (opened.length) this.open(opened);
    if (closed.length) this.close(closed);
  }

  // The nodes shown closed now against those shown closed before, for a page whose nodes show open until closed, as a
  // root's groups of nodes may: each closed since is closed and each opened since is opened, sent with the next pause.
  closedNow(before: Iterable<string>, now: Iterable<string>): void {
    const [closed, opened] = changedFrom(before, now);
    if (closed.length) this.close(closed);
    if (opened.length) this.open(opened);
  }

  // The entries that are no node shown closed now against those shown closed before, by their keys: each closed since
  // is closed and each opened since is opened, sent with the next pause.
  entriesClosedNow(before: Iterable<string>, now: Iterable<string>): void {
    const [closed, opened] = changedFrom(before, now);
    for (const key of closed) {
      this.#openEntries.delete(key);
      this.#closedEntries.add(key);
      this.#sends(this.#entriesOpenedSince, this.#entriesClosedSince, key);
    }
    for (const key of opened) {
      this.#closedEntries.delete(key);
      this.#openEntries.add(key);
      this.#sends(this.#entriesClosedSince, this.#entriesOpenedSince, key);
    }
    if (closed.length || opened.length) this.changedInPage();
  }

  // Sends at once the opens and closes not sent yet, answering whether the session kept them: false when the send failed,
  // which failed is told; true when nothing was left to send.
  keptNow(): Promise<boolean> {
    if (this.#sending) clearTimeout(this.#sending);
    if (this.#sharing) clearTimeout(this.#sharing);
    this.#share();
    return this.#send();
  }

  // Lets go of nodeId in the page alone, sending nothing, as of the id a node had before an edit gave it another.
  forgot(nodeId: string): void {
    this.#open.delete(nodeId);
    this.#closed.delete(nodeId);
  }

  // The session said this page's nodes (held), with the changes not sent yet laid over them, and the nodes stillOpen
  // kept open, such as those whose branch is being read; none held only marks the session as having answered.
  answered(held: OpenNodesHeldIds | null, stillOpen: string[] = []): void {
    this.#isAnswered = true;
    if (held) {
      this.#open = new Set([...held.openNodeIds.filter((nodeId) => !this.#closedSince.has(nodeId)), ...this.#openedSince, ...stillOpen]);
      this.#closed = new Set([...held.closedNodeIds.filter((nodeId) => !this.#open.has(nodeId)), ...this.#closedSince]);
      this.#openEntries = new Set([...(held.openEntries ?? []).filter((key) => !this.#entriesClosedSince.has(key)), ...this.#entriesOpenedSince]);
      this.#closedEntries = new Set([...(held.closedEntries ?? []).filter((key) => !this.#openEntries.has(key)), ...this.#entriesClosedSince]);
    }
    this.changedInPage();
  }

  // nodeId, or an entry's key, undoes a change not sent yet (undone), or is to be sent as one (kept), once the person
  // pauses; nothing is sent before the session has said this page's nodes.
  #sends(undone: Set<string>, kept: Set<string>, nodeId: string): void {
    if (!this.#isAnswered || undone.delete(nodeId)) return;
    kept.add(nodeId);
    this.#sending ??= setTimeout(() => void this.#send(), this.pause);
  }

  // nodeId undoes a change not handed to the synced panes yet (undone), or is to be handed them as one (kept), once the
  // person pauses for the shorter pause of the sharing; nothing is handed on before the session has said this page's nodes.
  #shares(undone: Set<string>, kept: Set<string>, nodeId: string): void {
    if (!this.#isAnswered || undone.delete(nodeId)) return;
    kept.add(nodeId);
    this.#sharing ??= setTimeout(() => this.#share(), this.sharePause);
  }

  async #send(): Promise<boolean> {
    this.#sending = null;
    const opened = [...this.#openedSince];
    const closed = [...this.#closedSince];
    const entriesOpened = [...this.#entriesOpenedSince];
    const entriesClosed = [...this.#entriesClosedSince];
    for (const since of [this.#openedSince, this.#closedSince, this.#entriesOpenedSince, this.#entriesClosedSince]) since.clear();
    if (!opened.length && !closed.length && !entriesOpened.length && !entriesClosed.length) return true;
    // Entries are named only when some changed, so a page that keeps none sends what it always sent.
    const entries = entriesOpened.length || entriesClosed.length ? [entriesOpened, entriesClosed] : [];
    try {
      await this.sent().graphNodesShown(this.page, opened, closed, ...entries);
      return true;
    } catch (cause) {
      this.failed(reasonOf(cause), `Keeping the nodes opened and closed on ${this.page}`);
      return false;
    }
  }

  // Hands the panes synced with this page the nodes opened and closed since they were last handed them, once.
  #share(): void {
    this.#sharing = null;
    const opened = [...this.#sharedOpened];
    const closed = [...this.#sharedClosed];
    this.#sharedOpened.clear();
    this.#sharedClosed.clear();
    if (opened.length || closed.length) this.sharing()?.opened(opened, closed);
  }

  // Tells every listener the page draws differently, such as a branch that began or ended being read, though no node
  // opened or closed.
  changedInPage(): void {
    this.#version += 1;
    for (const listener of [...this.#listeners]) listener();
  }
}

// The nodes one pane shows open in an explorer tree: the page's open nodes (PageOpenNodes), with what an explorer tree
// adds to them: a node's branch read once when its entry left its entries out, a renamed node kept open by the id it had,
// and rows that are no node, open in the page alone.

export class OpenNodesShown {
  // The nodes shown open, kept by the session, and the keys of the rows open that are no node, such as a node's metrics,
  // which open in the page alone.
  readonly #kept: PageOpenNodes;
  readonly #rows = new Set<string>();
  // The nodes whose branch is being read, and the entry each open node's branch was last read for, so an open node whose
  // entries an answer left out is read once for that answer.
  readonly #opening = new Set<string>();
  readonly #readFor = new Map<string, ExplorerEntryData>();
  // Whether the session's open nodes for this page are being asked.
  #isAsking = false;

  constructor(
    // The page, as the session keeps its open nodes, such as knowledge-graph.
    readonly page: string,
    private readonly tree: () => OpenNodesTree,
    private readonly sent: () => OpenNodesSent,
    private readonly failed: TreeFailed,
    pause = SEND_PAUSE,
    sharing: () => OpenNodesShared | null = () => null,
    sharePause = SHARE_PAUSE,
  ) {
    this.#kept = new PageOpenNodes(page, sent, failed, pause, sharing, sharePause);
  }

  // A number that changes each time a node opens, closes or ends opening, for a view to draw again on.
  get version(): number {
    return this.#kept.version;
  }

  // listener is told of each change until the call answered is made.
  get changed(): (listener: () => void) => () => void {
    return this.#kept.changed;
  }

  // Whether the entry of key is shown open: a node by its id, or by the id it had before an edit gave it another, so a
  // renamed node stays open; a row by its key.
  isOpen(key: string): boolean {
    if (this.#rows.has(key) || this.#kept.isOpen(key)) return true;
    const first = this.tree().trees.firstIdOf(key);
    return first !== key && this.#kept.isOpen(first);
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
    await Promise.all(reads);
  }

  // Closes key, reading nothing; a node is sent with the next pause.
  close(key: string): void {
    if (!this.isOpen(key)) return;
    const trees = this.tree().trees;
    const first = trees.firstIdOf(key);
    if (!trees.nodeOf(key)) return void this.#rowChanged(() => this.#rows.delete(key));
    this.#readFor.delete(key);
    if (first !== key) this.#kept.forgot(first);
    this.#kept.close([key]);
  }

  // Another pane synced with this one opened and closed these nodes: each shows so here, sent on to neither the session
  // nor the panes, and each opened whose entry left its entries out reads its branch once, as a node kept open does.
  followed(opened: string[], closed: string[]): void {
    for (const nodeId of closed) this.#readFor.delete(nodeId);
    this.#kept.followed(opened, closed);
    const trees = this.tree().trees;
    const leftOut = opened.flatMap((nodeId) => {
      const entry = trees.entryOf(nodeId);
      return entry?.children_left_out && !this.#opening.has(nodeId) && this.#readFor.get(nodeId) !== entry ? [entry] : [];
    });
    for (const entry of leftOut) this.#readFor.set(entry.node.node_id, entry);
    leftOut.forEach((entry) => void this.#readBranch(entry.node.node_id, undefined));
  }

  // Closes key when open, else opens it, answering once its branch, when read, has landed.
  async toggle(key: string): Promise<void> {
    if (this.isOpen(key)) return this.close(key);
    await this.open([key]);
  }

  // A whole read of the trees for this page: the nodes the session says it shows open, with the opens and closes not
  // sent yet laid over them, and each node open whose branch is still being read, which the session keeps once that
  // read answers. A read for another page, or for no page, changes nothing.
  answered(said: TreeReadSaid): void {
    if (said.page !== this.page || said.openNodeIds === null) return;
    const opening = [...this.#opening].filter((nodeId) => this.#kept.isOpen(nodeId));
    this.#kept.answered({ openNodeIds: said.openNodeIds, closedNodeIds: [] }, opening);
  }

  // The pane shows trees read for another page, such as the File Explorer on the Knowledge Graph's tree: its own open
  // nodes are asked of the session once, each found in the trees by the id the graph holds it at now, which names an
  // area of a practice's root too (card 17d7688e8ff0); each that left its entries out is read in turn, the entries above
  // first.
  async askedOwn(): Promise<void> {
    if (this.#kept.isAnswered || this.#isAsking) return;
    this.#isAsking = true;
    try {
      const answer = (await this.sent().graphNodesShown(this.page, [], [])) as { open_node_ids?: string[] } | null;
      this.#kept.answered(null);
      await this.#openedAt(answer?.open_node_ids ?? []);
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
    if (!entry || !trees.nodeOf(key)) return Promise.resolve(this.#rowChanged(() => this.#rows.add(key)));
    // A node whose branch is held, such as an area holding its epics, opens with no read; a node kept open under it whose
    // entry left its entries out, as one closed over it at the last whole read, reads them once (drawn).
    if (!entry.children_left_out) return Promise.resolve(this.#kept.open([key])).then(() => this.drawn(trees));
    // The read names the page once the session has said its nodes, and so keeps it open itself.
    this.#kept.open([key], true);
    this.#readFor.set(key, entry);
    return this.#readBranch(key, this.#kept.isAnswered ? this.page : undefined);
  }

  // A row that is no node opened or closed, in the page alone.
  #rowChanged(change: () => void): void {
    change();
    this.#kept.changedInPage();
  }

  async #readBranch(nodeId: string, openedOn: string | undefined): Promise<void> {
    this.#opening.add(nodeId);
    this.#kept.changedInPage();
    try {
      await this.tree().openBranch(nodeId, openedOn);
    } finally {
      this.#opening.delete(nodeId);
      this.#kept.changedInPage();
    }
    // An answer dropped for trees read again while it was out, such as after a change of filter, is read again for them.
    this.drawn(this.tree().trees);
  }

  // The open nodes kept, by their ids, each opened once the trees hold its entry, the entries above read first.
  async #openedAt(kept: string[]): Promise<void> {
    let left = [...new Set(kept)];
    while (left.length) {
      const trees = this.tree().trees;
      const found = left.map((nodeId) => [nodeId, trees.placedEntryOf(nodeId)] as const);
      const held = found.flatMap(([, entry]) => (entry ? [entry] : []));
      if (!held.length) return;
      this.#kept.open(held.map((entry) => entry.node.node_id), true);
      left = found.filter(([, entry]) => !entry).map(([nodeId]) => nodeId);
      await Promise.all(held.filter((entry) => entry.children_left_out > 0).map((entry) => this.#readBranch(entry.node.node_id, undefined)));
    }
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

// The ids in now and not in before, and those in before and not in now.
function changedFrom(before: Iterable<string>, now: Iterable<string>): [string[], string[]] {
  const was = new Set(before);
  const is = new Set(now);
  return [[...is].filter((id) => !was.has(id)), [...was].filter((id) => !is.has(id))];
}

function reasonOf(cause: unknown): string {
  return cause instanceof Error ? cause.message : String(cause);
}
