// The trees of nodes a pane shows, read the one way every app reads them (NodeTree): the roots of each practice once,
// with session.graph_trees, a node's branch only when a person opens it, with session.graph_branch, and, after an edit
// of the graph, only the entries the edit changed, never the trees whole again. Each read is numbered through the pane's
// sending of edits (DrawnEdits), so an edit sent while a read is out is drawn again on what the read answers.
import type { CddApi, CddProgress } from '../../cdd-shared';
import type { ExplorerEntryData } from './graph';
import { DrawnEdits, type NodePlaces, type PageSending, type Saving } from './drawn-edits';
import { ExplorerTrees, carryFirstIds, placeGiven } from './explorer-trees';
import type { ChangesShown, GraphChangesFollowed } from './graph-changes-followed';

// A node an edit changed, as the tree needs it: its practice, the path it stood at and the path it stands at now, null
// once removed. The app gives the type its session answers (the session's ChangedNodeData), so the base names nothing of
// the session.
export type NodeChanged = { practice: string; path: string; path_after: string | null };

// The reads of the session's graph a tree makes: its roots for the files listed, kept to a filter, one node's branch for
// the same files and filter, null when the graph no longer holds that node, and how many violations each node counts.
export interface TreeReads {
  graphTrees(paths: string[], filter: Record<string, unknown>): Promise<unknown>;
  graphBranch(nodeId: string, paths: string[], filter: Record<string, unknown>): Promise<ExplorerEntryData | null>;
  graphViolationTotals(nodeIds: string[]): Promise<Record<string, number> | null>;
}

// What the trees shown were read with, which a branch opened later is read with too, and what else the session's answer
// depends on (answeredFor), such as the areas and patterns it lays over its graph: never sent, but a change of it reads
// the trees again; and the practices the trees are to hold (practices): never sent either, but a practice turned on that
// the trees neither hold nor were read for reads them again, while one turned off, or on again, is kept to in the page.
export type TreeReadWith = { filter: Record<string, unknown>; paths: string[]; answeredFor?: string; practices?: string[] };

// Whether a whole read of the trees is out, and each step the cdd server reported for it, newest last.
export type TreeReadProgress = { isReading: boolean; log: string[] };

// How often a whole read under way asks the cdd server what it is doing, in milliseconds.
const PROGRESS_EVERY = 400;

// How many nodes of one practice a hidden pane keeps the edits it missed of: past it, the pane keeps one mark to read
// that practice's tree again once shown in their place, so a pane hidden for a long run of edits holds no more than
// this (sixth judge of card 17d7688e8ff0, fault 1).
export const MISSED_NODES_KEPT = 20;

// What a whole read said of the session's graph besides its trees: why it was read whole again, and how many of the
// files listed it has not read yet.
export type TreeReadSaid = { trees: ExplorerEntryData[]; rebuiltBecause: string; filesWaiting: number };

// What a failed read is told to: the page's failures, shown on the guidance panel's error icon and sent to the chat.
export type TreeFailed = (reason: string, doing: string) => void;

// A pane showing a tree, as it joins it (NodeTree.joinedBy): what it wants the trees read with now, null while it wants
// none; whether it is shown now, always when it never says; what it counts on the trees, such as the rules the guidance
// panel counts; what it does with a whole read of the trees the base makes, such as saying the pane reads until it lands;
// what it shows of the trees and of the edits sent through them, each time either changes, for a tree the page holds;
// and where its failures are told, when not where the tree's are.
export interface TreePane {
  wanted(): TreeReadWith | null;
  isShown?(): boolean;
  counted?(): string;
  readsWhole(reading: Promise<TreeReadSaid>): Promise<void>;
  shows?(trees: ExplorerTrees, saving: Saving): void;
  failed?: TreeFailed;
}

// Which tree a pane that may share the page's tree shows (NodeTree.sharedBy): the page's, while its want differs from
// the want of the panes joined there by node types alone; its own, while it differs beside them, while a pane joined
// there wants nothing yet, and while its own holds or reads the trees the page's takes from it once they land.
export type TreeSide = 'page' | 'own';

// A pane joined to the page's tree as one that may share it (NodeTree.sharedBy): the tree it shows now, which side that
// is, its check of what it wants, and its leaving.
export interface TreeShared<Changed extends NodeChanged> {
  readonly tree: NodeTree<Changed>;
  readonly side: TreeSide;
  wantChecked(): void;
  leave(): void;
}

// A pane that may share the page's tree, with its own tree, where it stands, and whether the page's tree is taking the
// trees its own reads (NodeTree.#takenFrom), which then decides where it stands.
type Guest<Changed extends NodeChanged> = { pane: TreePane; own: NodeTree<Changed>; side: TreeSide; told: (side: TreeSide) => void; isTaken: boolean };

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

// The trees the panes joined show and how they are read, and when. Each pane joins it saying what it wants the trees read
// with (joinedBy, TreePane); a page may hold it, so it lives on while no pane shows it (fromPage). A
// want the trees held already answer, read for the same files and the same filter but for fewer node types, or held for
// every practice wanted, is shown by keeping the trees to it in the page, with no read. A whole read reads the roots and, with them, every branch the trees held,
// each put in its place before the trees are shown, so no entry the person opened closes or opens again one level at a
// time; it is made only on opening the pane and on a change of the files or of a filter the trees do not already
// answer. A branch is read the first time its node opens. An edit of the graph reads again only the entries it changed,
// each in place, and an entry the graph no longer holds has the entry above it read again; the trees are read whole
// only once no entry above it is held either.
export class NodeTree<Changed extends NodeChanged> implements ChangesShown<Changed> {
  #shown: TreeReadWith | null = null;
  // The entries whose read again after an edit failed, each with the number of the edit it failed on: each is read again
  // at the next edit, until a read of it answers or a whole read asked after that edit lands, and each entry's run of
  // failures is told once.
  readonly #stale = new Map<string, number>();
  // The read again of each entry under way, so two entries that walk up to the same entry above them read it once.
  readonly #underWay = new Map<string, Promise<boolean>>();
  // The panes joined, each saying what it wants, whether it shows and what it counts (TreePane): a tree no pane shows is
  // hidden, reads nothing and keeps the edits it misses.
  readonly #panes = new Set<TreePane>();
  // The panes that show the tree only while what they want differs from what the panes joined want by node types alone
  // (sharedBy), each with its own tree for when it does not.
  readonly #guests = new Set<Guest<Changed>>();
  // How many times the session's answer for one want changed (answerChanged), and how many times it had when the trees
  // shown were asked for: a whole read asked before a change is read again.
  #answers = 0;
  #answersShown = 0;
  // Whether the trees were read for what the pane wants yet: until then a change of it waits for the first read.
  #hasRead = false;
  // How many reads of the trees are out, and what is to be read once the last of them lands: the trees, when the want
  // changed while they were read, since that read may have asked before the change, unless they hold what is wanted
  // then; the counts, when what is counted changed, since a read of the trees may reach the server after the change did.
  #out = 0;
  // The whole read of the trees out now, which a page's tree may take the trees of once it lands (#takenFrom).
  #reading: Promise<TreeReadSaid> | null = null;
  #treesOwed = false;
  #countsOwed = false;
  // Whether a pane joined shows the trees, as it was at the last check of the wants: hidden, the tree reads nothing, and
  // keeps each edit of the graph it missed to read the entries it changed once shown again; it joins the page's sending
  // of edits while shown (#leavesDrawing), so an edit made in another pane is drawn on it at once.
  #wasShown = false;
  #leavesDrawing: (() => void) | null = null;
  // The page's following of the graph's changes, for a tree the page holds (fromPage): the tree follows it while a pane is
  // joined or the page keeps it following (followsChanges), so a tree no pane shows still keeps the edits it misses.
  #changes: GraphChangesFollowed<Changed> | null = null;
  #followers = 0;
  // Whether the page holds the tree (fromPage), so the tree, not its pane, joins the page's sending while shown.
  #isPages = false;
  #following: { leave: () => void } | null = null;
  // What the panes count on the trees, as it was at the last check: a change of it alone reads the counts again, never
  // the trees; null until a pane joined.
  #lastCounted: string | null = null;
  // The edits of the graph the pane missed while hidden, each numbered as it came (#editsSeen), and the number of the last
  // that could not say which nodes changed (0: none): a whole read lets go only those that came before it asked the
  // session, since it holds none of those after (sixth judge of card 17d7688e8ff0, fault 2). Each names its node by the
  // paths it stood and stands at as of the last edit missed, carried through every edit missed after it, so it is
  // found where the graph names it now, as an edit shown at once is (MissedEdit.carriedThrough).
  // One edit is kept for each node, the edits on it made one (MissedEdit.followedBy); past MISSED_NODES_KEPT nodes of a
  // practice, its edits give way to one mark to read that practice's tree again, with the number of its last edit.
  readonly #missed: { changed: MissedEdit; seen: number }[] = [];
  readonly #practicesMissed = new Map<string, number>();
  #missedRootsAt = 0;
  #editsSeen = 0;
  // Whether the pane was shown again while a read was out: the edits it missed are read once the last read lands.
  #shownAgainOwed = false;
  // The want the last whole read was asked for; null before any, or once a read whole is owed while the pane is hidden.
  #readKey: string | null = null;
  // Where a whole read's progress is asked for and shown; none until the pane follows it (progressFrom).
  #progress: { api: CddApi; shown: (reading: TreeReadProgress) => void; every: number } | null = null;
  // The steps the cdd server reported for the reads out now, and which following of them is the current one.
  #readLog: string[] = [];
  #progressRuns = 0;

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
    // What the trees the pane's sending holds already were read with, null when it holds none read yet.
    readWithGiven: TreeReadWith | null = null,
  ) {
    this.#shown = readWithGiven;
  }

  // A tree held by the page rather than by one pane, so a pane taken off the page and put on it again finds it: its trees
  // and their sending (DrawnEdits) are its own, drawn on the page's sending (page) while a pane shows it, and each change
  // of them is shown on the panes joined (TreePane.shows).
  static fromPage<Changed extends NodeChanged>(page: PageSending<ExplorerTrees>, changes: GraphChangesFollowed<Changed>, reads: () => TreeReads, fail: TreeFailed, pane: string): NodeTree<Changed> {
    const held: { trees: ExplorerTrees; tree: NodeTree<Changed> | null } = { trees: ExplorerTrees.NONE, tree: null };
    const drawn = new DrawnEdits<ExplorerTrees>(ExplorerTrees.NONE, (trees, saving) => {
      held.trees = trees;
      if (held.tree) held.tree.#shows(trees, saving);
    }, carryFirstIds, page, placeGiven);
    held.tree = new NodeTree<Changed>(drawn, () => held.trees, reads, fail, pane);
    held.tree.#changes = changes;
    held.tree.#isPages = true;
    return held.tree;
  }

  // The page keeps the tree following the graph's changes while it is open, shown or not, until the call answered is
  // made, so a pane put on the page again reads only what the edits it missed changed.
  followsChanges(): () => void {
    this.#followed(1);
    let isFollowing = true;
    return () => {
      if (isFollowing) this.#followed(-1);
      isFollowing = false;
    };
  }

  #followed(by: number): void {
    this.#followers += by;
    if (this.#followers > 0 && !this.#following && this.#changes) this.#following = this.#changes.join(this);
    if (this.#followers > 0 || !this.#following) return;
    this.#following.leave();
    this.#following = null;
  }

  get trees(): ExplorerTrees {
    return this.treesNow();
  }

  #shows(trees: ExplorerTrees, saving: Saving): void {
    for (const pane of [...this.#panes, ...this.#guestsOnPage().map((guest) => guest.pane)]) pane.shows?.(trees, saving);
  }

  // What the trees shown were read with; null before a read has answered, or after one read for nothing.
  get shown(): TreeReadWith | null {
    return this.#shown;
  }

  // pane shows the trees from now on, until it leaves, as a pane taken off the page does: the tree lives on without it,
  // and, shown again by a pane, reads again only the entries the edits it missed changed. What the panes counted when the
  // first joined is the count the next check compares with.
  joinedBy(pane: TreePane): { leave: () => void } {
    this.#panes.add(pane);
    this.#lastCounted ??= this.#countedNow();
    this.#followed(1);
    return {
      leave: () => {
        if (!this.#panes.delete(pane)) return;
        this.#followed(-1);
        // With no pane joined left, a pane that may share the tree no longer waits on one's want.
        if (!this.#panes.size) for (const guest of this.#guests) this.#decide(guest);
        this.#left();
      },
    };
  }

  // pane shows this tree, the page's, while what it wants differs from what the panes joined (joinedBy) want by node types
  // alone, so one read serves them all, read for the types each wants and kept by each to its own; else it shows own, a
  // tree of its own, as before; and neither while a pane joined wants nothing yet, since that pane's want decides. With
  // a pane joined, where it stands is decided at this tree's own check (wantChecked), which the panes joined make once
  // the page has drawn what each wants; with none, at its own check, keeping where it stands, its own tree at first.
  // told is told each time where it stands changes.
  sharedBy(pane: TreePane, own: NodeTree<Changed>, told: (side: TreeSide) => void = () => undefined): TreeShared<Changed> {
    const guest: Guest<Changed> = { pane, own, side: 'own', told, isTaken: false };
    const ownJoined = own.joinedBy({ ...pane, isShown: () => isPaneShown(pane) && guest.side === 'own' });
    this.#guests.add(guest);
    const page = this;
    return {
      get tree() {
        return guest.side === 'page' ? page : own;
      },
      get side() {
        return guest.side;
      },
      wantChecked: () => {
        if (!this.#panes.size) this.#decide(guest);
        if (guest.side === 'page' || this.#panes.size) this.wantChecked();
        own.wantChecked();
      },
      leave: () => {
        if (!this.#guests.delete(guest)) return;
        ownJoined.leave();
        this.#left();
      },
    };
  }

  // Where a pane that may share the tree stands now, decided while it shows: the page's tree while its want differs from
  // what the panes joined want by node types alone, else its own; with none joined, where it stood. A pane whose own tree
  // holds or reads what the page's lacks stays on its own until the page's takes those trees (#takenFrom), so a pane
  // that read while the panes joined wanted nothing yet is read no second time. A pane moved to the page's tree lets go
  // of what its own held, so no second copy of the trees is kept.
  #decide(guest: Guest<Changed>): void {
    if (!isPaneShown(guest.pane) || guest.isTaken) return;
    const side = this.#sideOf(guest);
    if (side === guest.side) return;
    guest.side = side;
    if (side === 'page') guest.own.letGo();
    guest.told(side);
    guest.own.wantChecked();
  }

  #sideOf(guest: Guest<Changed>): TreeSide {
    if (!this.#panes.size) return guest.side;
    const joined = this.#hostWanted();
    const wanted = guest.pane.wanted();
    if (joined === null || wanted === null || !isSharedWith(joined, wanted)) return 'own';
    if (guest.side === 'page' || this.#holds(joinedWant(joined, wanted))) return 'page';
    return guest.own.#hasTreesFor(joined) ? 'own' : 'page';
  }

  // Whether this tree holds, or is reading, trees that hold what wanted wants: read for the same files and filter but for
  // node types, every type or each wanted, as the session answers now.
  #hasTreesFor(wanted: TreeReadWith): boolean {
    if (this.#out > 0) return this.#reading !== null;
    return this.#holds(wanted);
  }

  // The guest shown on its own tree whose trees the page's tree takes in place of a read of its own: one that holds or
  // reads what the panes joined want and the page's tree does not hold.
  #guestToTakeFrom(): Guest<Changed> | null {
    const joined = this.#hostWanted();
    if (joined === null) return null;
    for (const guest of this.#guests) {
      const wanted = guest.pane.wanted();
      if (guest.side !== 'own' || !isPaneShown(guest.pane) || wanted === null || !isSharedWith(joined, wanted)) continue;
      if (!this.#holds(joinedWant(joined, wanted)) && guest.own.#hasTreesFor(joined)) return guest;
    }
    return null;
  }

  // The trees guest's own tree holds, or reads now, taken as this tree's once they land, in place of a read of its own:
  // the guest moves to this tree and its own lets them go, so they are held once. Answers what the read said; trees
  // already held say nothing new. Trees that no longer serve what the panes joined want are read by this tree itself;
  // a read of them that failed is told as this tree's.
  async #takenFrom(guest: Guest<Changed>): Promise<TreeReadSaid> {
    this.#hasRead = true;
    this.#out += 1;
    guest.isTaken = true;
    const started = this.drawn.reading();
    try {
      const own = guest.own;
      const said = own.#reading ? await own.#reading : { trees: own.trees.entries, rebuiltBecause: '', filesWaiting: 0 };
      const joined = this.#hostWanted();
      if (own.#shown === null || guest.side !== 'own' || joined === null || !isSharedWith(joined, own.#shown)) return await this.readWanted();
      this.#shown = own.#shown;
      this.#answersShown = this.#answers;
      this.drawn.read(own.trees, started);
      guest.side = 'page';
      this.#readKey = this.#keyOf(this.#wanted());
      own.letGo();
      guest.told('page');
      return said;
    } finally {
      guest.isTaken = false;
      this.drawn.abandoned(started);
      this.#out -= 1;
      if (this.#out === 0) this.#readOwed();
    }
  }

  // A pane left: the tree stops drawing the page's edits once none shows it.
  #left(): void {
    if (!this.#wasShown || this.#isShown()) return;
    this.#wasShown = false;
    this.#drawsEdits(false);
  }

  #guestsOnPage(): Guest<Changed>[] {
    return [...this.#guests].filter((guest) => guest.side === 'page');
  }

  #shownGuests(): TreePane[] {
    return this.#guestsOnPage().map((guest) => guest.pane).filter(isPaneShown);
  }

  #shownPanes(): TreePane[] {
    return [...[...this.#panes].filter(isPaneShown), ...this.#shownGuests()];
  }

  #isShown(): boolean {
    return this.#shownPanes().length > 0;
  }

  // Whether any pane shows this tree from now on, shown or not.
  #hasPanes(): boolean {
    return this.#panes.size > 0 || this.#guestsOnPage().length > 0;
  }

  // What the panes joined want, those shown first.
  #hostWanted(): TreeReadWith | null {
    return ([...this.#panes].find(isPaneShown) ?? [...this.#panes][0])?.wanted() ?? null;
  }

  // What the panes want the trees read with, those shown first, so a read out while the panes are hidden still reads
  // what they want; null while none is joined or wants any. A pane sharing the tree adds the node types it wants, every
  // type when it names none, while it still wants the same beside them.
  #wanted(): TreeReadWith | null {
    const first = this.#hostWanted() ?? this.#shownGuests()[0]?.wanted() ?? this.#guestsOnPage()[0]?.pane.wanted() ?? null;
    if (first === null) return null;
    return this.#shownGuests().reduce((wanted, pane) => {
      const other = pane.wanted();
      return other !== null && isSharedWith(wanted, other) ? joinedWant(wanted, other) : wanted;
    }, first);
  }

  // What the panes joined count, as one text; as it was at the last check while none is joined.
  #countedNow(): string {
    if (!this.#panes.size) return this.#lastCounted ?? '';
    return [...this.#panes].map((pane) => pane.counted?.() ?? '').join('\n');
  }

  // The tree draws the edits the page sends while a pane shows it, and stops once none does.
  #drawsEdits(isShown: boolean): void {
    if (!this.#isPages) return;
    if (isShown && !this.#leavesDrawing) this.#leavesDrawing = this.drawn.joined();
    if (isShown || !this.#leavesDrawing) return;
    this.#leavesDrawing();
    this.#leavesDrawing = null;
  }

  // A failure, told where each pane shown tells its own, else where the tree's are told.
  #failed(reason: string, doing: string): void {
    const told = this.#shownPanes().filter((pane) => pane.failed);
    if (!told.length) return this.fail(reason, doing);
    for (const pane of told) pane.failed!(reason, doing);
  }

  // Reads the trees whole for what the panes shown want, each told of the read (TreePane.readsWhole). A pane that wants
  // none shows none, read from nobody. Two checks of the wants in one pass of a page's effects make one read, since a
  // check while a read is out reads nothing (wantChecked); an edit no entry shown can hold reads again even then, since
  // the read out may have asked before the edit.
  async readWhole(): Promise<void> {
    const panes = this.#shownPanes();
    const guest = this.#guestToTakeFrom();
    const reading = guest ? this.#takenFrom(guest) : this.readWanted();
    reading.catch(() => undefined);
    await Promise.all(panes.map((pane) => pane.readsWhole(reading)));
  }

  // The pane follows each whole read's progress: while one is out, the cdd server's newest step is asked for every so
  // often and shown with the steps before it; shown once more, as read no longer, when the last read lands.
  progressFrom(api: CddApi, shown: (reading: TreeReadProgress) => void, every = PROGRESS_EVERY): void {
    this.#progress = { api, shown, every };
  }

  // What the pane wants, what it counts, or whether it is shown, may have changed: a hidden pane reads nothing; a shown one
  // reads nothing while it has wanted nothing yet, reads the trees whole for a want they were not read for and do not
  // hold, and, shown again, reads again only the entries the edits it missed changed. A change of what it counts alone
  // reads the counts again, once the reads out land, or once the first read lands. A want changed while a read is out is
  // read by that read (readWanted).
  wantChecked(): void {
    if (this.#panes.size) for (const guest of this.#guests) this.#decide(guest);
    const isShown = this.#isShown();
    const isShownAgain = isShown && !this.#wasShown;
    if (isShown !== this.#wasShown) this.#drawsEdits(isShown);
    this.#wasShown = isShown;
    const isCountChanged = this.#isCountChanged();
    if (isShownAgain && this.#out > 0) this.#shownAgainOwed = true;
    if (isCountChanged && (!this.#hasRead || this.#out > 0 || !isShown)) this.owesCounts();
    if (!isShown || this.#out > 0) return;
    if (isShownAgain && this.drawn.hasDroppedPlaces) return void this.readWhole();
    if (this.#guestToTakeFrom()) return void this.readWhole();
    const wanted = this.#wanted();
    if (wanted === null && !this.#hasRead) return;
    const key = this.#keyOf(wanted);
    if (key !== this.#readKey && !(this.#readKey !== null && this.holdsWanted)) return void this.readWhole();
    this.#readKey = key;
    if (isShownAgain) void this.#readMissed();
    if (this.#hasRead && (isCountChanged || (isShownAgain && this.#countsOwed))) void this.countAgain();
  }

  // Whether what the panes count changed since the last check.
  #isCountChanged(): boolean {
    const counted = this.#countedNow();
    const isChanged = counted !== (this.#lastCounted ?? counted);
    this.#lastCounted = counted;
    return isChanged;
  }

  // The entries the edits missed while hidden changed, read again, each once.
  async #readMissed(): Promise<void> {
    const missed = this.#missed.splice(0).map(({ changed }) => changed);
    const practices = [...this.#practicesMissed.keys()];
    this.#practicesMissed.clear();
    const isRootsMissed = this.#missedRootsAt > 0;
    this.#missedRootsAt = 0;
    if (isRootsMissed) await this.rootsChanged();
    await Promise.all(practices.map((practice) => this.#readPracticeAgain(practice)));
    if (missed.length) await this.#readChanged(missed);
  }

  // Keeps an edit missed while hidden: each edit missed before it carried through it, and made one with the edit kept
  // of its node, if any; past MISSED_NODES_KEPT nodes of its practice, only the mark to read that practice again.
  #keepMissed(changed: NodeChanged): void {
    const seen = ++this.#editsSeen;
    if (this.#practicesMissed.has(changed.practice)) return void this.#practicesMissed.set(changed.practice, seen);
    const same = this.#missed.find((kept) => kept.changed.isOfNodeAt(changed));
    for (const { changed: kept } of this.#missed) if (kept !== same?.changed) kept.carriedThrough(changed);
    if (same) {
      same.changed.followedBy(changed);
      same.seen = seen;
    } else this.#missed.push({ changed: new MissedEdit(changed), seen });
    if (this.#missed.filter((kept) => kept.changed.practice === changed.practice).length <= MISSED_NODES_KEPT) return;
    this.#missed.splice(0, this.#missed.length, ...this.#missed.filter((kept) => kept.changed.practice !== changed.practice));
    this.#practicesMissed.set(changed.practice, seen);
  }

  // Reads again the root of practice and every branch the trees hold under it, each put in its place, so its entries
  // open stay open: for a run of edits too long to keep one by one while hidden.
  async #readPracticeAgain(practice: string): Promise<void> {
    const current = this.#shown;
    if (current === null) return this.#readWholeWhenShown();
    const root = rootOf(this.trees.entries, practice);
    if (!root) return;
    const nodeId = root.node.node_id;
    const held = new ExplorerTrees([root]).branchesHeld.filter((each) => each !== nodeId);
    const started = this.drawn.reading();
    try {
      const reads = this.reads();
      const [rootBranch, ...branches] = await Promise.all([nodeId, ...held].map((each) => reads.graphBranch(each, current.paths, current.filter)));
      if (current !== this.#shown) return;
      if (!rootBranch) return void (await this.#readWholeWhenShown());
      this.drawn.readInto((trees) => branches.reduce((read, branch) => (branch ? read.withBranch(branch) : read), trees.withReplaced(nodeId, rootBranch)), started);
    } catch (cause) {
      this.#failed(reasonOf(cause), `Reading the ${practice} tree again in ${this.pane} after a run of edits of the graph`);
      this.#stale.set(nodeId, ++this.#editsSeen);
    } finally {
      this.drawn.abandoned(started);
    }
  }

  // A whole read asked once the edits seen through asked had come lets go of them, and of the entries stale since.
  #heldThrough(asked: number): void {
    const after = this.#missed.filter(({ seen }) => seen > asked);
    this.#missed.splice(0, this.#missed.length, ...after);
    for (const [practice, seen] of this.#practicesMissed) if (seen <= asked) this.#practicesMissed.delete(practice);
    if (this.#missedRootsAt <= asked) this.#missedRootsAt = 0;
    for (const [nodeId, seen] of this.#stale) if (seen <= asked) this.#stale.delete(nodeId);
  }

  // The trees read whole now while the pane shows, else once it shows again.
  #readWholeWhenShown(): Promise<void> {
    if (this.#isShown()) return this.readWhole();
    this.#readKey = null;
    return Promise.resolve();
  }

  get hasRead(): boolean {
    return this.#hasRead;
  }

  // Whether trees are being read now.
  get isReading(): boolean {
    return this.#out > 0;
  }

  // Whether the trees held already have every node of what the pane wants now: read for the same files and with the
  // same filter but for the node types, which held every type or each of the types wanted, and holding, or read for,
  // each practice wanted.
  get holdsWanted(): boolean {
    return this.#holds(this.#wanted());
  }

  #holds(wanted: TreeReadWith | null): boolean {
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

  // Reads the trees for what the pane wants, again while it wanted another read by the time one answered, and answers
  // what the last read said. Once the last read out lands, reads what was owed while it was out.
  readWanted(): Promise<TreeReadSaid> {
    const reading = this.#readWantedNow();
    this.#reading = reading;
    const done = () => {
      if (this.#reading === reading) this.#reading = null;
    };
    reading.then(done, done);
    return reading;
  }

  async #readWantedNow(): Promise<TreeReadSaid> {
    this.#hasRead = true;
    this.#out += 1;
    if (this.#out === 1) void this.#followProgress();
    try {
      for (;;) {
        const wanted = this.#wanted();
        const asked = this.#keyOf(wanted);
        this.#readKey = asked;
        const said = await this.read(wanted && this.#readWith(wanted), () => !this.#hasPanes() || asked === this.#keyOf(this.#wanted()));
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
        this.#failed(reasonOf(cause), `Reading again the violations counted in ${this.pane}`);
        return;
      } finally {
        this.drawn.abandoned(started);
      }
    }
  }

  // Once the last read of the trees lands: the trees owed, else the counts owed, since a read of the trees reads the
  // counts after it. Trees owed while the pane wants none show none, since the pane reads nothing whole then.
  #readOwed(): void {
    const isTreesOwed = this.#treesOwed;
    this.#treesOwed = false;
    if (isTreesOwed && !this.#hasPanes()) this.#readKey = null;
    else if (isTreesOwed && this.#wanted() === null) this.readNothing();
    else if (isTreesOwed && !this.holdsWanted) void this.#readWholeWhenShown();
    else if (this.#countsOwed) void this.countAgain();
    if (!this.#shownAgainOwed || !this.#isShown()) return;
    this.#shownAgainOwed = false;
    void this.#readMissed();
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

  // Reads the trees whole for readWith, with every branch the trees held, while isStill says the pane still wants that
  // read; answers what the read said, or null when the pane wanted another read by the time it answered, which the
  // pane then makes. readWith null reads nothing and shows no trees.
  async read(readWith: TreeReadWith | null, isStill: () => boolean): Promise<TreeReadSaid | null> {
    const started = this.drawn.reading();
    const asked = this.#editsSeen;
    const answers = this.#answers;
    try {
      const reads = this.reads();
      const said = treesAnswered(readWith ? await reads.graphTrees(readWith.paths, readWith.filter) : null);
      const branches = readWith ? await Promise.all(this.trees.branchesHeld.map((nodeId) => reads.graphBranch(nodeId, readWith.paths, readWith.filter))) : [];
      if (!isStill()) return null;
      this.#shown = readWith;
      this.#answersShown = answers;
      this.drawn.read(branches.reduce((read, branch) => (branch ? read.withBranch(branch) : read), new ExplorerTrees(said.trees)), started);
      this.#heldThrough(asked);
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

  // Lets go of the trees held while no pane shows them, as a pane's own tree does once the page's tree holds the same
  // trees for it (sharedBy), and of the edits it missed: shown again, it reads them whole.
  letGo(): void {
    if (this.#isShown()) return;
    this.#readKey = null;
    this.#missed.length = 0;
    this.#practicesMissed.clear();
    this.#missedRootsAt = 0;
    this.#stale.clear();
    this.readNothing();
  }

  // The session's answer for the same want changed, such as the areas the page narrows its graph to: the trees are read
  // whole again now while shown, after the read out when one is, else once shown again.
  answerChanged(): void {
    this.#answers += 1;
    this.wantChecked();
  }

  // A want as one text, with the changes of the session's answer it was asked after.
  #keyOf(wanted: TreeReadWith | null): string {
    return `${keyOf(wanted)}\n${this.#answers}`;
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
      this.#failed(reasonOf(cause), `Opening ${nodeId} in ${this.pane}`);
    } finally {
      this.drawn.abandoned(started);
    }
  }

  // Reads again the entries that show the nodes an edit changed, with every entry whose read again failed before: an
  // entry open stays open, so the tree keeps its open entries and where it is scrolled to.
  async changedAt(changed: Changed[]): Promise<void> {
    if (!this.#isShown()) {
      for (const each of changed) this.#keepMissed(each);
      return;
    }
    await this.#readChanged(changed);
  }

  async #readChanged(changed: NodeChanged[]): Promise<void> {
    const stale = [...this.#stale.keys()].filter((nodeId) => this.trees.nodeOf(nodeId));
    await this.#readEachAgain([...entriesToReadAgain(this.trees, changed, this.drawn.places), ...stale]);
  }

  // Reads again the root of each practice the trees show, for a change log that cannot say which nodes changed.
  async rootsChanged(): Promise<void> {
    if (!this.#isShown()) return void (this.#missedRootsAt = ++this.#editsSeen);
    await this.#readEachAgain(practiceRoots(this.trees));
  }

  // While no read has answered, no entry can show the edit, and the read out may have begun before it, so the trees are
  // read whole again; once a read has answered, the entries are read again even when it answered none.
  async #readEachAgain(nodeIds: string[]): Promise<void> {
    if (this.#shown === null) return this.#readWholeWhenShown();
    const read = await Promise.all([...new Set(nodeIds)].map((nodeId) => this.#readAgainOrAbove(nodeId)));
    if (read.includes(false)) await this.#readWholeWhenShown();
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
      if (!this.#stale.has(nodeId)) this.#failed(reasonOf(cause), `Reading ${nodeId} again in ${this.pane} after an edit of the graph`);
      this.#stale.set(nodeId, ++this.#editsSeen);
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

// An edit of the graph a hidden pane missed, naming its node by where it stood and where it stands as of the last edit
// missed: each edit missed after it that renamed, moved or removed its node or a node above it carries it along
// (carriedThrough), so once the pane shows it is found where the graph names it now, never by a path the graph gave up
// since (sixth judge of card 17d7688e8ff0, fault 2). A node removed with the node above it stands nowhere, and the
// place it stood under the removed node is that node's own, since reading again the entry above the removed node
// shows both.
export class MissedEdit implements NodeChanged {
  practice: string;
  path: string;
  path_after: string | null;

  constructor(changed: NodeChanged) {
    this.practice = changed.practice;
    this.path = changed.path;
    this.path_after = changed.path_after;
  }

  // Whether later is an edit of this edit's node: one made where this edit left it, in the same practice.
  isOfNodeAt(later: NodeChanged): boolean {
    return later.practice === this.practice && later.path === this.path_after;
  }

  // This edit made one with later, an edit of its node: it stood where this edit found it, and stands where later left
  // it, so the entries above both are read again and none above where it stood between.
  followedBy(later: NodeChanged): void {
    this.path_after = later.path_after;
  }

  // This edit as of the later edit later, which named its node or a node above it from later.path to later.path_after.
  carriedThrough(later: NodeChanged): void {
    if (later.practice !== this.practice || later.path_after === later.path) return;
    const from = later.path;
    const to = later.path_after;
    if (this.path_after !== null && isAtOrUnder(this.path_after, from)) this.path_after = to === null ? null : `${to}${this.path_after.slice(from.length)}`;
    if (isAtOrUnder(this.path, from)) this.path = to === null ? from : `${to}${this.path.slice(from.length)}`;
  }
}

function isAtOrUnder(path: string, above: string): boolean {
  return path === above || path.startsWith(`${above}/`);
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

function isPaneShown(pane: TreePane): boolean {
  return pane.isShown?.() ?? true;
}

// Whether one read serves two wants: the same files, the same answer and the same filter but for node types.
function isSharedWith(one: TreeReadWith, other: TreeReadWith): boolean {
  return one.paths.join('\n') === other.paths.join('\n') && (one.answeredFor ?? '') === (other.answeredFor ?? '') && isSameBesideTypes(one.filter, other.filter);
}

// The want one read of two that share it reads: the node types of both, every type when either names none, and the
// practices of both, every practice when either names none.
function joinedWant(one: TreeReadWith, other: TreeReadWith): TreeReadWith {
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
