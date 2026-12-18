// The edits of the graph a tree missed while no pane showed it (MissedEdits), kept to read again only the entries they
// changed once a pane shows it again, and bounded, so a tree hidden for a long run of edits holds no more than a few.
import type { NodeChanged } from './tree-reading';

// How many nodes of one practice a hidden tree keeps the edits it missed of: past it, the tree keeps one mark to read
// that practice's tree again once shown in their place, so a tree hidden for a long run of edits holds no more than
// this (sixth judge of card 17d7688e8ff0, fault 1).
export const MISSED_NODES_KEPT = 20;

// What a tree shown again reads for the edits it missed: the nodes they changed, the practices whose trees are read
// again in their place, and whether the roots of every practice are, for a change log that could not say which nodes
// changed.
export type MissedNow = { changed: NodeChanged[]; practices: string[]; isRootsMissed: boolean };

// The edits a tree missed while hidden, each numbered as it came, and the number of the last that could not say which
// nodes changed (0: none): a whole read lets go only those that came before it asked the session, since it holds none of
// those after (sixth judge of card 17d7688e8ff0, fault 2). Each names its node by the paths it stood and stands at as of
// the last edit missed, carried through every edit missed after it, so it is found where the graph names it now, as an
// edit shown at once is (MissedEdit.carriedThrough). One edit is kept for each node, the edits on it made one
// (MissedEdit.followedBy); past MISSED_NODES_KEPT nodes of a practice, its edits give way to one mark to read that
// practice's tree again, with the number of its last edit.
export class MissedEdits {
  readonly #missed: { changed: MissedEdit; seen: number }[] = [];
  readonly #practices = new Map<string, number>();
  #rootsMissedAt = 0;
  #seen = 0;

  // The number of the last edit seen, which a whole read asked now holds.
  get seen(): number {
    return this.#seen;
  }

  // A new number for an edit seen, or for an entry whose read failed, which a whole read asked after it lets go.
  next(): number {
    this.#seen += 1;
    return this.#seen;
  }

  // Keeps an edit missed while hidden: each edit missed before it carried through it, and made one with the edit kept
  // of its node, if any; past MISSED_NODES_KEPT nodes of its practice, only the mark to read that practice again.
  kept(changed: NodeChanged): void {
    const seen = this.next();
    if (this.#practices.has(changed.practice)) return void this.#practices.set(changed.practice, seen);
    const same = this.#missed.find((kept) => kept.changed.isOfNodeAt(changed));
    for (const { changed: kept } of this.#missed) if (kept !== same?.changed) kept.carriedThrough(changed);
    if (same) {
      same.changed.followedBy(changed);
      same.seen = seen;
    } else this.#missed.push({ changed: new MissedEdit(changed), seen });
    if (this.#missed.filter((kept) => kept.changed.practice === changed.practice).length <= MISSED_NODES_KEPT) return;
    this.#missed.splice(0, this.#missed.length, ...this.#missed.filter((kept) => kept.changed.practice !== changed.practice));
    this.#practices.set(changed.practice, seen);
  }

  // A change the change log could not say the nodes of was missed: the roots of every practice are read again.
  rootsMissed(): void {
    this.#rootsMissedAt = this.next();
  }

  // What the edits missed changed, each once, taken to be read again, so none is kept after.
  taken(): MissedNow {
    const changed = this.#missed.splice(0).map(({ changed: each }) => each);
    const practices = [...this.#practices.keys()];
    this.#practices.clear();
    const isRootsMissed = this.#rootsMissedAt > 0;
    this.#rootsMissedAt = 0;
    return { changed, practices, isRootsMissed };
  }

  // A whole read asked once the edits seen through asked had come lets go of them.
  heldThrough(asked: number): void {
    const after = this.#missed.filter(({ seen }) => seen > asked);
    this.#missed.splice(0, this.#missed.length, ...after);
    for (const [practice, seen] of this.#practices) if (seen <= asked) this.#practices.delete(practice);
    if (this.#rootsMissedAt <= asked) this.#rootsMissedAt = 0;
  }

  // Lets go of every edit missed, as a tree letting go of its trees does: shown again, it reads them whole.
  clear(): void {
    this.#missed.length = 0;
    this.#practices.clear();
    this.#rootsMissedAt = 0;
  }
}

// An edit of the graph a hidden tree missed, naming its node by where it stood and where it stands as of the last edit
// missed: each edit missed after it that renamed, moved or removed its node or a node above it carries it along
// (carriedThrough), so once the tree shows it is found where the graph names it now, never by a path the graph gave up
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
