// The panes a tree of nodes is shown in (TreePanes): those joined to it, each saying what it wants the trees read with,
// whether it shows, what it counts and what it shows, and those that share it while one read serves them too, each with
// a tree of its own for when it does not.
import type { Saving } from './drawn-edits';
import type { ExplorerTrees } from './explorer-trees';
import type { NodeTree } from './node-tree';
import type { OpenNodesShown } from './open-nodes';
import { isSharedWith, joinedWant, type NodeChanged, type TreeFailed, type TreeReadSaid, type TreeReadWith, type TreeTaken } from './tree-reading';

// A pane showing a tree, as it joins it (NodeTree.joinedBy): what it wants the trees read with now, null while it wants
// none; whether it is shown now, always when it never says; what it counts on the trees, such as the rules the guidance
// panel counts; what it does with a whole read of the trees the base makes, such as saying the pane reads until it lands;
// what it shows of the trees and of the edits sent through them, each time either changes, for a tree the page holds;
// where its failures are told, when not where the tree's are; and the nodes it shows open, kept by the session for its
// page, such as knowledge-graph.
export interface TreePane {
  wanted(): TreeReadWith | null;
  openNodes?: OpenNodesShown;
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
// trees its own reads (TreeReading.takenFrom), which then decides where it stands.
type Guest<Changed extends NodeChanged> = { pane: TreePane; own: NodeTree<Changed>; side: TreeSide; told: (side: TreeSide) => void; isTaken: boolean };

// The own tree of a pane that may share the tree, whose trees the tree takes in place of a read of its own.
export type TreeTakenFrom<Changed extends NodeChanged> = TreeTaken & { own: NodeTree<Changed> };

// The panes of one tree: what they want and count, which of them show it, and where each pane that may share it stands.
export class TreePanes<Changed extends NodeChanged> {
  readonly #joined = new Set<TreePane>();
  readonly #guests = new Set<Guest<Changed>>();
  // What the panes joined count, as it was at the last check: a change of it alone reads the counts again, never the
  // trees; null until a pane joined.
  #lastCounted: string | null = null;
  // Whether a whole read said the open nodes of its page, so the session keeps them, which a cdd server older than the
  // page does not.
  #pagesKept = false;

  constructor(
    // The tree the panes show, whose check (wantChecked) decides where each pane that may share it stands.
    private readonly tree: NodeTree<Changed>,
  ) {}

  // Whether a pane is joined, whose want decides where a pane that may share the tree stands.
  get hasJoined(): boolean {
    return this.#joined.size > 0;
  }

  // pane shows the tree from now on, until it leaves; what the panes counted when the first joined is the count the next
  // check compares with. Its leaving answers whether it was joined.
  joined(pane: TreePane): () => boolean {
    this.#joined.add(pane);
    this.#lastCounted ??= this.#countedNow();
    return () => {
      if (!this.#joined.delete(pane)) return false;
      // With no pane joined left, a pane that may share the tree no longer waits on one's want.
      if (!this.#joined.size) this.decideAll();
      return true;
    };
  }

  // pane shows the tree while what it wants differs from what the panes joined want by node types alone, so one read
  // serves them all, read for the types each wants and kept by each to its own; else it shows own, a tree of its own,
  // as before, and so while a pane joined wants nothing yet. With a pane joined, where it stands is decided at the tree's
  // own check (wantChecked); with none, at its own check, keeping where it stands, its own tree at first. told is told
  // each time where it stands changes; left once it has left.
  shared(pane: TreePane, own: NodeTree<Changed>, told: (side: TreeSide) => void, left: () => void): TreeShared<Changed> {
    const guest: Guest<Changed> = { pane, own, side: 'own', told, isTaken: false };
    const ownJoined = own.joinedBy({ ...pane, isShown: () => isPaneShown(pane) && guest.side === 'own' });
    this.#guests.add(guest);
    const tree = this.tree;
    return {
      get tree() {
        return guest.side === 'page' ? tree : own;
      },
      get side() {
        return guest.side;
      },
      wantChecked: () => {
        if (!this.#joined.size) this.#decide(guest);
        if (guest.side === 'page' || this.#joined.size) tree.wantChecked();
        own.wantChecked();
      },
      leave: () => {
        if (!this.#guests.delete(guest)) return;
        ownJoined.leave();
        left();
      },
    };
  }

  // Where each pane that may share the tree stands now.
  decideAll(): void {
    for (const guest of this.#guests) this.#decide(guest);
  }

  // Where a pane that may share the tree stands now, decided while it shows: the tree while its want differs from what
  // the panes joined want by node types alone, else its own; with none joined, where it stood. A pane whose own tree
  // holds or reads what the tree lacks stays on its own until the tree takes those trees (taking), so a pane that read
  // while the panes joined wanted nothing yet is read no second time. A pane moved to the tree lets go of what its own
  // held, so no second copy of the trees is kept.
  #decide(guest: Guest<Changed>): void {
    if (!isPaneShown(guest.pane) || guest.isTaken) return;
    const side = this.#sideOf(guest);
    if (side === guest.side) return;
    guest.side = side;
    if (side === 'page') guest.own.letGo();
    if (side === 'page') this.#openNodesOf(guest.pane, null);
    guest.told(side);
    guest.own.wantChecked();
  }

  #sideOf(guest: Guest<Changed>): TreeSide {
    if (!this.#joined.size) return guest.side;
    const joined = this.#joinedWanted();
    const wanted = guest.pane.wanted();
    if (joined === null || wanted === null || !isSharedWith(joined, wanted)) return 'own';
    if (guest.side === 'page' || this.tree.holds(joinedWant(joined, wanted))) return 'page';
    return guest.own.hasTreesFor(joined) ? 'own' : 'page';
  }

  // Whether a pane shown on its own tree holds or reads what the panes joined want and the tree does not hold.
  get hasTreesToTake(): boolean {
    return this.#guestToTakeFrom() !== null;
  }

  // The own tree of a pane shown on it whose trees the tree takes in place of a read of its own, marked as taken until
  // the taking ends; null when no pane holds or reads what the panes joined want and the tree does not hold.
  taking(): TreeTakenFrom<Changed> | null {
    const guest = this.#guestToTakeFrom();
    if (!guest) return null;
    guest.isTaken = true;
    return {
      own: guest.own,
      isStill: () => guest.side === 'own',
      moved: () => {
        guest.side = 'page';
        guest.own.letGo();
        guest.told('page');
      },
      ended: () => {
        guest.isTaken = false;
      },
    };
  }

  #guestToTakeFrom(): Guest<Changed> | null {
    const joined = this.#joinedWanted();
    if (joined === null) return null;
    for (const guest of this.#guests) {
      const wanted = guest.pane.wanted();
      if (guest.side !== 'own' || !isPaneShown(guest.pane) || wanted === null || !isSharedWith(joined, wanted)) continue;
      if (!this.tree.holds(joinedWant(joined, wanted)) && guest.own.hasTreesFor(joined)) return guest;
    }
    return null;
  }

  #onTree(): Guest<Changed>[] {
    return [...this.#guests].filter((guest) => guest.side === 'page');
  }

  #shownOnTree(): TreePane[] {
    return this.#onTree().map((guest) => guest.pane).filter(isPaneShown);
  }

  // The panes that show the tree now.
  shown(): TreePane[] {
    return [...[...this.#joined].filter(isPaneShown), ...this.#shownOnTree()];
  }

  isShown(): boolean {
    return this.shown().length > 0;
  }

  // The page a whole read is made for: that of the first pane shown that keeps open nodes, none while none does.
  page(): string {
    return this.shown().find((pane) => pane.openNodes)?.openNodes?.page ?? '';
  }

  // A whole read landed: each pane shown takes the open nodes it said for its page, and each pane of another page asks
  // its own, once the session has said it keeps them.
  readWholeSaid(said: TreeReadSaid): void {
    if (said.openNodeIds !== null) this.#pagesKept = true;
    for (const pane of this.shown()) this.#openNodesOf(pane, said);
  }

  #openNodesOf(pane: TreePane, said: TreeReadSaid | null): void {
    if (!pane.openNodes || !this.#pagesKept) return;
    if (said && pane.openNodes.page === said.page) pane.openNodes.answered(said);
    else void pane.openNodes.askedOwn();
  }

  // Whether any pane shows the tree from now on, shown or not.
  hasPanes(): boolean {
    return this.#joined.size > 0 || this.#onTree().length > 0;
  }

  // What the panes joined want, those shown first.
  #joinedWanted(): TreeReadWith | null {
    return ([...this.#joined].find(isPaneShown) ?? [...this.#joined][0])?.wanted() ?? null;
  }

  // What the panes want the trees read with, those shown first, so a read out while the panes are hidden still reads
  // what they want; null while none is joined or wants any. A pane sharing the tree adds the node types it wants, every
  // type when it names none, while it still wants the same beside them.
  wanted(): TreeReadWith | null {
    const first = this.#joinedWanted() ?? this.#shownOnTree()[0]?.wanted() ?? this.#onTree()[0]?.pane.wanted() ?? null;
    if (first === null) return null;
    return this.#shownOnTree().reduce((wanted, pane) => {
      const other = pane.wanted();
      return other !== null && isSharedWith(wanted, other) ? joinedWant(wanted, other) : wanted;
    }, first);
  }

  // What the panes joined count, as one text; as it was at the last check while none is joined.
  #countedNow(): string {
    if (!this.#joined.size) return this.#lastCounted ?? '';
    return [...this.#joined].map((pane) => pane.counted?.() ?? '').join('\n');
  }

  // Whether what the panes count changed since the last check.
  isCountChanged(): boolean {
    const counted = this.#countedNow();
    const isChanged = counted !== (this.#lastCounted ?? counted);
    this.#lastCounted = counted;
    return isChanged;
  }

  // A failure, told where each pane shown tells its own, else where the tree's are told (fail).
  failed(reason: string, doing: string, fail: TreeFailed): void {
    const told = this.shown().filter((pane) => pane.failed);
    if (!told.length) return fail(reason, doing);
    for (const pane of told) pane.failed!(reason, doing);
  }

  // The trees and the edits sent through them shown on every pane that shows the tree from now on.
  shows(trees: ExplorerTrees, saving: Saving): void {
    for (const pane of [...this.#joined, ...this.#onTree().map((guest) => guest.pane)]) {
      pane.openNodes?.drawn(trees);
      pane.shows?.(trees, saving);
    }
  }
}

function isPaneShown(pane: TreePane): boolean {
  return pane.isShown?.() ?? true;
}
