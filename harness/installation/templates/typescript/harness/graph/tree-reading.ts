// The reading of a tree of nodes (TreeReading), the one way every app reads its trees: the roots of each practice once,
// with session.graph_trees, a node's branch only when a person opens it, with session.graph_branch, and, after an edit of
// the graph, only the entries the edit changed, never the trees whole again. It decides when a read is needed: for a want
// the trees held do not answer, while no read is out, and once a read out lands for what was owed while it was out. Each
// read is numbered through the tree's sending of edits (DrawnEdits), so an edit sent while a read is out is drawn again on
// what the read answers.
import type { CddApi, CddProgress } from '../../cdd-shared';
import type { ExplorerEntryData } from './graph';
import type { DrawnEdits, NodePlaces } from './drawn-edits';
import { ExplorerTrees } from './explorer-trees';
import type { MissedEdits } from './missed-edits';

// A node an edit changed, as the tree needs it: its practice, the path it stood at and the path it stands at now, null
// once removed. The app gives the type its session answers (the session's ChangedNodeData), so the base names nothing of
// the session.
export type NodeChanged = { practice: string; path: string; path_after: string | null };

// The reads of the session's graph a tree makes: its roots for the files listed, kept to a filter, with the nodes page,
// the page reading them, shows open, each with the entries below it; one node's branch for the same files and filter,
// null when the graph no longer holds that node, which the page it is opened on (openedOn) shows open from then on; and
// how many violations each node counts.
export interface TreeReads {
  graphTrees(paths: string[], filter: Record<string, unknown>, page?: string): Promise<unknown>;
  graphBranch(nodeId: string, paths: string[], filter: Record<string, unknown>, openedOn?: string): Promise<ExplorerEntryData | null>;
  graphViolationTotals(nodeIds: string[]): Promise<Record<string, number> | null>;
}

// What the trees shown were read with, which a branch opened later is read with too, and what else the session's answer
// depends on (answeredFor), such as the areas and patterns it lays over its graph: never sent, but a change of it reads
// the trees again; and the practices the trees are to hold (practices): never sent either, but a practice turned on that
// the trees neither hold nor were read for reads them again, while one turned off, or on again, is kept to in the page.
export type TreeReadWith = { filter: Record<string, unknown>; paths: string[]; answeredFor?: string; practices?: string[] };

// Whether a whole read of the trees is out, and each step the cdd server reported for it, newest last.
export type TreeReadProgress = { isReading: boolean; log: string[] };

// What a cdd server older than the page answers a whole read that names the page it is read for.
const PAGE_REFUSED = "unexpected keyword argument 'page'";

// How often a whole read under way asks the cdd server what it is doing, in milliseconds.
const PROGRESS_EVERY = 400;

// What a whole read said of the session's graph besides its trees: why it was read whole again, how many of the files
// listed it has not read yet, the page it was read for, none for no page, and the id of each node that page shows open,
// null when the session did not say, as a cdd server older than the page does not.
export type TreeReadSaid = { trees: ExplorerEntryData[]; rebuiltBecause: string; filesWaiting: number; page: string; openNodeIds: string[] | null };

// What a failed read is told to: the page's failures, shown on the guidance panel's error icon and sent to the chat.
export type TreeFailed = (reason: string, doing: string) => void;

// What the reading asks of the tree that holds it: what its panes want now, null while none wants any; whether any pane
// shows the tree from now on, and whether one shows it now; where a failure is told; a whole read the panes are told of;
// and that the last read out landed.
export interface TreeReadingHeld {
  wanted(): TreeReadWith | null;
  // The page a whole read is made for, which the session answers the open nodes of: the first pane shown that names one.
  page(): string;
  hasPanes(): boolean;
  isShown(): boolean;
  failed: TreeFailed;
  readWhole(): Promise<void>;
  landed(): void;
}

// A pane's own tree whose trees another tree takes once they land (TreeReading.takenFrom): whether it is still to be
// taken, its move to the tree that takes them, and the end of the taking either way.
export interface TreeTaken {
  isStill(): boolean;
  moved(): void;
  ended(): void;
}

// The trees session.graph_trees answered, or none for no answer; an answer that names no trees throws, saying what it
// answered, so a broken answer is told and never shown as an empty graph.
// What a whole read says once the tree it was out for was let go: no trees, since it holds none.
const NOTHING_HELD: TreeReadSaid = Object.freeze({ trees: [], rebuiltBecause: '', filesWaiting: 0, page: '', openNodeIds: null });

export function treesAnswered(answer: unknown, page = ''): TreeReadSaid {
  if (answer === null || answer === undefined) return { trees: [], rebuiltBecause: '', filesWaiting: 0, page, openNodeIds: null };
  const answered = (typeof answer === 'object' ? answer : {}) as { trees?: unknown; rebuilt_because?: unknown; files_waiting?: unknown; open_node_ids?: unknown };
  if (!Array.isArray(answered.trees)) throw new Error(`session.graph_trees answered no trees: ${JSON.stringify(answer)}`);
  const rebuiltBecause = typeof answered.rebuilt_because === 'string' ? answered.rebuilt_because : '';
  const filesWaiting = Array.isArray(answered.files_waiting) ? answered.files_waiting.length : 0;
  const openNodeIds = page && Array.isArray(answered.open_node_ids) ? (answered.open_node_ids as string[]) : null;
  return { trees: answered.trees as ExplorerEntryData[], rebuiltBecause, filesWaiting, page, openNodeIds };
}

// The reads of one tree and when each is made. A want the trees held already answer, read for the same files and the
// same filter but for fewer node types, or held for every practice wanted, needs no read. A whole read reads the roots
// and, with them, every branch the trees held, each put in its place before the trees are shown, so no entry the person
// opened closes or opens again one level at a time. A branch is read the first time its node opens. An edit of the graph
// reads again only the entries it changed, each in place, and an entry the graph no longer holds has the entry above it
// read again; the trees are read whole only once no entry above it is held either.
export class TreeReading {
  #shown: TreeReadWith | null = null;
  // The entries whose read again after an edit failed, each with the number of the edit it failed on: each is read again
  // at the next edit, until a read of it answers or a whole read asked after that edit lands, and each entry's run of
  // failures is told once.
  readonly #stale = new Map<string, number>();
  // The read again of each entry under way.
  readonly #underWay = new Map<string, Promise<boolean>>();
  // The read each entry owes once its read under way lands, for an edit told while that read was out, which it may have
  // asked before: one for every such edit, however many come.
  readonly #owedAfter = new Map<string, Promise<boolean>>();
  // How many times the session's answer for one want changed (answerChanged), and how many times it had when the trees
  // shown were asked for: a whole read asked before a change is read again.
  #answers = 0;
  #answersShown = 0;
  // How many times the trees were let go: a whole read out when they were is dropped as it lands, so a tree let go
  // holds no trees and says it holds none.
  #lettings = 0;
  // Whether the trees were read for what the panes want yet: until then a change of it waits for the first read.
  #hasRead = false;
  // How many reads of the trees are out, the whole read out now, which another tree may take the trees of once it lands
  // (takenFrom), and what is to be read once the last of them lands: the trees, when the want changed while they were
  // read, since that read may have asked before the change, unless they hold what is wanted then; the counts, when what
  // is counted changed, since a read of the trees may reach the server after the change did.
  #out = 0;
  #reading: Promise<TreeReadSaid> | null = null;
  #treesOwed = false;
  #countsOwed = false;
  // The want the last whole read was asked for; null before any, or once a read whole is owed while the tree is hidden.
  #readKey: string | null = null;
  // Where a whole read's progress is asked for and shown; none until the tree follows it (progressFrom).
  #progress: { api: CddApi; shown: (reading: TreeReadProgress) => void; every: number } | null = null;
  // The steps the cdd server reported for the reads out now, and which following of them is the current one.
  #readLog: string[] = [];
  #progressRuns = 0;
  // Whether the session refused the page a whole read named, as a cdd server older than the page does.
  #isPageRefused = false;

  constructor(
    // The tree's sending of edits, which draws every read and every edit on the trees.
    readonly drawn: DrawnEdits<ExplorerTrees>,
    // The trees shown now, with every edit sent since drawn on them.
    private readonly treesNow: () => ExplorerTrees,
    // The session's reads, as the page has them now.
    private readonly reads: () => TreeReads,
    // The edits the tree missed while hidden, which number every edit seen.
    private readonly missed: MissedEdits,
    private readonly held: TreeReadingHeld,
    // The pane, as its failures name it, such as "the Graph app's tree".
    private readonly pane: string,
    // What the trees the sending holds already were read with, null when it holds none read yet.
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

  get hasRead(): boolean {
    return this.#hasRead;
  }

  // Whether trees are being read now.
  get isReading(): boolean {
    return this.#out > 0;
  }

  // Whether the counts are owed a read once the reads out land.
  get isCountsOwed(): boolean {
    return this.#countsOwed;
  }

  // The tree follows each whole read's progress: while one is out, the cdd server's newest step is asked for every so
  // often and shown with the steps before it; shown once more, as read no longer, when the last read lands.
  progressFrom(api: CddApi, shown: (reading: TreeReadProgress) => void, every = PROGRESS_EVERY): void {
    this.#progress = { api, shown, every };
  }

  // Whether wanted is to be read whole: a want the last whole read was not asked for and the trees held do not answer.
  // A want they answer becomes the one asked for.
  isToRead(wanted: TreeReadWith | null): boolean {
    const key = this.#keyOf(wanted);
    if (key !== this.#readKey && !(this.#readKey !== null && this.holds(wanted))) return true;
    this.#readKey = key;
    return false;
  }

  // Whether the trees held already have every node of wanted: read for the same files and with the same filter but for
  // the node types, which held every type or each of the types wanted, and holding, or read for, each practice wanted.
  holds(wanted: TreeReadWith | null): boolean {
    const held = this.#shown;
    if (!held || !wanted || this.#answersShown !== this.#answers || held.answeredFor !== wanted.answeredFor || held.paths.join('\n') !== wanted.paths.join('\n') || !isSameBesideTypes(held.filter, wanted.filter)) return false;
    const turnedOn = (wanted.practices ?? []).filter((practice) => !(held.practices ?? []).includes(practice));
    if (!this.holdsPractices(turnedOn)) return false;
    const heldTypes = typesOf(held.filter);
    const wantedTypes = typesOf(wanted.filter);
    return heldTypes.length === 0 || (wantedTypes.length > 0 && wantedTypes.every((type) => heldTypes.includes(type)));
  }

  // Whether the trees held have the root of each practice of practices, so turning practices on and off shows them by
  // keeping the trees to them in the page, with no read.
  holdsPractices(practices: string[]): boolean {
    const held = this.trees.practicesHeld;
    return this.#shown !== null && practices.every((practice) => held.includes(practice));
  }

  // Whether these trees hold, or are being read whole for, what wanted wants, so another tree may take them.
  hasTreesFor(wanted: TreeReadWith): boolean {
    if (this.#out > 0) return this.#reading !== null;
    return this.holds(wanted);
  }

  // Reads the trees for what the panes want, again while they wanted another read by the time one answered, and answers
  // what the last read said. Once the last read out lands, reads what was owed while it was out.
  readWanted(): Promise<TreeReadSaid> {
    const reading = this.#readWantedNow();
    this.#reading = reading;
    const landed = () => {
      if (this.#reading === reading) this.#reading = null;
    };
    reading.then(landed, landed);
    return reading;
  }

  async #readWantedNow(): Promise<TreeReadSaid> {
    this.#hasRead = true;
    this.#out += 1;
    if (this.#out === 1) void this.#followProgress();
    try {
      for (;;) {
        const wanted = this.held.wanted();
        const asked = this.#keyOf(wanted);
        this.#readKey = asked;
        const said = await this.read(wanted && this.#readWith(wanted), () => !this.held.hasPanes() || asked === this.#keyOf(this.held.wanted()));
        if (said) return said;
      }
    } finally {
      this.#out -= 1;
      if (this.#out === 0) {
        this.#progress?.shown({ isReading: false, log: [...this.#readLog] });
        this.#readOwed();
      }
    }
  }

  // The trees another tree's reading (own) holds, or reads now, taken as these trees once they land, in place of a read
  // of its own, and the tree taken from moved here (taken.moved), so the trees are held once. Answers what the read said;
  // trees already held say nothing new. Trees that no longer serve what the panes want are read here instead; a read of
  // them that failed is told as this tree's.
  async takenFrom(own: TreeReading, taken: TreeTaken): Promise<TreeReadSaid> {
    this.#hasRead = true;
    this.#out += 1;
    const started = this.drawn.reading();
    try {
      const said = await (own.#reading ?? Promise.resolve({ ...NOTHING_HELD, trees: own.trees.entries }));
      const wanted = this.held.wanted();
      if (own.#shown === null || !taken.isStill() || wanted === null || !isSharedWith(wanted, own.#shown)) return await this.readWanted();
      this.#shown = own.#shown;
      this.#answersShown = this.#answers;
      this.drawn.read(own.trees, started);
      taken.moved();
      this.#readKey = this.#keyOf(this.held.wanted());
      return said;
    } finally {
      taken.ended();
      this.drawn.abandoned(started);
      this.#out -= 1;
      if (this.#out === 0) this.#readOwed();
    }
  }

  // Shows the cdd server's newest step while a whole read is out, each new step once; a step that does not come is left
  // out, since the read itself still answers or fails.
  async #followProgress(): Promise<void> {
    const progress = this.#progress;
    if (!progress) return;
    const run = ++this.#progressRuns;
    const isUnderWay = () => this.#out > 0 && run === this.#progressRuns;
    this.#readLog = [];
    progress.shown({ isReading: true, log: [] });
    while (isUnderWay()) {
      const steps = await progress.api.post<CddProgress[]>('/cdd/progress', {}).catch(() => null);
      const newest = steps?.at(-1)?.message;
      if (newest && isUnderWay() && this.#readLog.at(-1) !== newest) {
        this.#readLog = [...this.#readLog, newest];
        progress.shown({ isReading: true, log: this.#readLog });
      }
      if (isUnderWay()) await new Promise((resolve) => setTimeout(resolve, progress.every));
    }
  }

  // The trees are to be read again once the reads out land, unless they hold what is wanted then.
  owesTrees(): void {
    this.#treesOwed = true;
  }

  // The counts are to be read again once the reads out land, or by the next read when none has been made yet.
  owesCounts(): void {
    this.#countsOwed = true;
  }

  // Reads again how many violations each entry held counts, and draws them on the trees held, never reading the trees.
  // While trees are read, the counts are read once the last read lands; counts answered for trees another read has
  // replaced since are read again for the trees held then.
  async countAgain(): Promise<void> {
    if (this.#out > 0) return this.owesCounts();
    this.#countsOwed = false;
    for (;;) {
      const current = this.#shown;
      const nodeIds = this.trees.nodeIds;
      if (!current || !nodeIds.length) return;
      const started = this.drawn.reading();
      try {
        const totals = await this.reads().graphViolationTotals(nodeIds);
        if (this.#out > 0) return this.owesCounts();
        if (current !== this.#shown) continue;
        this.drawn.readInto((trees) => trees.withTotals(totals ?? {}), started);
        return;
      } catch (cause) {
        this.held.failed(reasonOf(cause), `Reading again the violations counted in ${this.pane}`);
        return;
      } finally {
        this.drawn.abandoned(started);
      }
    }
  }

  // Once the last read of the trees lands: the trees owed, else the counts owed, since a read of the trees reads the
  // counts after it. Trees owed while the panes want none show none, since nothing is read whole then.
  #readOwed(): void {
    const isTreesOwed = this.#treesOwed;
    this.#treesOwed = false;
    if (isTreesOwed && !this.held.hasPanes()) this.#readKey = null;
    else if (isTreesOwed && this.held.wanted() === null) this.readNothing();
    else if (isTreesOwed && !this.holds(this.held.wanted())) void this.readWholeWhenShown();
    else if (this.#countsOwed) void this.countAgain();
    this.held.landed();
  }

  // The filter the trees are read with for wanted: wanted's own, but for its node types while the trees held were read
  // for the same files with the same filter beside them, which become every type either read, so a stage turned off and
  // on again finds its nodes held.
  #readWith(wanted: TreeReadWith): TreeReadWith {
    const held = this.#shown;
    if (!held || held.paths.join('\n') !== wanted.paths.join('\n') || !isSameBesideTypes(held.filter, wanted.filter)) return wanted;
    const heldTypes = typesOf(held.filter);
    const chosen = typesOf(wanted.filter);
    if (!heldTypes.length || !chosen.length) {
      const { types: _types, ...beside } = wanted.filter;
      return { ...wanted, filter: beside };
    }
    if (chosen.every((type) => heldTypes.includes(type))) return { ...wanted, filter: held.filter };
    return { ...wanted, filter: { ...wanted.filter, types: [...chosen, ...heldTypes.filter((type) => !chosen.includes(type))] } };
  }

  // Reads the trees whole for readWith, for the page the panes show them on, with every branch the trees held that the
  // answer did not open already, while isStill says the panes still want that read; answers what the read said, or null
  // when they wanted another read by the time it answered, which is then made. readWith null reads nothing and shows no
  // trees. A whole read asked once the edits seen through then had come lets go of them, and of the entries stale since.
  // A read out when the tree was let go is dropped, saying no trees.
  async read(readWith: TreeReadWith | null, isStill: () => boolean): Promise<TreeReadSaid | null> {
    const started = this.drawn.reading();
    const asked = this.missed.seen;
    const answers = this.#answers;
    const lettings = this.#lettings;
    const page = this.held.page();
    try {
      const reads = this.reads();
      const said = treesAnswered(readWith ? await this.#treesFor(reads, readWith, page) : null, page);
      const answered = new ExplorerTrees(said.trees);
      const leftOut = this.trees.branchesHeld.filter((nodeId) => !isOpenedIn(answered, nodeId));
      const branches = readWith ? await Promise.all(leftOut.map((nodeId) => reads.graphBranch(nodeId, readWith.paths, readWith.filter))) : [];
      if (lettings !== this.#lettings) return NOTHING_HELD;
      if (!isStill()) return null;
      this.#shown = readWith;
      this.#answersShown = answers;
      this.drawn.read(branches.reduce((read, branch) => (branch ? read.withBranch(branch) : read), answered), started);
      this.missed.heldThrough(asked);
      for (const [nodeId, seen] of this.#stale) if (seen <= asked) this.#stale.delete(nodeId);
      return said;
    } finally {
      this.drawn.abandoned(started);
    }
  }

  // The trees for readWith, read for page while the session takes a page; a session that refuses the page, as a cdd
  // server older than the page does until it is started again, is read without it from then on, so the tree shows, its
  // open nodes kept in the page alone.
  async #treesFor(reads: TreeReads, readWith: TreeReadWith, page: string): Promise<unknown> {
    if (!page || this.#isPageRefused) return reads.graphTrees(readWith.paths, readWith.filter);
    try {
      return await reads.graphTrees(readWith.paths, readWith.filter, page);
    } catch (cause) {
      if (!reasonOf(cause).includes(PAGE_REFUSED)) throw cause;
      this.#isPageRefused = true;
      return reads.graphTrees(readWith.paths, readWith.filter);
    }
  }

  // Shows no trees, as after a read that failed, so an edit sent after it is drawn on no trees, never on those read
  // before.
  readNothing(): void {
    this.#shown = null;
    this.drawn.read(ExplorerTrees.NONE, this.drawn.reading());
  }

  // Lets go of the trees held, and of the entries stale: shown again, they are read whole.
  letGo(): void {
    this.#lettings += 1;
    this.#readKey = null;
    this.#stale.clear();
    this.readNothing();
  }

  // The session's answer for the same want changed, such as the areas the page narrows its graph to.
  answerChanged(): void {
    this.#answers += 1;
  }

  // The trees read whole now while a pane shows them, else once one shows them again.
  readWholeWhenShown(): Promise<void> {
    if (this.held.isShown()) return this.held.readWhole();
    this.#readKey = null;
    return Promise.resolve();
  }

  // A want as one text, with the changes of the session's answer it was asked after.
  #keyOf(wanted: TreeReadWith | null): string {
    return `${keyOf(wanted)}\n${this.#answers}`;
  }

  // The entries a closed entry left out, read with what the trees were read with, put in its place; openedOn, the page
  // the person opened it on, shows it open from then on. An answer is dropped when it started before the trees shown
  // now were read (DrawnEdits.readInto), or when the trees were read with another filter or files since.
  async openBranch(nodeId: string, openedOn?: string): Promise<void> {
    const started = this.drawn.reading();
    try {
      const current = this.#shown;
      const branch = current && (await this.reads().graphBranch(nodeId, current.paths, current.filter, openedOn));
      if (branch && current === this.#shown) this.drawn.readInto((trees) => trees.withBranch(branch), started);
    } catch (cause) {
      this.held.failed(reasonOf(cause), `Opening ${nodeId} in ${this.pane}`);
    } finally {
      this.drawn.abandoned(started);
    }
  }

  // Reads again the entries that show the nodes an edit changed, with every entry whose read again failed before: an
  // entry open stays open, so the tree keeps its open entries and where it is scrolled to.
  async readChanged(changed: NodeChanged[]): Promise<void> {
    const stale = [...this.#stale.keys()].filter((nodeId) => this.trees.nodeOf(nodeId));
    await this.#readEachAgain([...entriesToReadAgain(this.trees, changed, this.drawn.places), ...stale]);
  }

  // Reads again the root of each practice the trees show, for a change log that cannot say which nodes changed.
  async readRootsAgain(): Promise<void> {
    await this.#readEachAgain(practiceRoots(this.trees));
  }

  // Reads again the root of practice and every branch the trees hold under it, each put in its place, so its entries
  // open stay open: for a run of edits too long to keep one by one while hidden.
  async readPracticeAgain(practice: string): Promise<void> {
    const current = this.#shown;
    if (current === null) return this.readWholeWhenShown();
    const root = rootOf(this.trees.entries, practice);
    if (!root) return;
    const nodeId = root.node.node_id;
    const held = new ExplorerTrees([root]).branchesHeld.filter((each) => each !== nodeId);
    const started = this.drawn.reading();
    try {
      const reads = this.reads();
      const [rootBranch, ...branches] = await Promise.all([nodeId, ...held].map((each) => reads.graphBranch(each, current.paths, current.filter)));
      if (current !== this.#shown) return;
      if (!rootBranch) return void (await this.readWholeWhenShown());
      this.drawn.readInto((trees) => branches.reduce((read, branch) => (branch ? read.withBranch(branch) : read), trees.withReplaced(nodeId, rootBranch)), started);
    } catch (cause) {
      this.held.failed(reasonOf(cause), `Reading the ${practice} tree again in ${this.pane} after a run of edits of the graph`);
      this.#stale.set(nodeId, this.missed.next());
    } finally {
      this.drawn.abandoned(started);
    }
  }

  // While no read has answered, no entry can show the edit, and the read out may have begun before it, so the trees are
  // read whole again; once a read has answered, the entries are read again even when it answered none.
  async #readEachAgain(nodeIds: string[]): Promise<void> {
    if (this.#shown === null) return this.readWholeWhenShown();
    const thisEdit = new Map<string, Promise<boolean>>();
    const read = await Promise.all([...new Set(nodeIds)].map((nodeId) => this.#readAgainOrAbove(nodeId, thisEdit)));
    if (read.includes(false)) await this.readWholeWhenShown();
  }

  // Two entries of one edit that walk up to the same entry above read it once (thisEdit); a later edit owes it a read.
  async #readAgainOrAbove(nodeId: string, thisEdit: Map<string, Promise<boolean>>): Promise<boolean> {
    for (let reading: string | undefined = nodeId; reading; reading = entryAbove(this.trees, reading)?.node.node_id) {
      const asked = thisEdit.get(reading) ?? this.#readAgain(reading);
      thisEdit.set(reading, asked);
      if (await asked) return true;
    }
    return false;
  }

  #readAgain(nodeId: string): Promise<boolean> {
    const owed = this.#owedAfter.get(nodeId);
    if (owed) return owed;
    const underWay = this.#underWay.get(nodeId);
    if (underWay) return this.#owedOnceLanded(nodeId, underWay);
    const reading = this.#readOnce(nodeId).finally(() => this.#underWay.delete(nodeId));
    this.#underWay.set(nodeId, reading);
    return reading;
  }

  #owedOnceLanded(nodeId: string, underWay: Promise<boolean>): Promise<boolean> {
    const owed = underWay.then(() => {
      this.#owedAfter.delete(nodeId);
      return this.#readAgain(nodeId);
    });
    this.#owedAfter.set(nodeId, owed);
    return owed;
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
      if (!this.#stale.has(nodeId)) this.held.failed(reasonOf(cause), `Reading ${nodeId} again in ${this.pane} after an edit of the graph`);
      this.#stale.set(nodeId, this.missed.next());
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
export function entriesToReadAgain(trees: ExplorerTrees, changed: NodeChanged[], places: NodePlaces): string[] {
  const found = new Set<string>();
  for (const node of changed) {
    for (const path of pathsToReadAgain(node)) {
      const entry = path ? placedAt(trees.entries, node.practice, path, places) : rootOf(trees.entries, node.practice);
      if (entry) found.add(entry.node.node_id);
    }
  }
  return [...found];
}

// Whether trees answered the entry of nodeId with every entry below it, as a page's open node comes with a whole read.
function isOpenedIn(trees: ExplorerTrees, nodeId: string): boolean {
  const opened = trees.entryOf(nodeId);
  return opened !== null && opened.children.length > 0 && opened.children_left_out === 0;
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

function pathsToReadAgain({ path, path_after }: NodeChanged): string[] {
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

// Whether one read serves two wants: the same files, the same answer and the same filter but for node types.
export function isSharedWith(one: TreeReadWith, other: TreeReadWith): boolean {
  return one.paths.join('\n') === other.paths.join('\n') && (one.answeredFor ?? '') === (other.answeredFor ?? '') && isSameBesideTypes(one.filter, other.filter);
}

// The want one read of two that share it reads: the node types of both, every type when either names none, and the
// practices of both, every practice when either names none.
export function joinedWant(one: TreeReadWith, other: TreeReadWith): TreeReadWith {
  const types = typesOf(one.filter);
  const otherTypes = typesOf(other.filter);
  const { types: _types, ...beside } = one.filter;
  const filter = types.length && otherTypes.length ? { ...beside, types: [...types, ...otherTypes.filter((type) => !types.includes(type))] } : beside;
  const { practices: _practices, ...rest } = one;
  if (!one.practices || !other.practices) return { ...rest, filter };
  return { ...rest, filter, practices: [...one.practices, ...other.practices.filter((practice) => !one.practices!.includes(practice))] };
}

// The node types filter keeps nodes of; none, every type, when it names none.
function typesOf(filter: Record<string, unknown>): string[] {
  return (filter.types as string[] | undefined) ?? [];
}

// Whether two filters keep the same nodes but for their node types.
function isSameBesideTypes(one: Record<string, unknown>, other: Record<string, unknown>): boolean {
  const { types: _one, ...oneBeside } = one;
  const { types: _other, ...otherBeside } = other;
  return JSON.stringify(sortedKeys(oneBeside)) === JSON.stringify(sortedKeys(otherBeside));
}

function sortedKeys(filter: Record<string, unknown>): [string, unknown][] {
  return Object.entries(filter).sort(([one], [other]) => one.localeCompare(other));
}

// A want as one text, so a want asked again with the same filter and files is the same want.
function keyOf(wanted: TreeReadWith | null): string {
  return wanted ? `${JSON.stringify(wanted.filter)}\n${wanted.paths.join('\n')}\n${wanted.answeredFor ?? ''}\n${(wanted.practices ?? []).join(',')}` : 'null';
}

function reasonOf(cause: unknown): string {
  return cause instanceof Error ? cause.message : String(cause);
}
