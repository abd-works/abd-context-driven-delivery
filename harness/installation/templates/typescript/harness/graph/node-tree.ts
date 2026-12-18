// The trees of nodes a pane shows, read the one way every app reads them (NodeTree): it holds their reading
// (TreeReading), the edits it missed while no pane showed it (MissedEdits) and the panes that show it (TreePanes), follows
// the page's changes of the graph and its sending of edits, and decides at each check of what the panes want whether
// anything is read.
import type { CddApi } from '../../cdd-shared';
import { DrawnEdits, type PageSending } from './drawn-edits';
import { ExplorerTrees, carryFirstIds, placeGiven } from './explorer-trees';
import type { ChangesShown, GraphChangesFollowed } from './graph-changes-followed';
import { MissedEdits } from './missed-edits';
import { TreePanes, type TreePane, type TreeShared, type TreeSide } from './tree-panes';
import { TreeReading, type NodeChanged, type TreeFailed, type TreeReadProgress, type TreeReadSaid, type TreeReadWith, type TreeReads } from './tree-reading';

// The trees the panes joined show and how they are read, and when. Each pane joins it saying what it wants the trees read
// with (joinedBy, TreePane); a page may hold it, so it lives on while no pane shows it (fromPage). A whole read is made
// only on opening the pane and on a change of the files or of a filter the trees do not already answer; a branch is read
// the first time its node opens; an edit of the graph reads again only the entries it changed. A tree no pane shows is
// hidden: it reads nothing and keeps the edits it misses, to read again only the entries they changed once shown again.
export class NodeTree<Changed extends NodeChanged> implements ChangesShown<Changed> {
  readonly #missed = new MissedEdits();
  readonly #panes: TreePanes<Changed>;
  readonly #reading: TreeReading;
  // Whether a pane shows the trees, as it was at the last check of the wants; the tree joins the page's sending of edits
  // while shown (#leavesDrawing), so an edit made in another pane is drawn on it at once.
  #wasShown = false;
  #leavesDrawing: (() => void) | null = null;
  // Whether a pane was shown again while a read was out: the edits it missed are read once the last read lands.
  #shownAgainOwed = false;
  // The page's following of the graph's changes, for a tree the page holds (fromPage): the tree follows it while a pane is
  // joined or the page keeps it following (followsChanges), so a tree no pane shows still keeps the edits it misses.
  #changes: GraphChangesFollowed<Changed> | null = null;
  #followers = 0;
  // Whether the page holds the tree (fromPage), so the tree, not its pane, joins the page's sending while shown.
  #isPages = false;
  #following: { leave: () => void } | null = null;

  constructor(
    // The tree's sending of edits, which draws every read and every edit on the trees.
    readonly drawn: DrawnEdits<ExplorerTrees>,
    // The trees shown now, with every edit sent since drawn on them.
    treesNow: () => ExplorerTrees,
    // The session's reads, as the page has them now.
    reads: () => TreeReads,
    private readonly fail: TreeFailed,
    // The pane, as its failures name it, such as "the Graph app's tree".
    pane: string,
    // What the trees the sending holds already were read with, null when it holds none read yet.
    readWithGiven: TreeReadWith | null = null,
  ) {
    this.#panes = new TreePanes<Changed>(this);
    const held = {
      wanted: () => this.#panes.wanted(),
      page: () => this.#panes.page(),
      hasPanes: () => this.#panes.hasPanes(),
      isShown: () => this.#panes.isShown(),
      failed: (reason: string, doing: string) => this.#panes.failed(reason, doing, this.fail),
      readWhole: () => this.readWhole(),
      landed: () => this.#landed(),
    };
    this.#reading = new TreeReading(drawn, treesNow, reads, this.#missed, held, pane, readWithGiven);
  }

  // A tree held by the page rather than by one pane, so a pane taken off the page and put on it again finds it: its trees
  // and their sending (DrawnEdits) are its own, drawn on the page's sending (page) while a pane shows it, and each change
  // of them is shown on the panes joined (TreePane.shows).
  static fromPage<Changed extends NodeChanged>(page: PageSending<ExplorerTrees>, changes: GraphChangesFollowed<Changed>, reads: () => TreeReads, fail: TreeFailed, pane: string): NodeTree<Changed> {
    const held: { trees: ExplorerTrees; tree: NodeTree<Changed> | null } = { trees: ExplorerTrees.NONE, tree: null };
    const drawn = new DrawnEdits<ExplorerTrees>(ExplorerTrees.NONE, (trees, saving) => {
      held.trees = trees;
      if (held.tree) held.tree.#panes.shows(trees, saving);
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
    return this.#reading.trees;
  }

  // What the trees shown were read with; null before a read has answered, or after one read for nothing.
  get shown(): TreeReadWith | null {
    return this.#reading.shown;
  }

  get hasRead(): boolean {
    return this.#reading.hasRead;
  }

  // Whether trees are being read now.
  get isReading(): boolean {
    return this.#reading.isReading;
  }

  // pane shows the trees from now on, until it leaves, as a pane taken off the page does: the tree lives on without it,
  // and, shown again by a pane, reads again only the entries the edits it missed changed.
  joinedBy(pane: TreePane): { leave: () => void } {
    const leaves = this.#panes.joined(pane);
    this.#followed(1);
    return {
      leave: () => {
        if (!leaves()) return;
        this.#followed(-1);
        this.#left();
      },
    };
  }

  // pane shows this tree, the page's, while what it wants differs from what the panes joined (joinedBy) want by node types
  // alone, so one read serves them all; else it shows own, a tree of its own, as before (TreePanes.shared). told is told
  // each time where it stands changes.
  sharedBy(pane: TreePane, own: NodeTree<Changed>, told: (side: TreeSide) => void = () => undefined): TreeShared<Changed> {
    return this.#panes.shared(pane, own, told, () => this.#left());
  }

  // A pane left: the tree stops drawing the page's edits once none shows it.
  #left(): void {
    if (!this.#wasShown || this.#panes.isShown()) return;
    this.#wasShown = false;
    this.#drawsEdits(false);
  }

  // The tree draws the edits the page sends while a pane shows it, and stops once none does.
  #drawsEdits(isShown: boolean): void {
    if (!this.#isPages) return;
    if (isShown && !this.#leavesDrawing) this.#leavesDrawing = this.drawn.joined();
    if (isShown || !this.#leavesDrawing) return;
    this.#leavesDrawing();
    this.#leavesDrawing = null;
  }

  // Reads the trees whole for what the panes shown want, each told of the read (TreePane.readsWhole), or takes the trees
  // a pane sharing it holds or reads for the same (TreePanes.taking). A pane that wants none shows none, read from nobody.
  // Two checks of the wants in one pass of a page's effects make one read, since a check while a read is out reads
  // nothing (wantChecked); an edit no entry shown can hold reads again even then, since the read out may have asked
  // before the edit.
  async readWhole(): Promise<void> {
    const panes = this.#panes.shown();
    const taking = this.#panes.taking();
    const reading = taking ? this.#reading.takenFrom(taking.own.#reading, taking) : this.#reading.readWanted();
    reading.then((said) => this.#panes.readWholeSaid(said), () => undefined);
    await Promise.all(panes.map((pane) => pane.readsWhole(reading)));
  }

  // The tree follows each whole read's progress, shown with each step the cdd server reports (TreeReading.progressFrom).
  progressFrom(api: CddApi, shown: (reading: TreeReadProgress) => void, every?: number): void {
    this.#reading.progressFrom(api, shown, every);
  }

  // What the panes want, what they count, or whether one is shown, may have changed: a hidden tree reads nothing; a shown
  // one reads nothing while its panes have wanted nothing yet, reads the trees whole for a want they were not read for
  // and do not hold, takes the trees a pane sharing it holds or reads for the same, and, shown again, reads again only
  // the entries the edits it missed changed. A change of what the panes count alone reads the counts again, once the
  // reads out land, or once the first read lands. A want changed while a read is out is read by that read (readWanted).
  wantChecked(): void {
    if (this.#panes.hasJoined) this.#panes.decideAll();
    const isShown = this.#panes.isShown();
    const isShownAgain = isShown && !this.#wasShown;
    if (isShown !== this.#wasShown) this.#drawsEdits(isShown);
    this.#wasShown = isShown;
    const isCountChanged = this.#panes.isCountChanged();
    const reading = this.#reading;
    if (isShownAgain && reading.isReading) this.#shownAgainOwed = true;
    if (isCountChanged && (!reading.hasRead || reading.isReading || !isShown)) reading.owesCounts();
    if (!isShown || reading.isReading) return;
    if (isShownAgain && this.drawn.hasDroppedPlaces) return void this.readWhole();
    if (this.#panes.hasTreesToTake) return void this.readWhole();
    const wanted = this.#panes.wanted();
    if (wanted === null && !reading.hasRead) return;
    if (reading.isToRead(wanted)) return void this.readWhole();
    if (isShownAgain) void this.#readMissed();
    if (reading.hasRead && (isCountChanged || (isShownAgain && reading.isCountsOwed))) void reading.countAgain();
  }

  // The last read out landed: the edits missed while hidden are read, once a pane shown again while it was out shows.
  #landed(): void {
    if (!this.#shownAgainOwed || !this.#panes.isShown()) return;
    this.#shownAgainOwed = false;
    void this.#readMissed();
  }

  // The entries the edits missed while hidden changed, read again, each once.
  async #readMissed(): Promise<void> {
    const { changed, practices, isRootsMissed } = this.#missed.taken();
    if (isRootsMissed) await this.rootsChanged();
    await Promise.all(practices.map((practice) => this.#reading.readPracticeAgain(practice)));
    if (changed.length) await this.#reading.readChanged(changed);
  }

  // Whether the trees held already have every node of what the panes want now (TreeReading.holds).
  get holdsWanted(): boolean {
    return this.#reading.holds(this.#panes.wanted());
  }

  // Whether the trees held already have every node of wanted.
  holds(wanted: TreeReadWith): boolean {
    return this.#reading.holds(wanted);
  }

  // Whether the trees held have the root of each practice of practices.
  holdsPractices(practices: string[]): boolean {
    return this.#reading.holdsPractices(practices);
  }

  // Whether the trees hold, or are being read whole for, what wanted wants, so the page's tree may take them.
  hasTreesFor(wanted: TreeReadWith): boolean {
    return this.#reading.hasTreesFor(wanted);
  }

  // Reads the trees for what the panes want (TreeReading.readWanted).
  readWanted(): Promise<TreeReadSaid> {
    return this.#reading.readWanted();
  }

  // Reads the trees whole for readWith while isStill says the panes still want that read (TreeReading.read).
  read(readWith: TreeReadWith | null, isStill: () => boolean): Promise<TreeReadSaid | null> {
    return this.#reading.read(readWith, isStill);
  }

  // The trees are to be read again once the reads out land, unless they hold what is wanted then.
  owesTrees(): void {
    this.#reading.owesTrees();
  }

  // The counts are to be read again once the reads out land, or by the next read when none has been made yet.
  owesCounts(): void {
    this.#reading.owesCounts();
  }

  // Reads again how many violations each entry held counts, never reading the trees (TreeReading.countAgain).
  countAgain(): Promise<void> {
    return this.#reading.countAgain();
  }

  // Shows no trees, as after a read that failed.
  readNothing(): void {
    this.#reading.readNothing();
  }

  // Lets go of the trees held while no pane shows them, as a pane's own tree does once the page's tree holds the same
  // trees for it (sharedBy), and of the edits it missed: shown again, it reads them whole.
  letGo(): void {
    if (this.#panes.isShown()) return;
    this.#missed.clear();
    this.#reading.letGo();
  }

  // The session's answer for the same want changed, such as the areas the page narrows its graph to: the trees are read
  // whole again now while shown, after the read out when one is, else once shown again.
  answerChanged(): void {
    this.#reading.answerChanged();
    this.wantChecked();
  }

  // The entries a closed entry left out, read and put in its place, shown open on openedOn from then on
  // (TreeReading.openBranch).
  openBranch(nodeId: string, openedOn?: string): Promise<void> {
    return this.#reading.openBranch(nodeId, openedOn);
  }

  // Reads again the entries that show the nodes an edit changed while a pane shows the tree; hidden, keeps the edit to
  // read them once shown again.
  async changedAt(changed: Changed[]): Promise<void> {
    if (!this.#panes.isShown()) {
      for (const each of changed) this.#missed.kept(each);
      return;
    }
    await this.#reading.readChanged(changed);
  }

  // Reads again the root of each practice the trees show, for a change log that cannot say which nodes changed; hidden,
  // keeps that it missed it.
  async rootsChanged(): Promise<void> {
    if (!this.#panes.isShown()) return this.#missed.rootsMissed();
    await this.#reading.readRootsAgain();
  }
}
