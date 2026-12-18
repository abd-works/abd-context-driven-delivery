// The root a page shows whole, such as the Story UI's story map, the same for every practice's page that shows one: the
// root its practice's generated client last answered, with every edit made on the page that no answer holds yet drawn
// on it at once by the page's one sending (DrawnEdits), each edit sent through graph.batch with the edits its node's
// kind's generated {Kind}Edits make, and drawn where the graph's answer names the node it made or changed. A read of
// the root begun before an edit and answered after it is dropped, not drawn over the edit's answer. It holds the
// generated client and composes it, never extends it (cdd_architecture adapter-is-generated). A practice sub-types it
// once, in its web package, with what only its root has: how its generated client is made, how an entry and a new path
// are drawn on its data, and the edits of its own kinds (logic-is-sub-typed-once). Beside it, EnteredEdits lends the
// root's sending to the node views drawn on it. Written by the CDD installer into the language adapters from
// harness/installation/templates/typescript/harness/graph/root-shown-whole.ts: change the template, not this.
import type { BatchEdit, CddApi } from '../../cdd-shared';
import { GraphClientGenerated, type BatchAnsweredData } from './graph';
import { ChangesMadeHere } from './graph-changes-followed';
import { DRAWS_NOTHING, DrawnEdits, NodeNotAdded, NodePlaces, type Drawing, type EditSending, type ReadStarted, type Saving } from './drawn-edits';
import type { NodeEdited, NodeEntered, NodeEntry, NodeReference } from './node-view';

// An edit drawn on the root's data at once: saved names each path where the graph names its node now.
export type ShownOn<Data> = (root: Data, saved: (path: string) => string) => Data;

// A save of an edit of the root: what it answered, none when it was refused.
export type RootSave = () => Promise<object | null>;

// The root's generated client, as the root shown needs it: whether it read its root yet, the change log's position it
// was read at, its data, and a read of it again through its own tool.
export interface RootClient<Data> {
  readonly isRead: boolean;
  readonly position: number;
  toJSON(): Data;
  show(): Promise<{ toJSON(): Data } | null>;
}

// An edit the server refused: its drawing is taken back and the page says why it was not saved.
export class NotSaved extends Error {}

// A move the graph refused in its answer to graph.batch, which no refused call told the page of: thrown past the shared
// sending, which takes its drawing back, so the page shows why with Retry, which moves the node again.
export class MoveRefused extends Error {}

// A node kind's generated edits, made for the node a tool names by its file and path.
export type EditsOf<Edits> = new (file: string, readPath: string) => Edits;

// One batch of a move: the edit a node's own tools move it with, given how each node it names is named by its tools now
// (RootShownWhole.moved).
export type Moving = (named: (node: NodeReference) => NodeReference) => BatchEdit;

// An api that says why the server refused its last call, as a page's api does.
type Refusing = { readonly refusal?: string | null };

export abstract class RootShownWhole<Data, Client extends RootClient<Data>> {
  // The generated client of the root, holding the root as last answered: made again from each answer the page takes on,
  // so a read dropped as older than an edit's answer never shows through it.
  #client: Client;
  readonly #listeners = new Set<() => void>();
  // The positions of the change log the page's own edits wrote, so the graph's following reads the root again for no
  // edit the page drew at once itself.
  readonly madeHere = new ChangesMadeHere();
  // The root as last answered, which the views draw while no edit is drawn on it; none before the root is read.
  private answered: Data | null;
  // The shared sending every node view draws and says its edits with, made on the first edit, and the root it draws.
  private drawn: DrawnEdits<Data> | null = null;
  private drawnRoot: Data | null = null;

  constructor(
    readonly api: CddApi,
    state: Data | null,
    readonly file: string,
  ) {
    this.#client = this.clientOf(state);
    this.answered = state;
  }

  // The root's generated client holding state, of this root's file.
  protected abstract clientOf(state: Data | null): Client;

  // A generated client of the root's file not read yet, to read it through.
  protected abstract unread(): Client;

  // What the person entered on the node at path, drawn on the root's data.
  protected abstract entryShown(path: string, entry: NodeEntry): ShownOn<Data>;

  // Every node of the root named at the path the graph names it by now, as a rename or a move to another parent leaves
  // a node and every node under it.
  protected abstract namedNow(root: Data, saved: (path: string) => string): Data;

  // The session and the practice the root was read at, as the base's reading of a page's root joins the graph's
  // following by them (RootShown).
  abstract get session(): string;
  abstract get practice(): string;

  // Whether an edit's save on the node at path is still running, wherever the graph names the node now.
  isSaving(path: string): boolean {
    return this.drawn?.isSaving(path) ?? false;
  }

  // Whether any edit made on the page is still waiting to save or saving.
  get isSavingAny(): boolean {
    return this.drawn?.isSavingAny ?? false;
  }

  // What the page says of the edits sent: nothing before the first, Saving while one is unanswered, Saved once every
  // one is, or why the last was not saved.
  get saving(): Saving {
    return this.drawn?.saving ?? { state: 'idle' };
  }

  // An edit of the root as a whole, such as a format chosen, through the shared sending: shown made at once, kept shown
  // while save waits for the edits made before it and runs, and drawn as nothing once save answers, since the root it
  // answers holds the edit. A refused save answers null: its drawing is taken back and the page says why.
  async edited(path: string, shown: ShownOn<Data>, save: RootSave): Promise<this | null> {
    return this.sentAfterTheOthers(path, shown, () => this.refusedUnless(save), () => DRAWS_NOTHING);
  }

  // What the person entered on the node at path, drawn at once while send saves it, and kept drawn once it saved, since
  // graph.batch answers no root: at the path the graph names the node by now, when the edit, a rename, gave it another.
  async entered(path: string, entry: NodeEntry, send: RootSave): Promise<this | null> {
    const drawn = this.entryShown(path, entry);
    return this.sentAfterTheOthers(path, drawn, () => this.refusedUnless(send), () => (root, saved) => drawn(this.namedNow(root, saved), saved));
  }

  // An edit of node made with its kind's generated edits, naming the node where the graph names it now, sent through
  // graph.batch: the root once the graph made it, or NotSaved naming why it did not. An edit that gave the node another
  // path, as a rename does, names it there from then on (placedAfter), so the next edit follows it.
  async saved<Edits>(edits: EditsOf<Edits>, node: NodeReference, edit: (edits: Edits) => BatchEdit): Promise<this> {
    const named = this.places.named(node);
    const sent = edit(new edits(named.file, named.read_path));
    this.placedAfter(node.read_path, sent, named.read_path, await this.batched([sent]));
    return this;
  }

  // The root as last answered, as its generated client holds it: the views read its own fields here.
  get client(): Client {
    return this.#client;
  }

  // Where the change log stood when the root was read.
  get position(): number {
    return this.#client.position;
  }

  // A view subscribes here so it draws the root again each time an answer or an edit changes what it shows.
  onChanged(listener: () => void): () => void {
    this.#listeners.add(listener);
    return () => {
      this.#listeners.delete(listener);
    };
  }

  // The root read again through its own tool and taken on; null when the read was refused.
  show(): Promise<this | null> {
    return this.taken(client => client.show());
  }

  // Where the graph names each node the page edits now, as graph.batch's answers gave it, kept by the page's sending.
  get places(): NodePlaces {
    return this.drawnEdits.places;
  }

  // A read of the root starting now, numbered by the shared sending: taken on with that number (takeOn), its answer is
  // dropped once an edit answered after it started.
  readStarting(): ReadStarted {
    return this.drawnEdits.reading();
  }

  // The root another client of the same file read, taken on here, so the views holding this one draw it. A read the
  // same as the root shown is not drawn again: drawing a large root again keeps the page too busy to follow typing.
  takeOn(read: { client: { toJSON(): Data } }, started: ReadStarted = this.readStarting()): this {
    const state = read.client.toJSON();
    if (!this.isShownAlready(JSON.stringify(state))) return this.readAt(state, started);
    this.drawnEdits.abandoned(started);
    return this;
  }

  // The root the page draws: the root last answered with every edit still saving drawn on it, the same object until an
  // answer arrives or an edit is made or answered, so a view drawing it again draws the same nodes.
  get shown(): Data {
    return this.drawnRoot ?? this.answered ?? this.#client.toJSON();
  }

  // call made on a generated client of the root's file, and the root it answered taken on; null when it was refused. A
  // root already read numbers the call as a read when it starts, so one begun before an edit and answered after it is
  // dropped (readAt), not drawn over the edit's answer.
  protected async taken(call: (client: Client) => Promise<{ toJSON(): Data } | null>): Promise<this | null> {
    if (!this.#client.isRead) {
      const first = await call(this.unread());
      return first ? this.tookOn(first.toJSON()) : null;
    }
    const started = this.readStarting();
    const answered = await call(this.unread()).catch((failure: unknown) => {
      this.drawnEdits.abandoned(started);
      throw failure;
    });
    if (!answered) {
      this.drawnEdits.abandoned(started);
      return null;
    }
    return this.readAt(answered.toJSON(), started);
  }

  // send run once the edits made before it have answered, as the shared sending sends the root's edits in order, shown
  // drawn at once on the node at path and, once send answers, what answered draws from its answer; a refusal takes the
  // drawing back and answers null.
  protected async sentAfterTheOthers<T>(path: string, shown: ShownOn<Data>, send: () => Promise<T>, answered: (answer: T) => ShownOn<Data>): Promise<this | null> {
    const saved = (each: string) => this.places.pathNow(each);
    try {
      await this.drawnEdits.savingOn(path, () => this.drawnEdits.sent(root => shown(root, saved), send, answer => root => answered(answer)(root, saved)));
      return this;
    } catch (failure) {
      // A node whose add was refused names nothing to edit: its edit is not saved, as the sending has said why.
      if (failure instanceof NotSaved || failure instanceof NodeNotAdded) return null;
      throw failure;
    } finally {
      this.toldViews();
    }
  }

  // edits sent through graph.batch, made in order: the graph's answer, or NotSaved naming why the call was refused, else
  // the failure refused makes of why the first edit it refused was not made. A file the answer names as waiting, as one
  // changed by hand is, holds none of the edits yet: the root is read again, so the page says so.
  protected async batched(edits: BatchEdit[], refused: (why: string) => Error = why => new NotSaved(why)): Promise<BatchAnsweredData> {
    const answer = await new GraphClientGenerated(this.api).batch(edits);
    if (!answer) throw new NotSaved(this.whyRefused);
    this.madeHere.made(answer);
    const failed = answer.edits.find(each => each.failure);
    if (failed) throw refused(failed.refusal || failed.failure);
    if (answer.files_waiting.length) await this.show();
    return answer;
  }

  // A node moved, the node shown at path: drawn as shown at once, each of batches sent through graph.batch in turn once
  // the edits made before it have answered, and kept drawn once they answer. A move to another parent gives the node
  // another path, which the answer to the first batch names: the node, and every node under it, is drawn there, and every
  // edit made on it from then on names it there. A move the graph refused is thrown as MoveRefused.
  protected moved(path: string, shown: ShownOn<Data>, batches: [Moving, ...Moving[]]): Promise<this | null> {
    return this.sentAfterTheOthers(path, shown, () => this.movesSent(path, batches), () => (root, saved) => shown(this.namedNow(root, saved), saved));
  }

  // Why the server refused the last call, as the page says it.
  protected get whyRefused(): string {
    return (this.api as Refusing).refusal || 'The server refused the edit.';
  }

  private async refusedUnless(save: RootSave): Promise<object> {
    const answered = await save();
    if (!answered) throw new NotSaved(this.whyRefused);
    return answered;
  }

  // The batches of a move sent in turn: the path the node had and the one the first batch's answer gave it.
  private async movesSent(path: string, [first, ...after]: Moving[]): Promise<void> {
    const from = this.places.pathNow(path);
    const refused = (why: string) => new MoveRefused(why);
    const sent = first!(node => this.places.named(node));
    this.placedAfter(path, sent, from, await this.batched([sent], refused));
    for (const each of after) await this.batched([each(node => this.places.named(node))], refused);
  }

  // The node shown at path where answer to edit, sent naming it at named, put it: named there from now on, with every
  // node under it, when edit was made on that node, and not when it was made on another, whose answer names that one.
  private placedAfter(path: string, edit: BatchEdit, named: string, answer: BatchAnsweredData): { from: string; to: string } | null {
    if (edit.arguments.read_path !== named) return null;
    return this.places.answered(path, answer);
  }

  // The shared sending, made on the first edit over the root shown then, sending the edits in order: an edit made while
  // others still save goes to the server once they have answered, so one made on a node still being added goes out
  // under the path the add's answer gave it.
  private get drawnEdits(): DrawnEdits<Data> {
    this.drawn ??= new DrawnEdits<Data>(this.#client.toJSON(), shown => this.drawnOn(shown), read => read, 'in order');
    return this.drawn;
  }

  private drawnOn(shown: Data): void {
    this.drawnRoot = shown;
    this.toldViews();
  }

  private holding(state: Data): void {
    this.#client = this.clientOf(state);
    this.answered = state;
  }

  private toldViews(): void {
    for (const listener of this.#listeners) listener();
  }

  // A root answered, taken on: the edits no answer holds yet are drawn on it, and the views told once.
  private tookOn(state: Data): this {
    if (this.drawn) return this.readAt(state, this.drawn.reading());
    this.holding(state);
    this.toldViews();
    return this;
  }

  // A read taken on: the client holds it unless the shared sending drops it as older than the read shown.
  private readAt(state: Data, started: ReadStarted): this {
    if (!this.drawnEdits.isOlderThanShown(started)) this.holding(state);
    this.drawnEdits.read(state, started);
    return this;
  }

  // Whether the root read is the one last answered and the one shown: an edit graph.batch made stays drawn on the root
  // shown, since it answers no root, so a read that does not hold it is drawn.
  private isShownAlready(read: string): boolean {
    if (read !== JSON.stringify(this.#client.toJSON())) return false;
    return this.shown === this.answered || read === JSON.stringify(this.shown);
  }
}

// Whether what a person left in a field is an edit to send: it differs from what the root holds and from what they typed
// there in an edit that was refused, which the field shows until it saves and only Retry sends again.
export const isNewEntry = (entered: string, held: string, refused: string | undefined): boolean => entered !== held && entered !== refused;

// The page's edit, which shows a change saving and keeps a refused one for Retry.
export type PageEdit<Root> = (change: () => Promise<Root | null>) => Promise<boolean> | void;

// A node as a node view drawn on a root shown whole is given it: read already, as every node of a root the page holds
// is, and named by the root it is on and its path there, so what was entered on it is drawn on its own root.
export type NodeOnRoot<Root> = { readonly isRead: true; readonly root: Root; readonly read_path: string };

// The node view's node for node, on root.
export const onRoot = <Root>(root: Root, node: { read_path: string }): NodeOnRoot<Root> => ({ isRead: true, root, read_path: node.read_path });

// What the person entered on node, in the node view drawn on root that answered edited: drawn at once on root and saved
// through the edit its kind's generated edits make (StoryEdits, EpicEdits ...), sent through graph.batch. Every node
// view drawn on a root sends its edits this way, so each kind's view names only its entry and its edit.
export function sentOn<Edits>(edited: NodeEdited, root: AnyRoot, node: NodeReference, entry: NodeEntry, edits: EditsOf<Edits>, edit: (edits: Edits) => BatchEdit): void {
  void edited.sent(entry, () => root.saved(edits, node, edit), false);
}

// The removal of node, once the person has confirmed it, sent through its kind's generated remove.
export const removedOn = <Edits extends { remove(): BatchEdit }>(edited: NodeEdited, root: AnyRoot, node: NodeReference, edits: EditsOf<Edits>) => (): void =>
  sentOn(edited, root, node, { operation: 'remove', values: {} }, edits, (each) => each.remove());

// A name the person gave node, sent through its kind's generated rename when it is new (isNewEntry), the words of a
// refused rename included.
export const renamedOn = <Edits extends { rename(name: string): BatchEdit }>(edited: NodeEdited, root: AnyRoot, node: NodeReference & { name: string }, edits: EditsOf<Edits>) => (name: string): void => {
  if (isNewEntry(name, node.name, edited.refused('name'))) sentOn(edited, root, node, { operation: 'rename', values: { name } }, edits, (each) => each.rename(name));
};

// The root's sending, as a page lends it to the node views drawn on the root: each edit is drawn from what the person
// entered in the node's view, the entry the base node view hands its entry hook just before it sends
// (NodeViewParts.entered), and saved through the page's edit, which keeps a refused edit for its Retry.
// eslint-disable-next-line @typescript-eslint/no-explicit-any -- any root shown whole, whatever its data and client
type AnyRoot = RootShownWhole<any, any>;

export class EnteredEdits<Root extends AnyRoot> implements EditSending<Root['shown']> {
  // The entry the base node view handed over last, taken by the send that follows it at once.
  #entered: NodeEntered | null = null;

  constructor(
    private readonly root: Root,
    private readonly edit: PageEdit<Root>,
  ) {}

  get places(): NodePlaces {
    return this.root.places;
  }

  entered(entered: NodeEntered): void {
    this.#entered = entered;
  }

  // The edit the entry handed over last asks for, drawn at once on the root its node is on and saved through the page's
  // edit; a send with no entry handed over draws nothing. It answers the root the save answered, or nothing when the
  // save was refused or failed, which the page's edit has said already.
  async sent<T>(_drawing: Drawing<Root['shown']>, send: () => Promise<T>): Promise<T> {
    const entered = this.#entered;
    this.#entered = null;
    const saved = send as unknown as RootSave;
    const node = entered?.node as NodeOnRoot<Root> | undefined;
    const edited = entered && node ? () => node.root.entered(node.read_path, entered.entry, saved) : () => this.root.edited('', DRAWS_NOTHING, saved);
    let answer: Root | null = null;
    await this.edit(async () => (answer = (await edited()) as Root | null));
    return answer as T;
  }
}
