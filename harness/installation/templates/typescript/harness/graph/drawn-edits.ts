// The base every view that edits a node of the knowledge graph sends its edits through, kept beside the graph's client
// (graph.ts), as the base node is: drawn at once, sent, then drawn as the graph answered it, with Saving, Saved and why an
// edit was not saved. A page sends every edit once (PageSending), whichever of its panes makes it, and each pane showing
// nodes joins that sending with its own drawing (DrawnEdits), so an edit made in one pane is drawn at once in every pane
// of the page. A page's own view, such as the Knowledge Graph's trees or the Story UI's map, sets what an edit draws and
// what its answer says; a generated node view sets neither, draws nothing and still says Saving and Saved
// (useEditSending, in node-edits-views.tsx).

import type { BatchAnsweredData } from './graph';

// Where the node at path stands once the node at from, with every node under it, moved to to: path itself when it is
// neither from nor under it, and nowhere (null) when to is null, the node at from removed. Every pane and tree names a
// node by its path, so this is the one place a path follows a rename, a move or a removal.
export function pathMoved(path: string, from: string, to: string): string;
export function pathMoved(path: string, from: string, to: string | null): string | null;
export function pathMoved(path: string, from: string, to: string | null): string | null {
  if (!isAtOrUnder(path, from)) return path;
  return to === null ? null : `${to}${path.slice(from.length)}`;
}

// Whether path is the path above, or a path under it.
export function isAtOrUnder(path: string, above: string): boolean {
  return path === above || path.startsWith(`${above}/`);
}

// What an edit draws on what a view shows the moment it is sent, such as a node added, moved or removed, before the
// graph answers it; once it answers, what its answer draws is drawn on the read it is shown over, and again on each read
// that started before the answer. The Knowledge Graph draws on its trees, the Story UI on its story map.
export type Drawing<Shown> = (shown: Shown) => Shown;

// What the pane says of the edits sent: nothing before the first, Saving while one is unanswered, Saved once all are,
// with what their answers said beside it (note), such as why a node removed stays, or why the last one failed, until
// the next is sent.
export type Saving = { state: 'idle' } | { state: 'saving' } | { state: 'saved'; note?: string } | { state: 'failed'; reason: string };

// What an edit's answer says the person should know beside Saved, such as the code a remove left as it was; empty when
// it says nothing. Each practice's node views give it for their own answers, so the shared code names no practice's field.
export type AnswerSaid<T> = (answer: T) => string;

// How a view sends an edit of the graph: drawn at once, then sent, then drawn as the graph answered it.
export interface EditSending<Shown> {
  // Draws drawing on what the view shows at once and sends send. Once it answers, draws answered(answer) in its place,
  // when given, says said(answer) beside Saved, when given, and the view reads again; when send fails, takes the
  // drawing back and throws the failure.
  sent<T>(drawing: Drawing<Shown>, send: () => Promise<T>, answered?: (answer: T) => Drawing<Shown>, said?: AnswerSaid<T>): Promise<T>;
  // Where the graph names each node the page edits now, as the answers to its edits gave it: one record for the page,
  // so every pane that sends through it names a node's next edit at the path the last answer gave, whichever pane made it.
  readonly places: NodePlaces;
}

// The same drawing, for an edit that draws nothing, such as one made where no tree shows, or one whose answer is the
// whole map holding the edit, as every Story UI edit's is: drawn again on that answer, an added node would show twice.
export const DRAWS_NOTHING = <Shown>(shown: Shown): Shown => shown;

// What a read keeps of the drawings on it: the Knowledge Graph's trees keep the first id of each node a rename gave
// another, so a renamed node the person had open stays open; a read of another view keeps nothing.
export type CarriedOnRead<Shown> = (read: Shown, drawn: Shown) => Shown;

// How long a page waits for the graph's answer to an edit, from when the edit is sent, before it says the edit is not
// saved: a call of 10 s or more is a failure, and a graph.batch waits for the graph no longer than 6 s, then answers that
// it was held (BATCH_WAITS_FOR_GRAPH in node_batch.py), so an edit still unanswered here never reached the graph's answer.
// The person's rename of a sub-epic said Saving for minutes and never answered (card d0a4d2f67de2).
export const EDIT_ANSWER_WAIT_MS = 10_000;

// An edit the cdd server did not answer within EDIT_ANSWER_WAIT_MS: no refusal, so the page shows it on its error icon
// as well as Not saved beside the edit. The server may still make it once it is free, and the page's next read shows it.
export class EditNotAnswered extends Error {
  constructor() {
    super(`The cdd server did not answer the edit within ${EDIT_ANSWER_WAIT_MS / 1000} s, so it is not saved yet: the server may still make it once it is free, so read the node again before you edit it again.`);
    this.name = 'EditNotAnswered';
  }
}

// send's answer, or EditNotAnswered once EDIT_ANSWER_WAIT_MS passed with none; an answer after that is dropped.
function answeredInTime<T>(send: () => Promise<T>): Promise<T> {
  return new Promise<T>((answer, fail) => {
    const waited = setTimeout(() => fail(new EditNotAnswered()), EDIT_ANSWER_WAIT_MS);
    send().then(
      (answered) => { clearTimeout(waited); answer(answered); },
      (failure: unknown) => { clearTimeout(waited); fail(failure); },
    );
  });
}

// When an edit is sent: at once, as the Knowledge Graph sends its edits, each answered on its own; or in order, each only
// once the one before it has answered, as the Story UI sends its edits, since an edit made on a node still being added
// goes out under the path the add's answer gives it. A failed edit does not stop the next. Either way an edit is drawn
// the moment it is made.
export type EditOrder = 'at once' | 'in order';

type Drawn<Shown> = { draw: Drawing<Shown>; answeredAt: number | null };

// A pane of a page as the page's sending draws each edit on it: at once, then as the graph answered it, or taken back
// when it failed (DrawnEdits, or a pane's own drawing of what it shows, such as the Content Viewer's chosen nodes).
export interface EditDrawer<Shown> {
  drawn(drawing: Drawing<Shown>): DrawnEdit<Shown>;
}

// One edit drawn on one pane: kept there as the graph answered it, drawing what the answer gives, or taken back. A pane
// that shows more than its drawing, such as the Content Viewer's chosen nodes, reads the answer itself (answer).
export interface DrawnEdit<Shown> {
  answered(drawing: Drawing<Shown>, answer: unknown): void;
  takenBack(): void;
}

// The one sending of the edits a page makes, whichever of its panes makes them: each edit is drawn at once on every pane
// joined, sent once, then drawn on each as the graph answered it, or taken back from each when it failed; and every pane
// names a node by the one record of where the graph names it now (places), so an edit made in one pane is drawn in the
// others showing the node and the next edit in any of them names it where it is (card 5257b958bc64, B10: each pane had a
// sending of its own, and an edit made in the Node Editor showed in the Knowledge Graph's tree only after a read). The
// pane that made an edit says Saving and Saved for it (saidBy), as the person looks where they made it. Each pane reads
// on its own, so a place is let go only once every pane joined has read it (read): one pane's read let every place go
// while another still showed the old paths, and an edit made there named a path that was gone (second judge of card
// 5257b958bc64, fault 1).
export class PageSending<Shown> {
  readonly places = new NodePlaces();
  #panes = new Set<EditDrawer<Shown>>();
  // Each pane joined, with how many places were given when the last read it shows started: every place given by then
  // it shows where the graph names it; a pane that has shown no read since it joined holds every place.
  #readThrough = new Map<EditDrawer<Shown>, number | null>();
  // The path each edit still saving was made on, once for each such edit (savingOn).
  #savingAt: string[] = [];
  // The edits sent so far, one after another, when they are sent in order: the next is sent once this settles.
  #sending: Promise<unknown> = Promise.resolve();

  // order says when each edit is sent.
  constructor(private readonly order: EditOrder = 'at once') {}

  // pane draws every edit the page sends from now on, until the call answered is made, as a pane taken off the page does;
  // it shows every place given up to readThrough where the graph names it; null while it shows no read and has none
  // out, as it then names no node and holds no place (reads).
  join(pane: EditDrawer<Shown>, readThrough: number | null = 0): () => void {
    this.#panes.add(pane);
    this.#readThrough.set(pane, readThrough);
    return () => {
      this.#panes.delete(pane);
      this.#readThrough.delete(pane);
      this.#letGoWhatEveryPaneRead();
    };
  }

  // pane shows a read that started once placesGiven places had been given, with no edit drawn over it: every place
  // given by then that every other pane joined has read too is let go, since each pane names those nodes where the
  // graph does.
  read(pane: EditDrawer<Shown>, placesGiven: number): void {
    if (!this.#readThrough.has(pane)) return;
    this.#readThrough.set(pane, Math.max(this.#readThrough.get(pane) ?? 0, placesGiven));
    this.#letGoWhatEveryPaneRead();
  }

  // pane, holding no place since it showed no read, starts a read once placesGiven places had been given: it holds every
  // place given after, as the read may name its nodes where they stood.
  reads(pane: EditDrawer<Shown>, placesGiven: number): void {
    if (this.#readThrough.get(pane) === null) this.#readThrough.set(pane, placesGiven);
  }

  // send sent, the node shown at path saving until it answers, however it answers (isSaving).
  async savingOn<T>(path: string, send: () => Promise<T>): Promise<T> {
    this.#savingAt.push(path);
    try {
      return await send();
    } finally {
      this.#savingAt.splice(this.#savingAt.indexOf(path), 1);
    }
  }

  // Whether an edit made on the node shown at path is still saving, the node named where the graph names it now, so a
  // node renamed or moved while its edit saves still shows it saving (second judge of card 5257b958bc64, fault 2: the
  // Story UI kept the paths saving itself, each by the path its edit was made at).
  isSaving(path: string): boolean {
    const now = this.places.pathNow(path);
    return this.#savingAt.some((each) => this.places.pathNow(each) === now);
  }

  // Whether any edit of the page is still saving.
  get isSavingAny(): boolean {
    return this.#savingAt.length > 0;
  }

  #letGoWhatEveryPaneRead(): void {
    if (!this.#readThrough.size) return;
    const held = [...this.#readThrough.values()].filter((readThrough): readThrough is number => readThrough !== null);
    this.places.letGoThrough(held.length ? Math.min(...held) : this.places.given);
  }

  // A sending of the page whose edits say is told Saving, Saved and why one failed of: a pane's, or a node view's.
  saidBy(say: (saving: Saving) => void): SaidSending<Shown> {
    return new SaidSending(this, say);
  }

  // drawing drawn at once on every pane joined, and send sent; once it answers, settled(answer) told first, when given,
  // as the pane that made the edit takes what it says of it, then answered(answer) drawn on each in its place, when
  // given, so each pane shows the answer and what is said of it together; when it fails, taken back from each and the
  // failure thrown.
  async drawnAndSent<T>(drawing: Drawing<Shown>, send: () => Promise<T>, answered?: (answer: T) => Drawing<Shown>, settled?: (answer: T) => void): Promise<T> {
    const edits = [...this.#panes].map((pane) => pane.drawn(drawing));
    try {
      const answer = await this.#inTurn(send);
      settled?.(answer);
      const drawn = answered ? answered(answer) : drawing;
      for (const edit of edits) edit.answered(drawn, answer);
      return answer;
    } catch (failure) {
      for (const edit of edits) edit.takenBack();
      throw failure;
    }
  }

  // send sent now, or, in order, once every edit sent before it has answered; failed with EditNotAnswered once it is
  // left unanswered for EDIT_ANSWER_WAIT_MS from when it was sent, so no pane says Saving with no end.
  #inTurn<T>(send: () => Promise<T>): Promise<T> {
    if (this.order === 'at once') return answeredInTime(send);
    const sent = this.#sending.then(() => answeredInTime(send));
    this.#sending = sent.catch(() => null);
    return sent;
  }
}

// The page's sending as one pane or node view sends through it, saying Saving while an edit it made is unanswered, Saved
// once every one is, with what their answers said beside it (AnswerSaid), or why the last failed until the next is sent.
export class SaidSending<Shown> implements EditSending<Shown> {
  #saving: Saving = { state: 'idle' };
  // What the answers of the edits sent since the pane last said Saved or why one failed said beside Saved.
  #notes: string[] = [];
  #unanswered = 0;

  constructor(
    private readonly page: PageSending<Shown>,
    private readonly say: (saving: Saving) => void,
  ) {}

  // What the pane says of the edits it sent.
  get saving(): Saving {
    return this.#saving;
  }

  get places(): NodePlaces {
    return this.page.places;
  }

  async sent<T>(drawing: Drawing<Shown>, send: () => Promise<T>, answered?: (answer: T) => Drawing<Shown>, said?: AnswerSaid<T>): Promise<T> {
    if (this.#saving.state !== 'saving') this.#notes = [];
    this.#unanswered += 1;
    // Saving is said once the edit is drawn, so a pane shows the edit and Saving together, never Saving over what it
    // showed before the edit.
    this.#saving = { state: 'saving' };
    let isSettled = false;
    // What the pane says once the edit answers is taken before the answer is drawn, so a pane drawing it shows the answer
    // and Saved together, once.
    const settled = (answer: T) => {
      isSettled = true;
      this.#unanswered -= 1;
      const note = said?.(answer);
      if (note) this.#notes.push(note);
      // A failure stays said until the next edit is sent, so an edit answering after it never hides it.
      this.#saving = this.#hasFailed() || this.#unanswered > 0 ? this.#saving : this.#saved();
    };
    const answering = this.page.drawnAndSent(drawing, send, answered, settled);
    this.say(this.#saving);
    try {
      const answer = await answering;
      this.say(this.#saving);
      return answer;
    } catch (failure) {
      if (!isSettled) this.#unanswered -= 1;
      this.#said({ state: 'failed', reason: failure instanceof Error ? failure.message : String(failure) });
      throw failure;
    }
  }

  // Saved, with what the answers said beside it, when any said something.
  #saved(): Saving {
    return this.#notes.length > 0 ? { state: 'saved', note: this.#notes.join('\n') } : { state: 'saved' };
  }

  // Whether the pane says an edit failed; read through a call, since another edit's send may have changed it meanwhile.
  #hasFailed(): boolean {
    return this.#saving.state === 'failed';
  }

  #said(saving: Saving): void {
    this.#saving = saving;
    this.say(saving);
  }
}

// What one pane reads again itself after an edit's answer: a read when the answer changed what it shows, else null.
export type ReadAfterAnswer = (answer: unknown) => Promise<unknown> | null;

// A pane that reads what it shows itself, such as the Content Viewer's chosen nodes, with each edit the page sends drawn
// on it until the graph answers, then read again when the answer changed what it shows (readAgain). The base says how
// far it shows the page's places (PageSending.read): once no edit is drawn on it and no read again is out, every place
// given by the last answer it took, whether the edits drawn since were answered or failed; a failed edit said nothing,
// so the page kept every place given while it was drawn until the next answer (judge of card 5257b958bc64, item 5).
// It joins its page as it is made at the places given by then, since it shows no node named before, and leave takes it
// off; one made with its page, as the chosen nodes are, stays joined as long as the page.
export class ReadAgainOnAnswer<Shown> implements EditDrawer<Shown> {
  #drawings: Drawing<Shown>[] = [];
  #readsOut = 0;
  #shownThrough: number;
  readonly leave: () => void;

  // changed is told each time the drawings on the pane change.
  constructor(
    private readonly page: PageSending<Shown>,
    private readonly changed: () => void,
    private readonly readAgain: ReadAfterAnswer,
  ) {
    this.#shownThrough = page.places.given;
    this.leave = page.join(this, this.#shownThrough);
  }

  // The drawings of the edits sent and not answered yet, in the order sent, which the pane draws on what it shows.
  get drawings(): readonly Drawing<Shown>[] {
    return this.#drawings;
  }

  drawn(drawing: Drawing<Shown>): DrawnEdit<Shown> {
    this.#drawings = [...this.#drawings, drawing];
    this.changed();
    const undrawn = () => {
      this.#drawings = this.#drawings.filter((each) => each !== drawing);
      this.changed();
    };
    return {
      answered: (_drawing, answer) => {
        undrawn();
        const placesGiven = this.page.places.given;
        const read = this.readAgain(answer);
        if (!read) return this.#shown(placesGiven);
        this.#readsOut += 1;
        const landed = () => {
          this.#readsOut -= 1;
          this.#shown(placesGiven);
        };
        void read.then(landed, landed);
      },
      takenBack: () => {
        undrawn();
        this.#shown(this.#shownThrough);
      },
    };
  }

  #shown(placesGiven: number): void {
    this.#shownThrough = Math.max(this.#shownThrough, placesGiven);
    if (!this.#drawings.length && !this.#readsOut) this.page.read(this, this.#shownThrough);
  }
}


// How a view draws a node moved, with every node under it: what it shows with each path at or under from named under
// to instead, as an answer that renamed or moved the node named it.
export type MovedDrawing<Shown> = (shown: Shown, from: string, to: string) => Shown;

// A place the page gave, from where the graph named a node to where it names it now, with the page's count once given
// and whether the view was off the page then.
type PlaceGiven = { from: string; to: string; given: number; isOff: boolean };

// How many places a view keeps to draw since the last read it counted: past it, as for a pane hidden through a long run
// of edits, it drops them and only a whole read counts for it once put on the page again (hasDroppedPlaces), so a pane
// off the page holds no more than this (sixth judge of card 17d7688e8ff0, fault 1).
export const PLACES_KEPT = 100;

// A read of the trees, numbered when it starts, with how many edits had answered then, each of them it shows, and how
// many places the page's record had given then (NodePlaces.given), each of them it shows where the graph names it.
export type ReadStarted = { number: number; answersBefore: number; placesGiven: number };

// What a view shows as the graph last read it, with every edit drawn on it that no read has shown yet: the Knowledge
// Graph's trees, the Node Editor's node with no tree beside it, and the Story UI's story map, so each draws an edit at
// once and says Saving and Saved the same way. The story editor drew a card moved before its save answers first (the person, 2026-12-16: "THE KG should work like story editor ALL
// changes drawn right away"). Reading the trees again after an edit took 10-18 s on this repository's graph, and for
// that long a node added or moved was not shown, so the person dropped again on places that were gone (card
// 283f5dc7c4af, GitHub #269). Each drawing gives the same trees drawn twice, so a read that shows it already is drawn
// on harmlessly. Every edit starts a read of its own, so reads answer out of order: one that started before the read
// shown now is dropped, since it would draw over the newer trees and take away a node just added or moved (card
// a3baa9fdbf12). A view joins the sending of the page it is on (PageSending), so every edit the page makes is drawn on it,
// whichever pane made it, and says Saving and Saved for the edits it sends itself.
export class DrawnEdits<Shown> implements EditSending<Shown>, EditDrawer<Shown> {
  #read: Shown;
  #drawn: Drawn<Shown>[] = [];
  #answers = 0;
  #readsStarted = 0;
  #readShown = 0;
  // The reads started and not landed yet, by number, with how many edits had answered when each started: an answered
  // edit stays drawn while one of them started before its answer, since that read lands without it.
  #readsOut = new Map<number, number>();
  readonly #said: SaidSending<Shown>;
  // How many places had been given when the last read the view counted started: it shows each of them where the graph
  // names it (PageSending.read).
  #readThrough = 0;
  // Whether a place was given that the view has not drawn, since it was off the page or had not read it when put on the
  // page: what it shows may name a node at a path the graph gave up, so only a whole read counts until one lands (third
  // judge of card 5257b958bc64, fault 1).
  #missedPlaces = false;
  // Whether the view has shown a read: until then it names no node, so it holds no place (PageSending.reads).
  #hasRead = false;
  // Each place the page gave since the last read the view counted, followed from the first time it was put on the page,
  // so the view draws on what it shows, when put on the page again, every place given while it was off or not read
  // before it went off, which the other panes may have let go by then, and on a read that started before one given while
  // it was off (fifth judge of card 17d7688e8ff0, fault 3: a pane put on the page again named nodes by paths the graph
  // gave up while it was off). Only a view that gives no drawing of a move (moved) misses places.
  readonly #placesSince: PlaceGiven[] = [];
  #hasDroppedPlaces = false;
  #isFollowing = false;
  #isOn = false;

  // shown is told what to show and what the pane says of the edits it sent, each time either changes; carried says what a
  // read keeps of the drawings on it; page is the sending of the page the view is on, which the view joins once it is put
  // on the page (joined), as a pane mounted does, and leaves when taken off, so a view made in a render that never mounts
  // draws nothing and holds no place (second judge of card 5257b958bc64, fault 4); or, for the page's only view, how
  // its page of its own sends the edits, which it joins at once.
  constructor(
    read: Shown,
    private readonly shown: (shown: Shown, saving: Saving) => void,
    private readonly carried: CarriedOnRead<Shown> = (each) => each,
    page: PageSending<Shown> | EditOrder = 'at once',
    // How the view draws a node moved, given by a view put on and taken off its page, as a pane hidden and shown is.
    private readonly moved: MovedDrawing<Shown> | null = null,
  ) {
    this.#read = read;
    this.page = page instanceof PageSending ? page : new PageSending<Shown>(page);
    // A pane shows again for what it says only when that changed since it last showed, so Saving and Saved are each
    // shown once, with the drawing they go with.
    this.#said = this.page.saidBy((saving) => {
      if (saving !== this.#savingShown) this.#show();
    });
    if (!(page instanceof PageSending)) this.page.join(this);
  }

  private readonly page: PageSending<Shown>;

  // The view joins its page's sending, as a pane put on the page does; the call answered takes it off, as a pane taken
  // off the page is. It joins where its own reads stood, where it joined at no read and held every place another pane
  // had let go with it (third judge of card 5257b958bc64, fault 1); when a place was given that it has not read, it
  // missed that edit, and only a whole read counts for it until one lands.
  // A view that draws moves draws each place it missed on what it shows and joins at the page's count, holding no place
  // it missed; one that has shown no read holds none.
  joined(): () => void {
    if (!this.moved || this.#hasDroppedPlaces) {
      this.#missedPlaces = this.#readThrough < this.places.given;
      return this.#on(this.page.join(this, this.#readThrough));
    }
    this.#follow();
    const missed = this.#placesSince.filter((place) => place.given > this.#readThrough);
    if (missed.length) this.#read = this.#movedOn(this.#read, missed);
    this.#readThrough = this.places.given;
    if (missed.length) this.#show();
    return this.#on(this.page.join(this, this.#hasRead ? this.#readThrough : null));
  }

  #on(leave: () => void): () => void {
    this.#isOn = true;
    return () => {
      this.#isOn = false;
      leave();
    };
  }

  // Follows each place the page gives from now on into placesSince, for as long as the view is kept: the follower holds
  // the view weakly, so a view no page shows any more is let go, with its following.
  #follow(): void {
    if (this.#isFollowing) return;
    this.#isFollowing = true;
    const view = new WeakRef(this);
    const { places } = this;
    const stop = places.following((from, to) => {
      const following = view.deref();
      if (!following) return stop();
      following.#placesSince.push({ from, to, given: places.given, isOff: !following.#isOn });
      if (following.#placesSince.length <= PLACES_KEPT) return;
      following.#placesSince.length = 0;
      following.#hasDroppedPlaces = true;
    });
  }

  // Whether the view dropped places it was to draw, past PLACES_KEPT, since its last whole read: what it shows may name
  // nodes by paths the graph gave up, so it is to be read whole.
  get hasDroppedPlaces(): boolean {
    return this.#hasDroppedPlaces;
  }

  #movedOn(shown: Shown, placed: PlaceGiven[]): Shown {
    return placed.reduce((drawn, place) => this.moved!(drawn, place.from, place.to), shown);
  }

  // read with every place given while the view was off after it started drawn on it.
  #placedSince(read: Shown, started: ReadStarted): Shown {
    return this.#movedOn(read, this.#placesSince.filter((place) => place.isOff && place.given > started.placesGiven));
  }

  // What the pane says of the edits it sent.
  get saving(): Saving {
    return this.#said.saving;
  }

  // Where the graph names each node the page edits now, one record for every pane of the page.
  get places(): NodePlaces {
    return this.page.places;
  }

  // send sent, the node shown at path saving until it answers (PageSending.savingOn).
  savingOn<T>(path: string, send: () => Promise<T>): Promise<T> {
    return this.page.savingOn(path, send);
  }

  // Whether an edit made on the node shown at path is still saving, wherever the graph names it now.
  isSaving(path: string): boolean {
    return this.page.isSaving(path);
  }

  // Whether any edit of the page is still saving.
  get isSavingAny(): boolean {
    return this.page.isSavingAny;
  }

  // A read of the trees starting now, given back to read with the trees it answers.
  reading(): ReadStarted {
    const started = { number: ++this.#readsStarted, answersBefore: this.#answers, placesGiven: this.places.given };
    this.#readsOut.set(started.number, started.answersBefore);
    this.page.reads(this, started.placesGiven);
    return started;
  }

  // How many edits are drawn over what the reads show: those not answered yet, and those answered that a read still
  // out started before.
  get editsDrawn(): number {
    return this.#drawn.length;
  }

  // Whether the read started is older than the read shown now, so its answer is dropped when it lands (read,
  // readInto): a view that keeps what a read answered beside the drawing, as the Story UI keeps the map's client, asks
  // here before keeping it, so one numbering of the reads decides for both.
  isOlderThanShown(started: ReadStarted): boolean {
    return started.number < this.#readShown;
  }

  // The trees the read started answered: the edits answered since it started are drawn on it, and those still
  // unanswered over it. A read that started before the one shown now is dropped.
  read(read: Shown, started: ReadStarted): void {
    if (this.isOlderThanShown(started)) return this.abandoned(started);
    this.#readsOut.delete(started.number);
    this.#readShown = started.number;
    // A read holding every edit names every node where the graph does, so the page lets go the places given before it
    // started once every other pane has read them too; while an edit is drawn on it, one unanswered or answered after the
    // read started, they stay.
    const holdsEveryEdit = this.#holdsEveryEdit(started);
    this.#read = this.carried(this.#answeredSince(this.#placedSince(read, started), started), this.#drawnOnRead());
    this.#missedPlaces = false;
    this.#hasDroppedPlaces = false;
    this.#hasRead = true;
    this.#letGo();
    if (holdsEveryEdit) this.#readThroughPlaces(started);
    this.#show();
  }

  // The trees last read, changed, as a branch read into them is; the edits answered since it started are drawn on it
  // again, since its entries are older than their answers (card 38c7226e5cc5), and the drawings still unanswered stay
  // drawn over it. A branch read is numbered as a whole read is: one that started before the read shown now is dropped,
  // since its children are older than those trees and would take away a node an answered edit added (card bb0bf9742c04).
  // It counts as a whole read does once the view has drawn every answered edit, as the Knowledge Graph's trees and the
  // File Explorer's graph list read again after an edit only by branch, and no place was let go through a whole sitting
  // (third judge of card 5257b958bc64, fault 1); a view that missed a place counts only a whole read.
  readInto(change: Drawing<Shown>, started: ReadStarted): void {
    if (this.isOlderThanShown(started)) return this.abandoned(started);
    this.#readsOut.delete(started.number);
    const holdsEveryEdit = this.#holdsEveryEdit(started);
    this.#read = this.#answeredSince(change(this.#read), started);
    this.#hasRead = true;
    this.#letGo();
    if (holdsEveryEdit && !this.#missedPlaces) this.#readThroughPlaces(started);
    this.#show();
  }

  // Whether the read started holds every edit drawn on the view: each answered before it started.
  #holdsEveryEdit(started: ReadStarted): boolean {
    return this.#drawn.every((each) => each.answeredAt !== null && each.answeredAt <= started.answersBefore);
  }

  // The view names every node placed before the read started where the graph does (PageSending.read).
  #readThroughPlaces(started: ReadStarted): void {
    this.#readThrough = Math.max(this.#readThrough, started.placesGiven);
    this.page.read(this, started.placesGiven);
    if (this.#readsOut.size) return;
    const kept = this.#placesSince.filter((place) => place.given > this.#readThrough);
    this.#placesSince.splice(0, this.#placesSince.length, ...kept);
  }

  // A read started that is over without landing: it failed, answered nothing to draw, or its view dropped it, such as a
  // read of the trees made again for a filter changed while it was out. It holds no answered edit any more, so each one
  // no read still out started before is let go, where it stayed kept for good and was drawn again on every later read
  // (card 60dfd59f4774). What shows stays as it is, since answered edits are drawn on the read shown already; a read
  // that landed is over already and changes nothing. A view calls it once each read it started ends, whatever the end.
  abandoned(started: ReadStarted): void {
    if (!this.#readsOut.delete(started.number)) return;
    this.#letGo();
  }

  // read with every edit answered since started drawn on it, in the order they were sent.
  #answeredSince(read: Shown, started: ReadStarted): Shown {
    return this.#drawn.filter((each) => each.answeredAt !== null && each.answeredAt > started.answersBefore).reduce((shown, each) => each.draw(shown), read);
  }

  // Lets go of each answered edit no read still out started before: every read to land holds it, and the read shown
  // has it drawn already. A read that started before the read shown now is dropped when it lands, so it holds none.
  #letGo(): void {
    for (const number of this.#readsOut.keys()) if (number < this.#readShown) this.#readsOut.delete(number);
    const oldest = Math.min(...this.#readsOut.values());
    this.#drawn = this.#drawn.filter((each) => each.answeredAt === null || each.answeredAt > oldest);
  }

  // Sends the edit through the page's sending, drawn on every pane of the page, and says Saving and Saved for it here.
  sent<T>(drawing: Drawing<Shown>, send: () => Promise<T>, answered?: (answer: T) => Drawing<Shown>, said?: AnswerSaid<T>): Promise<T> {
    return this.#said.sent(drawing, send, answered, said);
  }

  // drawing drawn at once on what the view shows; once the graph answers the edit, the drawing its answer gives is drawn
  // on the read shown, and on each read that started before the answer; taken back when the edit failed.
  drawn(drawing: Drawing<Shown>): DrawnEdit<Shown> {
    const drawn: Drawn<Shown> = { draw: drawing, answeredAt: null };
    this.#drawn = [...this.#drawn, drawn];
    this.#show();
    return {
      answered: (answered) => {
        drawn.draw = answered;
        drawn.answeredAt = ++this.#answers;
        // The read shown holds the edit as answered from now on, so it is not drawn again on every change of what shows,
        // however long no read comes; a read started before the answer draws it again (read).
        this.#read = answered(this.#read);
        this.#letGo();
        this.#show();
      },
      takenBack: () => {
        this.#drawn = this.#drawn.filter((each) => each !== drawn);
        this.#show();
      },
    };
  }

  #show(): void {
    this.#savingShown = this.#said.saving;
    this.shown(this.#drawnOnRead(), this.#savingShown);
  }

  // What the pane said when it last showed.
  #savingShown: Saving | null = null;

  // The read with every edit not answered yet drawn on it; those answered are drawn on the read already.
  #drawnOnRead(): Shown {
    return this.#drawn.filter((each) => each.answeredAt === null).reduce((shown, each) => each.draw(shown), this.#read);
  }
}

// A node as its tools name it: its file and its path (NodePlace, in cdd-node-kinds.tsx).
type NamedNode = { file: string; read_path: string };

// Why a node an edit names cannot be named: its add, still shown on the page, was refused, why saying why.
export class NodeNotAdded extends Error {
  constructor(readonly why: string) {
    super(`It was not added: ${why}`);
  }
}

// Where the graph names each node a page edits now: at the path graph.batch's answer gave it, when an edit made it or
// gave it another path since the page read it, as a rename, a move to another parent, or an add does, and every node
// under it at the same path under its new one; where the page read it otherwise. Every page names a node's next edit
// here (named), so an edit made while another still saves, or before the page reads the node again, names the node
// where it is, never a path that is gone (card f997629e01a8: the Story UI kept its own record of paths and the trees
// theirs). A node added is known by a path of the page's own while its add saves, and by the path its answer made it at
// once the add answers; an add refused leaves nothing to name, and says why. Each place is kept as one step from where
// a node was to where an answer put it, in the order given, so a node is named by following the steps given after each
// other from its path, asking only the paths above it at each, and the places let go are taken from the front: a page
// that made a thousand edits never asks every place kept (second judge of card 5257b958bc64, fault 3).
export class NodePlaces {
  // Each path a node was named by when an edit gave it another place, with where the answer put it (null for an add
  // refused, with why), and how many places had been given by then, in the order given.
  #places = new Map<string, Place>();
  #given = 0;
  // Those told of each node an answer moved, such as the page's refused entries, which keep what the person typed by
  // the node's place (RefusedEntries).
  #followers = new Set<(from: string, to: string) => void>();

  // follow is told, from now until the call answered is made, where the graph named each node an answer moved and
  // where it names it now, the nodes under it moving with it.
  following(follow: (from: string, to: string) => void): () => void {
    this.#followers.add(follow);
    return () => void this.#followers.delete(follow);
  }

  // How many places have been given so far: a read started now shows each of them where the graph names it.
  get given(): number {
    return this.#given;
  }

  // A node of the graph as a tree or a pane shows it, as its tools name it now (named).
  placeOf(node: { file_named_by_tools: string; path: string }): NamedNode {
    return this.named({ file: node.file_named_by_tools, read_path: node.path });
  }

  // node as its tools name it now; NodeNotAdded when its add was refused.
  named(node: NamedNode): NamedNode {
    const own = this.#places.get(node.read_path);
    if (own && own.to === null) throw new NodeNotAdded(own.why);
    return { file: own?.to?.file ?? node.file, read_path: this.pathNow(node.read_path) };
  }

  // The path the node the page shows at path is named by now: from the nearest path above it, itself first, an answer
  // gave a place, to that place, then again from there with only the places given after it, until none is left.
  pathNow(path: string): string {
    let now = path;
    for (let place = this.#placeAbove(now, 0); place; place = this.#placeAbove(now, place.given)) now = pathMoved(now, place.from, place.to.read_path);
    return now;
  }

  // The nearest path above path, itself first, given a place after since, with the place.
  #placeAbove(path: string, since: number): (Place & { from: string; to: NamedNode }) | null {
    for (let above = path; above; above = above.slice(0, Math.max(above.lastIndexOf('/'), 0))) {
      const place = this.#places.get(above);
      if (place?.to && place.given > since) return { ...place, from: above, to: place.to };
    }
    return null;
  }

  // Every pane of the page read again after the given-th place was given: each shows every node placed by then where the
  // graph names it, a node added at the path its add made and no add refused, so every place given by then is let go,
  // taken from the front, in the order given. The page's sending calls it once every pane joined has shown a read
  // holding every edit (PageSending.read), since an edit still drawn over a read, or a pane not read again, would name
  // its node by a place the read does not hold.
  letGoThrough(given: number): void {
    for (const [path, place] of this.#places) {
      if (place.given > given) return;
      this.#places.delete(path);
    }
  }

  // The path a new node is placed by, such as the node it is added before: none when that node's add was refused.
  placedBy(path: string | undefined): string | null {
    if (path === undefined || this.isRefused(path)) return null;
    return this.pathNow(path);
  }

  // Whether the add of the node shown at path was refused.
  isRefused(path: string): boolean {
    return this.#places.get(path)?.to === null;
  }

  // The node shown at path as the graph answered an edit made on it, (EditAnsweredData.changed of the first edit): named
  // there from now on, with every node under it. Answers where it was and where it is now, or null when it kept its path
  // or nothing answered.
  answered(path: string, answer: BatchAnsweredData | null): { from: string; to: string } | null {
    const changed = answer?.edits[0]?.changed?.[0]?.entry.node;
    if (!changed) return null;
    return this.movedTo(path, { file: changed.file_named_by_tools, read_path: changed.path });
  }

  // The node shown at path moved to to: named there from now on, with every node under it, both from the path the page
  // shows it at and from the one the graph named it by until now, which a node placed under it earlier is named by.
  movedTo(path: string, to: NamedNode): { from: string; to: string } | null {
    const from = this.pathNow(path);
    if (from === to.read_path) return null;
    this.#place(from, to);
    if (path !== from) this.#place(path, to);
    for (const follow of [...this.#followers]) follow(from, to.read_path);
    return { from, to: to.read_path };
  }

  // The node the add shown at path made, as the answer's made names it; none when the answer made none. Those following
  // are told it is there now, as for a node moved, so words typed on it while its add saved follow it (third judge of
  // card 5257b958bc64, fault 3).
  made(path: string, answer: BatchAnsweredData): NamedNode | null {
    const made = answer.edits[0]?.made?.[0]?.entry.node;
    if (!made) return null;
    const node = { file: made.file_named_by_tools, read_path: made.path };
    this.#place(path, node);
    if (path !== node.read_path) for (const follow of [...this.#followers]) follow(path, node.read_path);
    return node;
  }

  // The add shown at path refused, why saying why: nothing is named by that path from now on.
  notMade(path: string, why: string): void {
    this.#place(path, null, why);
  }

  // path placed at to now, kept last among the places given.
  #place(path: string, to: NamedNode | null, why = ''): void {
    this.#places.delete(path);
    this.#places.set(path, { to, why, given: ++this.#given });
  }
}

// Where an answer put the node a page named by a path: to, or null for an add refused, saying why; given says how many
// places had been given by then.
type Place = { to: NamedNode | null; why: string; given: number };
