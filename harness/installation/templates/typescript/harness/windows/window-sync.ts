import type { CddApi } from '../../cdd-shared';
import { DOCUMENT_SHOWN, READ_AGAIN_AFTER_FAILURES_MS, ReadInTurn, type PageShown } from '../../cdd-browser-api';
import { WindowsClientGenerated, type WindowMessageData, type WindowsData } from './windows';

// How a window is synchronized with the others (harness/windows): the parent drives them, a child follows the parent,
// and a window that is off neither drives nor follows. Which kinds of window there are, and which sync a press turns a
// window to, the hub answers (Windows.kinds, OpenWindow.next_sync).
export type WindowSyncChoice = 'parent' | 'child' | 'off';

// A file a person selected, or the lines of it a selected node covers, with that node's id.
export type SyncedFile = { path: string; start?: number; end?: number; nodeId?: string };

// What a person selected in a window: the graph's nodes, by the ids every window reads from the session's graph, and
// the files and lines they sit in, so a window that shows files and not nodes can follow it too.
export type SyncedSelection = { nodeIds: string[]; files: SyncedFile[] };
// The nodes a person opened and closed in one window, by their ids, which every window synced with it opens and closes
// too, both ways (card 1a0d457442ba).
export type SyncedOpened = { opened: string[]; closed: string[] };

// The least time between two asks of a page, so a page whose windows are told something after something else, as while
// a person clicks through a tree, draws them no more often than once a second.
export const FOLLOW_EVERY_MILLISECONDS = 1_000;
// How long the hub holds a page's ask open while none of its windows has anything to follow (Windows.since_each): it
// answers as soon as another window says something, so an idle page asks about twice a minute, where it asked every
// second, about 65 times a minute (card 0515f1bd9a44).
export const WAIT_FOR_NEWS_SECONDS = 25;
// How long a window waits to ask again after failedBefore asks before it failed in a row: longer each time, up to the
// last of READ_AGAIN_AFTER_FAILURES_MS, so a cdd server that is down is not asked every second by every window.
export function followedAgainAfter(failedBefore: number): number {
  return READ_AGAIN_AFTER_FAILURES_MS[Math.min(failedBefore, READ_AGAIN_AFTER_FAILURES_MS.length - 1)];
}
// How many asks in a row may fail before the window shows it: a cdd server restarting, as cdd.restart or a repin
// restarts it, refuses the asks made while it is down, and an ask after it answers again. Four failed in a row, about
// 14 seconds of failing with the waits growing between them, is a server that is not coming back.
export const FAILED_FOLLOWS_SHOWN = 4;
// What a window does with what another said, and the id of the window that said it.
type Follower<Payload> = (payload: Payload, window: string) => Promise<void> | void;

// The asks of one page's windows: one ask held open on the hub's since_each for every window the page has started, in
// place of one ask a second for each pane (card 17d7688e8ff0: 176 asks a still minute with four panes shown), then one
// ask a second for them all (card 0515f1bd9a44). The hub answers it as soon as a window has something to follow, else
// with nothing after WAIT_FOR_NEWS_SECONDS, and the next is held FOLLOW_EVERY_MILLISECONDS after it answered. A
// window not joined yet joins first: its start lets go of the ask held, so it joins at once, and an ask that joins a
// window asks the others without holding, so the window joined is asked for at the next. followNow lets go of it too,
// and asks without holding. A failed ask is counted against each window it asked for, so each window says its failure
// as it did alone. The page asks nothing while it holds no started window, and every ask of a started window goes
// through the page's one ask in turn, so no two asks from one version are out at once, and an ask let go of is drawn
// for no window, so no message reaches a window twice.
class PageWindows {
  readonly client: WindowsClientGenerated;
  private readonly started = new Set<WindowSync>();
  private asks: ReadInTurn | null = null;
  // What lets go of the ask held now; none while none is out.
  private letGo: AbortController | null = null;
  // Whether the next ask answers at once, without being held, as followNow asks.
  private answersAtOnce = false;

  constructor(api: CddApi, private readonly page: PageShown) {
    this.client = new WindowsClientGenerated(api);
  }

  // A window started: the page asks for it from now on, at once for its join; the answer stops asking for it.
  joined(window: WindowSync): () => void {
    this.started.add(window);
    this.asks ??= new ReadInTurn(() => this.ask(), FOLLOW_EVERY_MILLISECONDS, followedAgainAfter, this.page);
    this.askedAgain();
    return () => this.left(window);
  }

  // An ask now for window: the page's next ask in turn when the page asks for it, else window's own, as for a window
  // a spec or a view asks without starting it. Answers whether the hub answered.
  askedNow(window: WindowSync): Promise<boolean> {
    if (!this.asks || !this.started.has(window)) return window.followedAlone();
    this.answersAtOnce = true;
    return this.askedAgain();
  }

  // What the hub answers each of windows to follow, by window id: at once, or held open up to waitSeconds while none of
  // them has anything to follow. One let go of by signal answers nothing, whether or not the api ends it then.
  async since(windows: WindowSync[], waitSeconds = 0, signal?: AbortSignal): Promise<Record<string, WindowMessageData[]>> {
    const versions = Object.fromEntries(windows.map((window) => [window.id, window.followedTo]));
    if (!signal) return (await this.client.sinceEach(versions, waitSeconds)) ?? {};
    const lettingGo = new Promise<null>((resolve) => signal.addEventListener('abort', () => resolve(null), { once: true }));
    const asked = this.client.sinceEach(versions, waitSeconds, signal);
    asked.catch(() => undefined);
    const answer = await Promise.race([asked.catch((cause) => (signal.aborted ? null : Promise.reject(cause))), lettingGo]);
    return signal.aborted ? {} : (answer ?? {});
  }

  // Lets go of the ask held now and asks again at once: the next ask in turn, after the one let go of ends.
  private askedAgain(): Promise<boolean> {
    this.letGo?.abort();
    return this.asks!.asked();
  }

  private left(window: WindowSync): void {
    this.started.delete(window);
    if (this.started.size > 0) return;
    this.asks?.stop();
    this.asks = null;
    this.letGo?.abort();
  }

  // One ask of the page: each window that joins first joins, and the rest are asked together. Answers whether the hub
  // answered any of them, so a server that is down is asked after longer waits, and one window failing, such as one
  // whose join the hub refuses, slows no other window of the page.
  private async ask(): Promise<boolean> {
    const windows = [...this.started];
    const following = windows.filter((window) => !window.joinsFirst);
    const isHeld = !this.answersAtOnce && following.length === windows.length;
    this.answersAtOnce = false;
    const letGo = (this.letGo = new AbortController());
    const asked = following.length > 0 ? this.since(following, isHeld ? WAIT_FOR_NEWS_SECONDS : 0, letGo.signal) : null;
    const answered = await Promise.all(
      windows.map((window) => (asked && following.includes(window) ? window.keptFollowing(asked.then((answer) => answer[window.id] ?? [])) : window.joinedFirst())),
    );
    if (this.letGo === letGo) this.letGo = null;
    return answered.some(Boolean);
  }
}

// The windows of one page, by the page's way to its server: every pane of a page calls through the same api, so the
// windows made with one api are one page's, asked for together.
const PAGES = new WeakMap<CddApi, PageWindows>();

// One window's way to the others: it joins its project's windows on the cdd server (harness/windows *Windows*), says
// what a person selected in it, and follows what the hub answers it should, which the hub decides from how each window
// is synchronized: as the parent, a child or off. What a window does while it follows another is never
// said back to the others, so two windows never answer each other for ever.
export class WindowSync {
  readonly windows: WindowsClientGenerated;
  // The window's id: the one it was opened with or its tab kept, else the one the hub gives it as it first joins.
  private given: string;
  private asking: Promise<string> | null = null;
  private version = 0;
  private following = 0;
  private failedFollows = 0;
  // The page's one ask for all its windows, which this window joins as it starts.
  private readonly pageWindows: PageWindows;
  // Whether this window's start owes a join before it follows.
  private joinOwed = false;
  private last: WindowsData | null = null;
  // How many of the hub's answers this window has drawn, so an answer can tell whether another arrived while it was asked.
  private answersDrawn = 0;
  private hasJoined = false;
  private isAnswering = true;
  private readonly listeners = new Set<() => void>();
  private readonly followers = { selection: [] as Follower<SyncedSelection>[], opened: [] as Follower<SyncedOpened>[] };

  constructor(
    api: CddApi,
    readonly kind: string,
    readonly title: string,
    private readonly failed: (reason: string) => void,
    id: string = sessionStorage.getItem(idKeyOf(kind)) ?? '',
    page: PageShown = DOCUMENT_SHOWN,
  ) {
    let pageWindows = PAGES.get(api);
    if (!pageWindows) PAGES.set(api, (pageWindows = new PageWindows(api, page)));
    this.pageWindows = pageWindows;
    this.windows = pageWindows.client;
    this.given = id;
    if (id) PAGE_WINDOWS.add(id);
  }

  // The window's id; empty until the hub gave it one, when its tab kept none.
  get id(): string {
    return this.given;
  }

  // The sync a press turns this window to, as the hub last answered; null until the hub lists it.
  get nextSync(): WindowSyncChoice | null {
    const listed = this.last?.windows.find((open) => open.window === this.id);
    return listed ? (listed.next_sync as WindowSyncChoice) : null;
  }

  // The hub as it last answered: the windows open, each with its sync.
  get state(): WindowsData | null {
    return this.last;
  }

  // How this window is synchronized, as the hub last answered; null until the hub lists it.
  get sync(): WindowSyncChoice | null {
    return this.syncOf(this.id);
  }

  // Whether the hub answered the last ask: while it does not, as while the cdd server restarts, the window shows how it
  // was synchronized last and offers no change.
  get isReachable(): boolean {
    return this.isAnswering;
  }

  // Whether a person turned this window off, so it neither drives nor follows: a Content Viewer or Node Editor off keeps
  // what it shows.
  get isOff(): boolean {
    return this.sync === 'off';
  }

  // Whether the pane or window called window drives the others, such as the Content Viewer beside it in this page:
  // while it is the parent. Until the hub lists it, it drives, as the first window to join is the parent.
  drives(window: string): boolean {
    const sync = this.syncOf(window);
    return sync === null || sync === 'parent';
  }

  // A view subscribes here to draw the hub's state whenever it answers again; the answer unsubscribes.
  onChanged(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  // Joins the project's windows and follows them, through the page's one ask, until the answer is called, which leaves
  // them. Each start joins first, to read which windows are open and how each is synchronized now. A join that fails,
  // as while the cdd server restarts, is made again at the next ask, so the window still joins once the server answers.
  // A stop and a start again before the first join answered leave the window asked for once. A hidden page asks nothing
  // on its timer; shown again, it asks at once (ReadInTurn).
  start(): () => void {
    this.joinOwed = true;
    const stopAsking = this.pageWindows.joined(this);
    const leave = () => void this.left();
    window.addEventListener('pagehide', leave);
    return () => {
      window.removeEventListener('pagehide', leave);
      stopAsking();
      leave();
    };
  }

  // Whether the page's next ask joins this window, rather than asking what it follows: once a start, and until a join answered.
  get joinsFirst(): boolean {
    return this.joinOwed || !this.hasJoined;
  }

  // The version this window followed to, which the page's ask asks on from.
  get followedTo(): number {
    return this.version;
  }

  // The join the page's ask makes for this window, counted as keepFollowing counts. Answers whether it was answered.
  joinedFirst(): Promise<boolean> {
    const what = this.joinOwed ? 'Joining the other windows' : 'Following the other windows';
    this.joinOwed = false;
    return this.keepFollowing(what, () => this.rejoin());
  }

  // Follows what the page's ask was answered for this window, counted as keepFollowing counts. Answers whether it was answered.
  keptFollowing(asked: Promise<WindowMessageData[]>): Promise<boolean> {
    return this.keepFollowing('Following the other windows', () => this.followed(asked));
  }

  // Leaves the other windows, as a pane turned off or a page closed does. A leave the hub does not answer, as while the
  // cdd server restarts, is told to nobody: the window is going, and the hub closes a window that stops asking by
  // itself (WINDOW_CLOSED_AFTER_SECONDS), where a server started again holds no window at all.
  private async left(): Promise<void> {
    if (!this.id) return;
    try {
      await this.windows.leave(this.id);
    } catch {
      return;
    }
  }

  // A person selected nodes or files in this window.
  selected(selection: SyncedSelection): void {
    this.say('selection', selection);
  }

  onSelection(follower: Follower<SyncedSelection>): () => void {
    return this.add(this.followers.selection, follower);
  }

  // A person opened and closed nodes in this window; a window that is off says nothing, since no window follows it.
  opened(opened: string[], closed: string[]): void {
    if (this.isOff || (!opened.length && !closed.length)) return;
    this.say('opened', { opened, closed } satisfies SyncedOpened);
  }

  onOpened(follower: Follower<SyncedOpened>): () => void {
    return this.add(this.followers.opened, follower);
  }

  // Synchronizes this window as the parent, which makes the parent before it a child, as a child or off.
  async chooseSync(sync: WindowSyncChoice): Promise<void> {
    await this.attempt(`Making this window ${sync === 'off' ? 'stop synchronizing' : `the ${sync}`}`, () => this.answered(this.withId((id) => this.windows.chooseSync(id, sync))));
  }

  // Reads what to follow now, rather than at the next second: a spec, or a window coming back into view. Asking tells
  // the hub this window is still open; the window joins again, to read which others are open and how each is
  // synchronized, only when the hub says they changed since it joined, or that it holds no such window, as after the cdd
  // server started again, in the message it marks as telling so (WindowMessage.tells_windows_changed). A join on every
  // ask drew the window again every second and never moved the version it asked from (the person, 2026-12-17: "why does
  // KG keep refreshing"; card ad6c6621f2ec).
  // A started window asks through its page's ask in turn, so it never asks beside it from the same version.
  async followNow(): Promise<void> {
    await this.pageWindows.askedNow(this);
  }

  // Follows now through an ask of its own, for a window that is not started, so no page's ask runs beside it.
  // Answers whether the hub answered.
  followedAlone(): Promise<boolean> {
    if (!this.hasJoined) return this.rejoin().then(() => true);
    return this.followed(this.pageWindows.since([this]).then((answer) => answer[this.id] ?? [])).then(() => true);
  }

  // Follows what the hub answered this window, and joins again when it says the windows changed. A failed ask, as
  // while the cdd server restarts, shows the window cannot reach the others; an answer shows it can again.
  private async followed(asked: Promise<WindowMessageData[]>): Promise<void> {
    let messages: WindowMessageData[];
    try {
      messages = await asked;
      this.answering(true);
    } catch (cause) {
      this.answering(false);
      throw cause;
    }
    let isListChanged = false;
    for (const message of messages) {
      if (message.tells_windows_changed) isListChanged = true;
      else await this.follow(message);
    }
    if (isListChanged) await this.rejoin();
  }

  // Each join answers the version the window follows from, so it follows only what is said after it joined. A join
  // again asks on from the version that join answered, never the one it followed to: what the hub held then was read
  // with the notice that sent it to join, and a cdd server started again numbers from none, so a version the window
  // kept is a number of the old server, which the new one may have passed with what it held from before the window
  // joined again (from the review of card ad6c6621f2ec).
  private async rejoin(): Promise<void> {
    const joined = await this.answered(this.withId((id) => this.windows.join(id, this.kind, this.title)));
    if (!joined) return;
    this.version = joined.version;
    this.hasJoined = true;
  }

  // Works with the id this window joins by: the one it holds, at once, else one the hub makes for its kind, which the tab keeps across a
  // reload so the hub does not count the window twice. An ask that fails is made again at the next join.
  private withId<Result>(work: (id: string) => Promise<Result>): Promise<Result> {
    return this.given ? work(this.given) : this.idOf().then(work);
  }

  private idOf(): Promise<string> {
    if (this.given) return Promise.resolve(this.given);
    this.asking ??= this.windows
      .newWindowId(this.kind)
      .then((made) => {
        if (!made) throw new Error(`the hub gave the ${this.kind} window no id`);
        this.given = made;
        PAGE_WINDOWS.add(made);
        sessionStorage.setItem(idKeyOf(this.kind), made);
        return made;
      })
      .finally(() => {
        this.asking = null;
      });
    return this.asking;
  }

  private syncOf(window: string): WindowSyncChoice | null {
    const listed = this.last?.windows.find((open) => open.window === window);
    return listed ? (listed.sync as WindowSyncChoice) : null;
  }

  // Draws the hub's answer, unless another answer of a newer version arrived while it was asked: asks overtake each
  // other on the way, and the older answer would draw the window as it was before, as the Parent mark flipping back. An
  // older version asked after the last answer arrived is drawn, since a cdd server started again numbers from none.
  private async answered(asked: Promise<WindowsClientGenerated | null>): Promise<WindowsData | null> {
    const drawnWhenAsked = this.answersDrawn;
    let answer: WindowsClientGenerated | null;
    try {
      answer = await asked;
    } catch (cause) {
      this.answering(false);
      throw cause;
    }
    if (!answer) return null;
    const answered = answer.toJSON();
    if (this.last && drawnWhenAsked !== this.answersDrawn && answered.version < this.last.version) {
      this.answering(true);
      return this.last;
    }
    this.isAnswering = true;
    this.last = answered;
    this.answersDrawn += 1;
    this.changed();
    return this.last;
  }

  private answering(isAnswering: boolean): void {
    if (this.isAnswering === isAnswering) return;
    this.isAnswering = isAnswering;
    this.changed();
  }

  private changed(): void {
    for (const listener of this.listeners) listener();
  }

  private say(topic: string, payload: unknown): void {
    if (this.following > 0) return;
    void this.attempt(`Telling the other windows of a ${topic}`, () => this.withId((id) => this.windows.publish(id, topic, JSON.stringify(payload))));
  }

  // Hands message to each follower. A follower's own failure is this window's, said at once, and never the hub's: the
  // page goes on asking every second for its other windows.
  private async follow(message: WindowMessageData): Promise<void> {
    this.version = Math.max(this.version, message.version);
    if (message.topic !== 'selection' && message.topic !== 'opened') return;
    const payload = JSON.parse(message.payload || '{}');
    const followers: Follower<never>[] = this.followers[message.topic];
    this.following += 1;
    try {
      for (const follower of followers) await this.attempt(`Following a ${message.topic} from ${message.window}`, async () => follower(payload as never, message.window));
    } finally {
      this.following -= 1;
    }
  }

  private add<Payload>(followers: Follower<Payload>[], follower: Follower<Payload>): () => void {
    followers.push(follower);
    return () => {
      followers.splice(followers.indexOf(follower), 1);
    };
  }

  // An ask the page makes for the window, a second after the last answered: one that fails is made again after a longer
  // wait each time, and shows only once asks have failed FAILED_FOLLOWS_SHOWN times in a row, with the last one's reason,
  // so a restart passes unseen. Answers whether it was answered.
  private async keepFollowing(what: string, work: () => Promise<unknown>): Promise<boolean> {
    try {
      await work();
      this.failedFollows = 0;
      return true;
    } catch (cause) {
      this.failedFollows += 1;
      if (this.failedFollows === FAILED_FOLLOWS_SHOWN) this.failed(`${what} failed ${FAILED_FOLLOWS_SHOWN} times in a row: ${reasonOf(cause)}`);
      return false;
    }
  }

  // Something a person did, such as turning synchronization on: a failure shows at once.
  private async attempt(what: string, work: () => Promise<unknown>): Promise<void> {
    try {
      await work();
    } catch (cause) {
      this.failed(`${what} failed: ${reasonOf(cause)}`);
    }
  }
}

function reasonOf(cause: unknown): string {
  return cause instanceof Error ? cause.message : String(cause);
}

const idKeyOf = (kind: string): string => `cdd-window-id:${kind}`;

// The ids of the windows this page holds, its panes, whose panes show one selection already.
const PAGE_WINDOWS = new Set<string>();

// Whether window is a pane of this page, whose panes show one selection already.
export function isPaneOfThisPage(window: string): boolean {
  return PAGE_WINDOWS.has(window);
}
