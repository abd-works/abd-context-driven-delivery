// The one following of the session's graph a page keeps (GraphChangesFollowed): one call held open on
// session.graph_changes_after, whatever number of panes follow it, telling each pane joined the nodes an edit changed,
// such as a node a chat edits, so each reads again only those and a node shown in two panes changes in both.
import { useEffect, useRef } from 'react';

import { CallingAgain, DOCUMENT_SHOWN, HeldCall, READ_AGAIN_AFTER_FAILURES_MS, ReadFailed, type PageShown } from '../../cdd-browser-api';
import { isAtOrUnder, pathMoved } from './drawn-edits';
import type { NodeData, NodeSourceData } from './graph';
import type { NodeChanged } from './tree-reading';

// How long the page waits before asking again after a call that answered no edit: the server holds a call open for 25
// seconds before it answers none, so this only keeps a server that answers at once from being asked in a loop.
const QUIET_MILLISECONDS = 1000;
// How often a pane whose own edit is still saving looks again whether it has answered, before it weighs the edits told.
const OWN_EDITS_LOOKED_AT_MILLISECONDS = 250;

// Where the change log stands, with the nodes changed past the position asked, as session.graph_changes_after answers
// them. Changed is the node an edit changed as the app's session answers it (the session's ChangedNodeData), given by
// the app that makes the following, so the base names nothing of the session. files_changed names each file sent as
// shown whole that no longer holds the version sent, such as one a chat's editor wrote outside the node tools.
export type GraphChangesAnswered<Changed> = { position: number; changed: Changed[]; files_changed?: string[] };

// The files the panes show whole, each named from the project by the version of its content they read.
export type ShownWhole = Record<string, string>;

// The session's call that waits past a position of its change log, or until a file shown whole holds another version;
// signal lets go of it.
export interface GraphChangesAsked<Changed> {
  graphChangesAfter(position: number, shownWhole?: ShownWhole, signal?: AbortSignal): Promise<GraphChangesAnswered<Changed> | null>;
}

// The positions of the change log a pane is told of at once: past after, up to and with upTo.
export type ChangesSpan = { after: number; upTo: number };

// What a pane does with the nodes an edit changed: reads again what shows them, those the edits of span changed, which
// a pane that drew its own edits at once reads nothing for (ChangesMadeHere); and, when the change log cannot say which
// nodes changed, as after the cdd server started again, the root of each practice it shows, with known, the edits the
// log still names since it went back, in the order they were made, so a node shown that one of them renamed is followed
// to where it stands now (card db4eb3ba1918). A pane that shows files
// whole names them by the version it read (shownWhole), and is told each the call found holding another (filesChanged),
// since a file written outside the node tools never reaches the change log.
export interface ChangesShown<Changed> {
  changedAt(changed: Changed[], span: ChangesSpan): Promise<void>;
  rootsChanged(known?: Changed[]): Promise<void>;
  shownWhole?(): ShownWhole;
  filesChanged?(files: string[]): Promise<void>;
}

// What a pane joins to be told the graph's changes: the page's one following (GraphChangesFollowed), or what hands it
// on, such as a framing page's messages to the page it frames. after, when given, is the position of the change log the
// pane's content was read at: an edit past it the pane was not told of before it joined has it read its roots again, so
// an edit made between its read and its join is never lost (seventh judge of card 17d7688e8ff0, F1). A pane that shows
// files whole says when they, or the versions it read them at, changed (shownWholeChanged), so the call held carries
// them (card d0f0765cf550).
export interface GraphChangesJoined<Changed> {
  join(shown: ChangesShown<Changed>, after?: number): { leave: () => void };
  shownWholeChanged?(): void;
}

// The positions of the change log a pane's own edits wrote, each graph.batch answer's first to last position, so a
// change the log tells it of that is wholly its own, drawn at once already, is read for nothing. A span told is let go of
// with every position at or before it, so the record holds only the edits not yet told.
export class ChangesMadeHere {
  #made: ChangesSpan[] = [];

  // A graph.batch answer of the pane's: the changes it kept, none when it kept none (positions 0).
  made(answer: { first_position: number; last_position: number }): void {
    if (answer.first_position > 0 && answer.last_position >= answer.first_position) this.#made.push({ after: answer.first_position - 1, upTo: answer.last_position });
  }

  // The change log went back, as after the cdd server started again: its positions name other edits now, so the pane's
  // own spans are let go of, and an edit another chat makes at a position the pane once wrote is read for.
  forget(): void {
    this.#made = [];
  }

  // Whether every change of span is one of the pane's own; the record lets go of every position up to span's last.
  holdsAll(span: ChangesSpan): boolean {
    let position = span.after;
    for (const made of [...this.#made].sort((one, other) => one.after - other.after)) {
      if (made.after > position) break;
      position = Math.max(position, made.upTo);
    }
    this.#made = this.#made.filter((made) => made.upTo > span.upTo);
    return position >= span.upTo;
  }
}

// Whether changed is an edit of the node at path of practice, or of a node under it, before the edit or after it, as a
// pane showing that node with what is under it reads it again for.
export function changesAtOrUnder(changed: NodeChanged, practice: string, path: string): boolean {
  const atOrUnder = (each: string | null) => each !== null && isAtOrUnder(each, path);
  return changed.practice === practice && (atOrUnder(changed.path) || atOrUnder(changed.path_after));
}

// Where the node of practice at path stands after the edits changed, taken in the order they were made: at path when
// none moved it, where a rename or a move of it, or of a node above it, put it, and nowhere (null) once one removed it or
// a node above it. A pane holds a node it shows by its path, which the change log tells, never by an id that names the
// node as it was, so a node a chat renamed is read where it is now (card 17d7688e8ff0: the Content Viewer kept an epic a
// chat renamed, since it read it again by its old id).
export function pathAfter(changed: readonly NodeChanged[], practice: string, path: string): string | null {
  let now: string | null = path;
  for (const each of changed) {
    if (now === null) return null;
    if (each.practice !== practice || each.path === each.path_after) continue;
    now = pathMoved(now, each.path, each.path_after);
  }
  return now;
}

// A node a pane shows: the id it was read with, and its place, the practice it is of and its path.
export type ShownNode = { nodeId: string; practice: string; path: string };

// The read of the graph's source of the node it holds at a place, as its generated client makes it, none when it holds
// none (graph.source_at), beside the reads of the session's graph (SessionGraphRead).
export interface GraphSourceRead {
  sourceAt(practice: string, path: string): Promise<NodeSourceData | null>;
}

// What a pane is told of a node it shows that edits made elsewhere moved or removed: the node the graph holds where it
// stands now, which gives it another id; that it is gone, with the path it was shown at; or why it could not be read.
export interface ShownNodeFollowing {
  moved(nodeId: string, node: NodeData): void;
  removed(nodeId: string, path: string): void;
  failed(nodeId: string, failure: unknown): void;
}

// The nodes a pane shows, followed through the edits made elsewhere, such as a chat's, that the change log tells: each
// is held by its place, never by an id that names it as it was, so a node renamed or moved, or under one that was, is
// read where it stands now (pathAfter) and the pane told the node the graph holds there; a node removed, or under one
// that was, or one the graph no longer holds where the edits put it, is told removed. When the change log could not say
// every node changed (placesUnsure), as after the cdd server started again, each node the edits it still names left
// where it was is read there too: one the graph holds there under another id is told moved, and one it holds nowhere
// there told removed, so a node renamed by an edit the log lost is never read again at a path that is gone (card
// db4eb3ba1918). A node shown with no practice or no path, as a folder's, is not followed.
export class ShownNodesFollowed {
  constructor(
    private readonly sources: GraphSourceRead,
    private readonly pane: ShownNodeFollowing,
  ) {}

  async followed(shown: readonly ShownNode[], changed: readonly NodeChanged[], placesUnsure = false): Promise<void> {
    const toRead = new Map<string, { practice: string; path: string; was: string }>();
    const seen = new Set<string>();
    for (const { nodeId, practice, path } of shown) {
      if (!practice || !path || seen.has(nodeId)) continue;
      seen.add(nodeId);
      const now = pathAfter(changed, practice, path);
      if (now === null) this.pane.removed(nodeId, path);
      else if (now !== path || placesUnsure) toRead.set(nodeId, { practice, path: now, was: path });
    }
    await Promise.all([...toRead].map(([nodeId, place]) => this.#read(nodeId, place)));
  }

  async #read(nodeId: string, { practice, path, was }: { practice: string; path: string; was: string }): Promise<void> {
    try {
      const source = await this.sources.sourceAt(practice, path);
      if (!source) this.pane.removed(nodeId, was);
      else if (path !== was || source.node.node_id !== nodeId) this.pane.moved(nodeId, source.node);
    } catch (failure) {
      this.pane.failed(nodeId, failure);
    }
  }
}

// A pane that reads its content again for the edits the graph's following tells it of: which changed nodes it shows,
// the positions of its own edits (none while it shows nothing), whether one of its own is still saving, how it reads
// again, given the last position told, -1 when the log could not say, with every node the edits made elsewhere changed,
// in the order they were made, so a node it shows is read where they put it (pathAfter), none when the log could not
// say, and then known, the edits the log still names, in the order they were made; and what it lets go of when the log
// went back.
// A pane showing files whole also names them by the version it read, and reads again those told changed.
export interface PaneReadAgain<Changed> {
  shows(changed: Changed): boolean;
  readonly madeHere: ChangesMadeHere | null;
  readonly isSaving: boolean;
  readAgain(upTo: number, changed: Changed[] | null, known?: Changed[]): void;
  wentBack?(): void;
  shownWhole?(): ShownWhole;
  filesChanged?(files: string[]): void;
}

// The edits a pane is told of, weighed once its own edits have answered, so an edit of its own is known by its answer's
// positions before it is taken for one made elsewhere. For every edit made elsewhere that changed a node the pane shows,
// and when the log cannot say which nodes changed, the pane reads again, once for all those told meanwhile.
export class EditsMadeElsewhere<Changed> implements ChangesShown<Changed> {
  // Each change told and not yet weighed; known, for a log that could not say every node changed, the edits it still named.
  #told: { changed: Changed[] | null; span: ChangesSpan | null; known?: Changed[] }[] = [];
  #looking: ReturnType<typeof setTimeout> | null = null;
  #stopped = false;

  constructor(private readonly pane: PaneReadAgain<Changed>) {}

  shownWhole(): ShownWhole {
    return this.pane.shownWhole?.() ?? {};
  }

  async filesChanged(files: string[]): Promise<void> {
    if (!this.#stopped) this.pane.filesChanged?.(files);
  }

  async changedAt(changed: Changed[], span: ChangesSpan): Promise<void> {
    this.#told.push({ changed, span });
    this.#lookAfter(0);
  }

  // The log cannot say which nodes changed, as after the cdd server started again, when its positions begin low and
  // name other edits than those the pane wrote or waited for (seventh judge of card 17d7688e8ff0, F3).
  async rootsChanged(known: Changed[] = []): Promise<void> {
    this.pane.wentBack?.();
    this.pane.madeHere?.forget();
    this.#told.push({ changed: null, span: null, known });
    this.#lookAfter(0);
  }

  // Weighs nothing more, as when the pane is closed.
  stop(): void {
    this.#stopped = true;
    if (this.#looking) clearTimeout(this.#looking);
  }

  #lookAfter(milliseconds: number): void {
    this.#looking ??= setTimeout(() => this.#lookedAt(), milliseconds);
  }

  #lookedAt(): void {
    this.#looking = null;
    if (this.#stopped) return;
    if (this.pane.isSaving) return this.#lookAfter(OWN_EDITS_LOOKED_AT_MILLISECONDS);
    const elsewhere = this.#told.filter(({ changed, span }) => !changed || !span || this.#isElsewhere(changed, span));
    this.#told = [];
    if (!elsewhere.length) return;
    const upTo = Math.max(-1, ...elsewhere.map(({ span }) => span?.upTo ?? -1));
    if (elsewhere.every((told) => told.changed)) return this.pane.readAgain(upTo, elsewhere.flatMap((told) => told.changed ?? []));
    this.pane.readAgain(upTo, null, elsewhere.flatMap((told) => told.changed ?? told.known ?? []));
  }

  // Whether span holds an edit not the pane's own that changed a node it shows; its own spans are let go of either way.
  #isElsewhere(changed: Changed[], span: ChangesSpan): boolean {
    const madeHere = this.pane.madeHere;
    return madeHere !== null && !madeHere.holdsAll(span) && changed.some((each) => this.pane.shows(each));
  }
}

// The page's one call held open on the session's graph (HeldCall, as every call a page holds open). It first asks where
// the change log stands, then waits past that position, and tells every pane joined each node changed after it; a log
// that went back, or that names no node past it, has each pane read again the root of each practice it shows. A pane
// that joins saying the position its content was read at starts a following from there, or, joining one that stands
// past it, reads its roots again. It follows while a pane is joined, and stops when the last one leaves, letting go of
// the call held. A call that fails is held again after each of failedWaitsMs in turn, then as long apart as HeldCall
// holds one that keeps failing, so a server that is down is not asked in a loop; and none is held on a hidden page until
// it is shown again. The first failure of a run of them is told; but a read the cdd server's restart failed (ReadFailed)
// is told only once the waits are used up, since it comes back by itself with the server, and an answer of null, which
// the page's api gives for a call it refused and told itself, is told nothing more. Each call carries the files the panes
// show whole by the version they read, and a pane is told each the answer names changed; a file told is sent no more
// until the pane holds another version of it, so the call does not answer it again before the pane has read it. When
// the files shown change (shownWholeChanged), the call held is let go of and held again with them from the same
// position, so an edit it would have named is named by the next.
export class GraphChangesFollowed<Changed> implements GraphChangesJoined<Changed> {
  readonly #panes = new Set<{ readonly shown: ChangesShown<Changed>; readonly after: number }>();
  // The following under way: its call held, the change log's last position it knows, -1 before its first answer, and
  // whether the last answer named nothing new, so the next call waits a while.
  #following: Following | null = null;
  #hasFailed = false;
  // The calls failed in a row, which say when a read the restart failed is told.
  #failedInARow = 0;
  // The files shown whole the call held now carries; none while none is held.
  #asking: { readonly sent: string } | null = null;
  // Each file told changed, by the version it was sent with, sent no more while a pane shows it at that version.
  readonly #toldChanged = new Map<string, string>();

  // app names the app the page is in, as its failures say it, such as "the Graph app".
  constructor(
    private readonly asked: () => GraphChangesAsked<Changed>,
    private readonly fail: (reason: string, doing: string) => void,
    private readonly app: string,
    private readonly failedWaitsMs: readonly number[] = READ_AGAIN_AFTER_FAILURES_MS,
    private readonly page: PageShown = DOCUMENT_SHOWN,
  ) {}

  // The files the panes show whole, or their versions, changed: the call held is asked again when it carries others.
  shownWholeChanged(): void {
    if (this.#following && this.#asking && JSON.stringify(this.#shownWhole()) !== this.#asking.sent) this.#following.held.askAgain();
  }

  // Tells shown each change from now on, until leave is called.
  join(shown: ChangesShown<Changed>, after = -1): { leave: () => void } {
    const pane = { shown, after };
    this.#panes.add(pane);
    if (!this.#following) this.#start(after);
    else if (after >= 0 && this.#following.position > after) void shown.rootsChanged();
    return {
      leave: () => {
        this.#panes.delete(pane);
        if (this.#panes.size || !this.#following) return;
        this.#following.held.stop();
        this.#following = null;
      },
    };
  }

  #start(position: number): void {
    const following: Following = { position, isQuiet: false, held: null! };
    following.held = new HeldCall(
      (signal) => this.#heldOnce(following, signal),
      () => this.#following === following,
      // Never missing: an answer of null is a call the page's api refused and told itself (#heldOnce).
      { failed: (cause) => this.#failed(cause), missing: () => undefined },
      { failedWaits: CallingAgain.atWaits(this.failedWaitsMs), answeredWait: () => (following.isQuiet ? QUIET_MILLISECONDS : 0), page: this.page },
    );
    this.#following = following;
    following.held.hold();
  }

  // One call held past the position the following knows, carrying the files shown whole; what it answers is told to the
  // panes, unless it was let go of meanwhile.
  async #heldOnce(following: Following, signal: AbortSignal): Promise<GraphChangesAnswered<Changed> | null> {
    const shownWhole = this.#shownWhole();
    const asking = (this.#asking = { sent: JSON.stringify(shownWhole) });
    let answer: GraphChangesAnswered<Changed> | null;
    try {
      answer = await this.asked().graphChangesAfter(following.position, shownWhole, signal);
    } finally {
      if (this.#asking === asking) this.#asking = null;
    }
    if (signal.aborted) return null;
    if (answer === null) throw REFUSED_AND_TOLD;
    if (typeof answer?.position !== 'number' || !Array.isArray(answer.changed)) throw new Error(`The session's graph answered no position and no nodes changed: ${JSON.stringify(answer)}`);
    this.#hasFailed = false;
    this.#failedInARow = 0;
    const known = await this.#knownSinceWentBack(following, answer, signal);
    if (signal.aborted) return null;
    await this.#toldOf(following, answer, shownWhole, known);
    return answer;
  }

  // The edits the change log names since it went back before the position the following knew, as after the cdd server
  // started again and began its log anew: asked from its start, which it answers at once while it holds any. Its
  // positions past the following's are the following's own to wait past, so none is asked for a log that did not go back.
  async #knownSinceWentBack(following: Following, answer: GraphChangesAnswered<Changed>, signal: AbortSignal): Promise<Changed[]> {
    if (following.position < 0 || answer.position >= following.position || answer.position <= 0) return [];
    const since = await this.asked().graphChangesAfter(0, {}, signal);
    return since?.changed ?? [];
  }

  // Tells the panes what answer names: the files changed, and the nodes changed past the position the following knew;
  // for a log that went back, with the roots read again, the edits known since it went back.
  async #toldOf(following: Following, answer: GraphChangesAnswered<Changed>, shownWhole: ShownWhole, known: Changed[]): Promise<void> {
    if (answer.files_changed?.length) await this.#filesTold(answer.files_changed, shownWhole);
    const was = following.position;
    following.position = answer.position;
    following.isQuiet = was >= 0 && answer.position === was && !answer.files_changed?.length;
    if (was < 0) await this.#toldPast(answer.position);
    else if (answer.position < was) await this.#rootsTold(known);
    else if (answer.position !== was) await this.#told(answer.changed.length === 0 ? null : answer.changed, { after: was, upTo: answer.position });
  }

  // Tells every pane joined its roots changed, with the edits known since the log went back.
  async #rootsTold(known: Changed[]): Promise<void> {
    await Promise.all([...this.#panes].map(({ shown }) => shown.rootsChanged(known)));
  }

  // Tells each pane that joined saying a position before position, while the following did not know where the log
  // stood, that its roots changed: the edits between are not named.
  async #toldPast(position: number): Promise<void> {
    await Promise.all([...this.#panes].filter(({ after }) => after >= 0 && after < position).map(({ shown }) => shown.rootsChanged()));
  }

  // The files every pane shows whole, by the version each read, those told changed at that version left out.
  #shownWhole(): ShownWhole {
    const shown: ShownWhole = {};
    for (const { shown: pane } of this.#panes) Object.assign(shown, pane.shownWhole?.() ?? {});
    for (const [file, version] of [...this.#toldChanged]) {
      if (shown[file] === version) delete shown[file];
      else this.#toldChanged.delete(file);
    }
    return shown;
  }

  // Tells each pane showing them whole the files found changed since the version sent.
  async #filesTold(files: string[], sent: ShownWhole): Promise<void> {
    for (const file of files) if (sent[file] !== undefined) this.#toldChanged.set(file, sent[file]!);
    await Promise.all([...this.#panes].map(({ shown }) => {
      const showing = files.filter((file) => shown.shownWhole?.()[file] !== undefined);
      return showing.length ? shown.filesChanged?.(showing) : undefined;
    }));
  }

  // Tells every pane joined the nodes changed, or, with null, that the log cannot say which.
  async #told(changed: Changed[] | null, span: ChangesSpan): Promise<void> {
    await Promise.all([...this.#panes].map(({ shown }) => (changed ? shown.changedAt(changed, span) : shown.rootsChanged())));
  }

  // A call that failed with cause, REFUSED_AND_TOLD for one the page's api refused and told itself: counted, and told
  // when it is the first of a run, unless the api told it or it is a read the restart failed whose waits are not used up.
  #failed(cause: unknown): void {
    this.#failedInARow += 1;
    if (cause === REFUSED_AND_TOLD) return;
    if (cause instanceof ReadFailed && this.#failedInARow <= this.failedWaitsMs.length) return;
    if (!this.#hasFailed) this.fail(cause instanceof Error ? cause.message : String(cause), `Following the edits of the session's graph in ${this.app}`);
    this.#hasFailed = true;
  }
}

// A following of the graph under way, made each time the first pane joins.
type Following = { position: number; isQuiet: boolean; held: HeldCall };

// What a call answered with null fails with: the page's api refused it and told the person itself.
const REFUSED_AND_TOLD = Symbol('refused and told by the page');

// Joins shown, as it is at each render, to the page's following of the graph while the component shows: the changes it
// is told, and the files it shows whole with those found changed.
export function useGraphChangesFollowed<Changed>(followed: GraphChangesJoined<Changed>, shown: ChangesShown<Changed>): void {
  const joined = useRef<ReturnType<GraphChangesJoined<Changed>['join']> | null>(null);
  const newest = useRef(shown);
  newest.current = shown;
  useEffect(() => {
    const joining = followed.join({
      changedAt: (changed, span) => newest.current.changedAt(changed, span),
      rootsChanged: (known) => newest.current.rootsChanged(known),
      shownWhole: () => newest.current.shownWhole?.() ?? {},
      filesChanged: async (files) => newest.current.filesChanged?.(files),
    });
    joined.current = joining;
    return () => {
      joining.leave();
      joined.current = null;
    };
  }, [followed]);
}
