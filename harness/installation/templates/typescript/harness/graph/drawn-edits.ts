// The base every view that edits a node of the knowledge graph sends its edits through, kept beside the graph's client
// (graph.ts), as the base node is: drawn at once, sent, then drawn as the graph answered it, with Saving, Saved and why an
// edit was not saved. A page sends every edit once (PageSending), whichever of its panes makes it, and each pane showing
// nodes joins that sending with its own drawing (DrawnEdits), so an edit made in one pane is drawn at once in every pane
// of the page. A page's own view, such as the Knowledge Graph's trees or the Story UI's map, sets what an edit draws and
// what its answer says; a generated node view sets neither, draws nothing and still says Saving and Saved
// (useEditSending, in node-edits-views.tsx).

import type { BatchAnsweredData } from './graph';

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

// One edit drawn on one pane: kept there as the graph answered it, or taken back.
export interface DrawnEdit<Shown> {
  answered(drawing: Drawing<Shown>): void;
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
  #readThrough = new Map<EditDrawer<Shown>, number>();
  // The path each edit still saving was made on, once for each such edit (savingOn).
  #savingAt: string[] = [];
  // The edits sent so far, one after another, when they are sent in order: the next is sent once this settles.
  #sending: Promise<unknown> = Promise.resolve();

  // order says when each edit is sent.
  constructor(private readonly order: EditOrder = 'at once') {}

  // pane draws every edit the page sends from now on, until the call answered is made, as a pane taken off the page does.
  join(pane: EditDrawer<Shown>): () => void {
    this.#panes.add(pane);
    this.#readThrough.set(pane, 0);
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
    if (this.#readThrough.size) this.places.letGoThrough(Math.min(...this.#readThrough.values()));
  }

  // A sending of the page whose edits say is told Saving, Saved and why one failed of: a pane's, or a node view's.
  saidBy(say: (saving: Saving) => void): SaidSending<Shown> {
    return new SaidSending(this, say);
  }

  // drawing drawn at once on every pane joined, and send sent; once it answers, answered(answer) drawn on each in its
  // place, when given; when it fails, taken back from each and the failure thrown.
  async drawnAndSent<T>(drawing: Drawing<Shown>, send: () => Promise<T>, answered?: (answer: T) => Drawing<Shown>): Promise<T> {
    const edits = [...this.#panes].map((pane) => pane.drawn(drawing));
    try {
      const answer = await this.#inTurn(send);
      const drawn = answered ? answered(answer) : drawing;
      for (const edit of edits) edit.answered(drawn);
      return answer;
    } catch (failure) {
      for (const edit of edits) edit.takenBack();
      throw failure;
    }
  }

  // send sent now, or, in order, once every edit sent before it has answered.
  #inTurn<T>(send: () => Promise<T>): Promise<T> {
    if (this.order === 'at once') return send();
    const sent = this.#sending.then(send);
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
    const answering = this.page.drawnAndSent(drawing, send, answered);
    this.say(this.#saving);
    try {
      const answer = await answering;
      this.#unanswered -= 1;
      const note = said?.(answer);
      if (note) this.#notes.push(note);
      // A failure stays said until the next edit is sent, so an edit answering after it never hides it.
      this.#said(this.#hasFailed() || this.#unanswered > 0 ? this.#saving : this.#saved());
      return answer;
    } catch (failure) {
      this.#unanswered -= 1;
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

  // shown is told what to show and what the pane says of the edits it sent, each time either changes; carried says what a
  // read keeps of the drawings on it; page is the sending of the page the view is on, which it joins, a page of its own
  // when it is the page's only view.
  constructor(
    read: Shown,
    private readonly shown: (shown: Shown, saving: Saving) => void,
    private readonly carried: CarriedOnRead<Shown> = (each) => each,
    private readonly page: PageSending<Shown> = new PageSending<Shown>(),
  ) {
    this.#read = read;
    this.#said = page.saidBy(() => this.#show());
    page.join(this);
  }

  // The view joins its page's sending again, as a pane drawn again after it was taken off the page does; the call
  // answered takes it off.
  joined(): () => void {
    return this.page.join(this);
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
    return started;
  }

  // How many edits are drawn over what the reads show: those not answered yet, and those answered that a read still
  // out started before.
  get editsDrawn(): number {
    return this.#drawn.length;
  }

  // The trees the read started answered: the edits answered since it started are drawn on it, and those still
  // unanswered over it. A read that started before the one shown now is dropped.
  read(read: Shown, started: ReadStarted): void {
    if (started.number < this.#readShown) return this.abandoned(started);
    this.#readsOut.delete(started.number);
    this.#readShown = started.number;
    // A read holding every edit names every node where the graph does, so the page lets go the places given before it
    // started once every other pane has read them too; while an edit is drawn on it, one unanswered or answered after the
    // read started, they stay.
    const holdsEveryEdit = this.#drawn.every((each) => each.answeredAt !== null && each.answeredAt <= started.answersBefore);
    this.#read = this.carried(this.#answeredSince(read, started), this.#drawnOnRead());
    this.#letGo();
    if (holdsEveryEdit) this.page.read(this, started.placesGiven);
    this.#show();
  }

  // The trees last read, changed, as a branch read into them is; the edits answered since it started are drawn on it
  // again, since its entries are older than their answers (card 38c7226e5cc5), and the drawings still unanswered stay
  // drawn over it. A branch read is numbered as a whole read is: one that started before the read shown now is dropped,
  // since its children are older than those trees and would take away a node an answered edit added (card bb0bf9742c04).
  readInto(change: Drawing<Shown>, started: ReadStarted): void {
    if (started.number < this.#readShown) return this.abandoned(started);
    this.#readsOut.delete(started.number);
    this.#read = this.#answeredSince(change(this.#read), started);
    this.#letGo();
    this.#show();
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
    this.shown(this.#drawnOnRead(), this.#said.saving);
  }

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
// once the add answers; an add refused leaves nothing to name, and says why.
export class NodePlaces {
  // The node each path the page shows a node at stands for now, null for an add refused.
  #now = new Map<string, NamedNode | null>();
  #notAddedBecause = new Map<string, string>();
  // The page's own paths of the nodes it added, each named by the place its add made.
  #madeAt = new Set<string>();
  // How many places had been given when each path kept was given its place, in the order given, so the places let go
  // are taken from the front and the rest are never asked (letGoThrough).
  #givenAt = new Map<string, number>();
  #given = 0;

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
    const now = this.#now.get(node.read_path);
    if (now === null) throw new NodeNotAdded(this.#notAddedBecause.get(node.read_path) ?? '');
    if (now) return now;
    return { file: node.file, read_path: this.pathNow(node.read_path) };
  }

  // The path the node the page shows at path is named by now: the one an answer gave it or the nearest node above it,
  // asked of each path above it in turn, nearest first, so a page that made many edits asks only as many places as the
  // node is deep, never every place kept.
  pathNow(path: string): string {
    for (let above = path; above; above = above.slice(0, Math.max(above.lastIndexOf('/'), 0))) {
      const now = this.#now.get(above);
      if (now) return `${now.read_path}${path.slice(above.length)}`;
    }
    return path;
  }

  // Every pane of the page read again after the given-th place was given: each shows every node placed by then where the
  // graph names it, so no place a rename or a move gave by then is kept any more. A node added keeps the place its add made at the page's own path, and an add refused stays refused, since no
  // node read has the page's own path it was shown at, and a Retry of the add's move still names it by that path. The
  // page's sending calls it once every pane joined has shown a read holding every edit (PageSending.read), since an edit
  // still drawn over a read, or a pane not read again, would name its node by a place the read does not hold.
  letGoThrough(given: number): void {
    for (const [path, at] of this.#givenAt) {
      if (at > given) return;
      this.#givenAt.delete(path);
      const now = this.#now.get(path);
      if (now && !this.#madeAt.has(path)) this.#now.delete(path);
    }
  }

  // path placed at now, kept last among the places given.
  #place(path: string, now: NamedNode | null): void {
    this.#now.set(path, now);
    this.#givenAt.delete(path);
    this.#givenAt.set(path, ++this.#given);
  }

  // The path a new node is placed by, such as the node it is added before: none when that node's add was refused.
  placedBy(path: string | undefined): string | null {
    if (path === undefined || this.#now.get(path) === null) return null;
    return this.pathNow(path);
  }

  // Whether the add of the node shown at path was refused.
  isRefused(path: string): boolean {
    return this.#now.get(path) === null;
  }

  // The node shown at path as the graph answered an edit made on it, (EditAnsweredData.changed of the first edit): named
  // there from now on, with every node under it. Answers where it was and where it is now, or null when it kept its path
  // or nothing answered.
  answered(path: string, answer: BatchAnsweredData | null): { from: string; to: string } | null {
    const changed = answer?.edits[0]?.changed?.[0]?.entry.node;
    if (!changed) return null;
    return this.movedTo(path, { file: changed.file_named_by_tools, read_path: changed.path });
  }

  // The node shown at path moved to to: named there from now on, with every node under it.
  movedTo(path: string, to: NamedNode): { from: string; to: string } | null {
    const from = this.pathNow(path);
    if (from === to.read_path) return null;
    for (const [shown, now] of this.#now) if (now) this.#now.set(shown, now.read_path === from ? to : now.read_path.startsWith(`${from}/`) ? { file: now.file, read_path: `${to.read_path}${now.read_path.slice(from.length)}` } : now);
    this.#place(path, to);
    return { from, to: to.read_path };
  }

  // The node the add shown at path made, as the answer's made names it; none when the answer made none.
  made(path: string, answer: BatchAnsweredData): NamedNode | null {
    const made = answer.edits[0]?.made?.[0]?.entry.node;
    if (!made) return null;
    const node = { file: made.file_named_by_tools, read_path: made.path };
    this.#place(path, node);
    this.#madeAt.add(path);
    return node;
  }

  // The add shown at path refused, why saying why: nothing is named by that path from now on.
  notMade(path: string, why: string): void {
    this.#place(path, null);
    this.#notAddedBecause.set(path, why);
  }
}
