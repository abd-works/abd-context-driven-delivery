// Reading the root a page shows whole, such as the Story UI's story map, the same for every practice's page that shows
// one: read when the page opens, again once the graph's following tells of an edit of a node of the root's practice
// the page did not make itself (EditsMadeOnPage, through any root it shows), again ROOT_READ_AGAIN_MILLISECONDS after the last read that
// answered, for what the change log never tells, such as the root's file changed by hand, and after growing waits after
// one that failed. Every read is made in turn (ReadInTurn): one is out at a time, one asked for meanwhile is owed and one
// follows however many asked, and none starts while an edit is under way. A read of the file already shown is taken on
// by the root the views hold. A read that fails shows its failure, which Retry reads again for; the next read that
// answers takes it away and tells the page the server answers again. Written by the CDD installer into the language
// adapters from harness/installation/templates/typescript/harness/graph/root-reading.ts: change the template, not this.
import { useEffect, useRef, useState, type MutableRefObject } from 'react';

import { ReadInTurn } from '../../cdd-browser-api';
import { ChangesMadeHere, changesAtOrUnder, EditsMadeElsewhere, type GraphChangesJoined } from './graph-changes-followed';
import type { NodeChanged } from './tree-reading';

// The page reads its root whole again this long after its last read answered, though no edit the graph's change log told
// of named it: only for what the log never tells, the root's file changed by hand and, on a page with no file, another
// session opened in the project. Every node edit, a chat's among them, reaches the page through the graph's following at
// once, so a read made every few seconds would ask for the whole root again and again for nothing.
export const ROOT_READ_AGAIN_MILLISECONDS = 60_000;
// How often a read owed for an edit made elsewhere looks again whether the page's own edits have answered.
const READ_OWED_LOOKS_MILLISECONDS = 250;

// The edits a page made itself, through whichever of its roots each went: the positions of the change log each wrote,
// told to every following of the page's roots, each weighing them with a record of its own, since a record lets go of
// what it has weighed (ChangesMadeHere). So an edit made through one root, such as a step added through the map of the
// scenarios file that holds it, has no root of the page read again, the root it shows whole among them: each draws the
// edit from its answer. The change log can tell of an edit before its call answers, as of a rename whose files take a
// second to write, so while any root's call is out every following waits for its answer before weighing what it was told.
export class EditsMadeOnPage {
  readonly #records = new Set<ChangesMadeHere>();
  #saving = 0;

  // Whether a call of one of the page's roots is out, whose changes the log may tell of before it answers.
  get isSaving(): boolean {
    return this.#saving > 0;
  }

  // A graph.batch call of one of the page's roots, sent by send: the changes its answer kept, known as the page's own
  // before any following weighs them.
  async saved<Answer extends { first_position: number; last_position: number } | null>(send: () => Promise<Answer>): Promise<Answer> {
    this.#saving++;
    try {
      const answer = await send();
      if (answer) this.made(answer);
      return answer;
    } finally {
      this.#saving--;
    }
  }

  // The changes an answer of one of the page's roots kept.
  made(answer: { first_position: number; last_position: number }): void {
    this.#records.forEach((record) => record.made(answer));
  }

  // A record of the page's own edits from now on, for one following of a root, until it leaves.
  followed(): { madeHere: ChangesMadeHere; leave: () => void } {
    const madeHere = new ChangesMadeHere();
    this.#records.add(madeHere);
    return { madeHere, leave: () => void this.#records.delete(madeHere) };
  }
}

// The root a page shows, as its practice's client holds it: the file it is read from, the change log's position and the
// session it was read at, its practice, the page's own edits, made through it or another root the page shows, whether an edit made on it is saving,
// and how a read of the same file is taken on, numbered as it starts, so one begun before an edit and answered after it
// is dropped rather than drawn over the edit's answer.
export interface RootShown<Self, Started = unknown> {
  readonly file: string;
  readonly position: number;
  readonly session: string;
  readonly practice: string;
  readonly editsMade: EditsMadeOnPage;
  readonly isSavingAny: boolean;
  readStarting(): Started;
  takeOn(read: Self, started: Started): unknown;
}

// Where a page's reads fail to: the failure shown, put away once a read answers.
export interface RootReadFailures {
  readonly shown: string | null;
  dismiss(): void;
  fail(reason: string, context: string): void;
  failWith(thrown: unknown, context: string): void;
}

// The page's api, which says while the root is catching up with edits, in the server's words.
export interface RootReadApi {
  readonly catchingUp: string | null;
}

// What a page's reads share with its edits, made once for its failures: the calls it makes, where their failures go,
// whether an edit is under way, the refusal the api met last, and what the page repeats once the server answers again.
export interface RootReadCalls<Api extends RootReadApi> {
  api: Api;
  failures: RootReadFailures;
  editing: MutableRefObject<boolean>;
  refusal: MutableRefObject<string | null>;
  serverAnswered: MutableRefObject<() => void>;
}

// How a page reads its root: once, of the file its link names, else of the session open in the project; none when the
// read was refused. what and page name the root and the page in the words a failure says it was doing, such as 'the
// story map' and 'the Story UI'.
export interface RootRead<Api, Root> {
  read(api: Api, file: string | null): Promise<Root | null>;
  what: string;
  page: string;
}

// How the page is told the edits of its session's graph: the following the page keeps, joined for the root's session.
export type RootFollowing<Api, Changed> = (api: Api, session: string, failed: (reason: string, doing: string) => void) => GraphChangesJoined<Changed>;

// The root the page shows, read as the top of this file says, with the failure of the last read, what the server says
// while the root catches up, the page's one following of the graph once joined for the root's session (what the page
// reads beside the root joins it too), and Retry's read.
export function useRootReading<Api extends RootReadApi, Root extends RootShown<Root, Started>, Changed extends { practice: string }, Started = unknown>(
  file: string | null,
  calls: RootReadCalls<Api>,
  reading: RootRead<Api, Root>,
  following: RootFollowing<Api, Changed> | null,
) {
  const [root, setRoot] = useState<Root | null>(null);
  const [failedRead, setFailedRead] = useState<string | null>(null);
  const [catchingUp, setCatchingUp] = useState<string | null>(null);
  const [followed, setFollowed] = useState<GraphChangesJoined<Changed> | null>(null);
  const readAgain = useRef<() => void>(() => {});
  useEffect(() => {
    const { api, failures, editing, refusal, serverAnswered } = calls;
    const { what, page } = reading;
    let stopped = false;
    let held: Root | null = null;
    let failed: string | null = null;
    // Whether the last read answered with a root; false while no read has, or since the last read failed.
    let hasAnswered = false;
    // What the next read is for, as its failure says: what asked for it last, or the page's own wait when nothing did.
    let doing: string | null = null;
    // The last position of the change log the following told of an edit made elsewhere: a root answered from before it,
    // as the server answers while that edit still holds the graph, is read again after a short wait (ReadInTurn) until
    // a root holds it; -1 while none is told, and once the log went back.
    let wanted = -1;
    // The page's own edits, as the following of the root shown weighs them; none before the first read.
    let ownEdits: { madeHere: ChangesMadeHere; leave: () => void } | null = null;
    const failedWith = (failure: string | null) => { failed = failure; setFailedRead(failure); };
    const answered = () => {
      hasAnswered = true;
      if (failed && failures.shown === failed) failures.dismiss();
      if (failed) failedWith(null);
      serverAnswered.current();
    };
    const readOnce = async (): Promise<boolean> => {
      refusal.current = null;
      const started = held?.readStarting();
      const next = await reading.read(api, file);
      if (stopped) return false;
      setCatchingUp(api.catchingUp);
      if (!next) {
        hasAnswered = false;
        if (refusal.current) failedWith(refusal.current);
        return false;
      }
      answered();
      followedFor(next);
      if (held && held.file === next.file) held.takeOn(next, started as Started);
      else {
        held = next;
        ownEdits?.leave();
        ownEdits = next.editsMade.followed();
        setRoot(next);
      }
      if (next.position >= wanted) return true;
      doing = `Reading ${what} again until it holds an edit made elsewhere`;
      return false;
    };
    const readReporting = async (): Promise<boolean> => {
      while (editing.current && !stopped) await new Promise((resume) => setTimeout(resume, READ_OWED_LOOKS_MILLISECONDS));
      const context = doing ?? (hasAnswered ? `Reading ${what} again for a file changed by hand` : `Reading ${what} again after a read that failed`);
      doing = null;
      try {
        return await readOnce();
      } catch (thrown) {
        hasAnswered = false;
        failures.failWith(thrown, context);
        failedWith(failures.shown);
        return false;
      }
    };
    const reads = new ReadInTurn(readReporting, ROOT_READ_AGAIN_MILLISECONDS);
    const readFor = (context: string): Promise<boolean> => {
      doing = context;
      return reads.asked();
    };
    // The edits the graph's following tells of, weighed once the page's own edits have answered: one made elsewhere of
    // a node of the root's practice has the root read again until a root holds it.
    const shown = new EditsMadeElsewhere<Changed>({
      shows: (node) => node.practice === held?.practice,
      get madeHere() { return ownEdits?.madeHere ?? null; },
      get isSaving() { return editing.current || (held?.isSavingAny ?? false) || (held?.editsMade.isSaving ?? false); },
      readAgain: (upTo) => {
        wanted = Math.max(wanted, upTo);
        void readFor(`Reading ${what} again after an edit made elsewhere`);
      },
      wentBack: () => { wanted = -1; },
    });
    // The following's call held open failed, as when the cdd server went down: the root is read at once, so the page
    // shows the failure a read meets, with Retry, and reads again until it answers; a read that answers leaves the
    // following's own failure to be told.
    const followingFailed = (reason: string, doingThen: string) => {
      hasAnswered = false;
      void readFor(doingThen).then((isRead) => { if (isRead) failures.fail(reason, doingThen); });
    };
    // The graph's following of the session the root shown is in, joined once the root is read and joined again for
    // another session's root, at the position the root was read at, so an edit made between the read and the join is told.
    let joined: { session: string; leave: () => void } | null = null;
    const followedFor = (next: Root) => {
      if (!following || joined?.session === next.session) return;
      joined?.leave();
      const followedNow = following(api, next.session, followingFailed);
      joined = { session: next.session, ...followedNow.join(shown, next.position) };
      setFollowed(followedNow);
    };
    void readFor(`Opening ${what} in ${page}`);
    readAgain.current = () => void readFor(`Reading ${what} again from Retry`);
    return () => {
      stopped = true;
      reads.stop();
      shown.stop();
      joined?.leave();
      ownEdits?.leave();
    };
  }, [calls, file, following, reading]);
  return { root, failedRead, catchingUp, followed, readAgain: () => readAgain.current() };
}

// A root read beside the one a page shows whole, as the Story UI reads the scenarios files of a story it opened: a root
// that says where it stands (RootShown) and reads itself again through its own tool, taking the answer on.
export interface RootReadBeside<Self> extends RootShown<Self> {
  show(): Promise<Self | null>;
}

// The roots a page reads beside the one it shows whole, several at once, each by its file: a root is read when a view
// first asks for it, and one read of it is shared by every view showing it, so a file being read is not read again until
// that read answers. A view that follows a root already read takes it as held, reading it again only when the change log
// has moved past that read. While a view follows the node at a path of a root, the root is read again only once the graph's
// following tells of an edit made elsewhere of that node or a node under it, in turn (ReadInTurn), until a read holds
// that edit; a root no edit names is never read again, so a page left still reads nothing. A read that fails is read
// again after growing waits. following is the page's one following of the graph, none on a page that follows nothing;
// editsMade the page's own edits, those of the root it shows whole among them, which read no root again.
export class RootsReadBeside<Root extends RootReadBeside<Root>, Changed extends NodeChanged> {
  readonly #held = new Map<string, Root>();
  readonly #reading = new Map<string, Promise<Root | null>>();

  // unread is a root of file not read yet, to read it through.
  constructor(
    private readonly unread: (file: string) => Root,
    private readonly following: GraphChangesJoined<Changed> | null = null,
    private readonly editsMade: EditsMadeOnPage = new EditsMadeOnPage(),
  ) {}

  // The root of file as it holds it now: the one already read, read again, else a new one. A read that fails answers
  // null, and the page shows its failure as it shows every other.
  read(file: string): Promise<Root | null> {
    const running = this.#reading.get(file);
    if (running) return running;
    const read = (this.#held.get(file) ?? this.unread(file)).show().then((shown) => {
      if (shown) this.#held.set(file, shown);
      return shown;
    });
    this.#reading.set(file, read);
    const forget = () => { this.#reading.delete(file); };
    read.then(forget, forget);
    return read;
  }

  // The node at path of the root of file, while a view shows it: the root already read handed to shown at once, else read
  // now; and read again as the top of this class says, a root held once the change log stands past the read it holds
  // (the following's join says so). Each read is handed to shown.
  followed(file: string, path: string, shown: (root: Root) => void): { stop: () => void } {
    let wanted = -1;
    const held = this.#held.get(file) ?? null;
    let root: Root | null = held;
    const editsMade = this.editsMade;
    const ownEdits = editsMade.followed();
    const reads = new ReadInTurn(async () => {
      const read = await this.read(file).catch(() => null);
      if (!read) return false;
      root = read;
      shown(read);
      return read.position >= wanted;
    }, null);
    const edits = new EditsMadeElsewhere<Changed>({
      shows: (changed) => root !== null && changesAtOrUnder(changed, root.practice, path),
      get madeHere() { return ownEdits.madeHere; },
      get isSaving() { return (root?.isSavingAny ?? false) || editsMade.isSaving; },
      readAgain: (upTo) => {
        wanted = Math.max(wanted, upTo);
        void reads.asked();
      },
      wentBack: () => { wanted = -1; },
    });
    const joined = this.following?.join(edits, held?.position);
    if (held) shown(held);
    else void reads.asked();
    return {
      stop: () => {
        reads.stop();
        edits.stop();
        joined?.leave();
        ownEdits.leave();
      },
    };
  }
}

// The roots of files, in their order, that hold the node at path, read beside the page's root and followed while the view
// is drawn (RootsReadBeside.followed): each shows as soon as its read answers, so a slow file never holds back the
// others, and the view is drawn again each time a root's answer or edit changes what it shows. None while roots is none.
export function useRootsReadBeside<Root extends RootReadBeside<Root> & { readonly file: string; onChanged(listener: () => void): () => void }, Changed extends NodeChanged>(
  roots: RootsReadBeside<Root, Changed> | null,
  files: readonly string[],
  path: string,
): Root[] {
  const [held, setHeld] = useState<Root[]>([]);
  const [, drawAgain] = useState(0);
  const joinedFiles = files.join(FILES_APART);
  useEffect(() => {
    if (!roots || !joinedFiles) return;
    let stopped = false;
    const read = joinedFiles.split(FILES_APART);
    setHeld([]);
    const shownNow = (root: Root) => {
      if (!stopped) setHeld((was) => [...was.filter((each) => each.file !== root.file), root].sort((one, other) => read.indexOf(one.file) - read.indexOf(other.file)));
    };
    const followings = read.map((file) => roots.followed(file, path, shownNow));
    return () => {
      stopped = true;
      followings.forEach((following) => following.stop());
    };
  }, [roots, joinedFiles, path]);
  useEffect(() => {
    const stopListening = held.map((root) => root.onChanged(() => drawAgain((count) => count + 1)));
    return () => stopListening.forEach((stop) => stop());
  }, [held]);
  return held;
}

// The files a view reads beside its root, joined into one value, so the view reads them again only when the list changes.
const FILES_APART = '\n';
