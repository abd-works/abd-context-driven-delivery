// The root a page shows whole, such as the Story UI's story map, the same for every practice's page that shows one: the
// root its practice's generated client last answered, with every edit made on the page that no answer holds yet drawn
// on it at once by the page's one sending (DrawnEdits), each edit sent through graph.batch with the edits its node's
// kind's generated {Kind}Edits make, and drawn where the graph's answer names the node it made or changed. A read of
// the root begun before an edit and answered after it is dropped, not drawn over the edit's answer. It holds the
// generated client and composes it, never extends it (cdd_architecture adapter-is-generated). A practice sub-types it
// once, in its web package, with what only its root has: how its generated client is made, how an entry, a move and a
// new node are drawn on its data, and the add edits of its own kinds (logic-is-sub-typed-once); a node is moved among
// its siblings with the edits its kind's generated client builds (NodeKind), and a new node is named in place before it
// is added (useNodeBeingNamed). Beside it, EnteredEdits lends the root's sending to the node views drawn on it. Written by the CDD installer into the language adapters from
// harness/installation/templates/typescript/harness/graph/root-shown-whole.ts: change the template, not this.
import { createContext, useContext, useEffect, useMemo, useState } from 'react';
import type { ChildKind, NodeEdits, NodeKind } from '../../cdd-node-kinds';
import type { BatchEdit, CddApi } from '../../cdd-shared';
import { GraphClientGenerated, type BatchAnsweredData } from './graph';
import { batchKept } from './node-edits';
import { pathAfter, type ShownWhole } from './graph-changes-followed';
import { EditsMadeOnPage } from './root-reading';
import type { NodeChanged } from './tree-reading';
import { DRAWS_NOTHING, DrawnEdits, NodeNotAdded, NodePlaces, isAtOrUnder, pathMoved, type Drawing, type EditSending, type ReadStarted, type Saving } from './drawn-edits';
import type { NodeEdited, NodeEntered, NodeEntry, NodeReference, NodeViewParts } from './node-view';

// An edit drawn on the root's data at once: saved names each path where the graph names its node now.
export type ShownOn<Data> = (root: Data, saved: (path: string) => string) => Data;

// A save of an edit of the root: what it answered, none when it was refused.
export type RootSave = () => Promise<object | null>;

// The root's generated client, as the root shown needs it: whether it read its root yet, the change log's position it
// was read at, the version of its file it was read at, its data, and a read of it again through its own tool.
export interface RootClient<Data> {
  readonly isRead: boolean;
  readonly position: number;
  // The version of the root's file's content it was read at, as Python answers it ({Root}.file_version); none for a
  // root whose Python says none.
  readonly fileVersion?: string;
  toJSON(): Data;
  show(): Promise<{ toJSON(): Data } | null>;
}

// An edit the server refused: its drawing is taken back and the page says why it was not saved.
export class NotSaved extends Error {}

// A move the graph refused in its answer to graph.batch, which no refused call told the page of: thrown past the shared
// sending, which takes its drawing back, so the page says why.
export class MoveRefused extends Error {}

// A node kind's generated edits, made for the node a tool names by its file and path.
export type EditsOf<Edits> = new (file: string, readPath: string) => Edits;

// One batch of a move: the edit a node's own tools move it with, given how each node it names is named by its tools now
// (RootShownWhole.moved).
export type Moving = (named: (node: NodeReference) => NodeReference) => BatchEdit;

// An api that says why the server refused its last call, as a page's api does.
type Refusing = { readonly refusal?: string | null };

// A node of a root as the views draw it: what its tools name it by, and its type as Python sends it.
export type NodeOfType = NodeReference & { type: string };

// A node no edit moves among its siblings, as an outline's example is not: its kind's client builds no move before or
// after another.
export class NotMovable extends Error {}

// Which side of another node a node is moved to.
export type Side = 'before' | 'after';

// Where a node added goes on a root, as its add names it: under the node at parent, the root's top for null, ahead of
// the node at before, else last; and the path the page shows it at until the graph's answer names it.
export type NodeAdding = { parent: string | null; before?: string; read_path: string };

// A node an add made, as the graph's answer names it, with what its kind's own generated client read of it alone (data),
// Python's own, such as the keyword a step was given and the step it was chained under: null when its kind reads none or
// the read was refused, so the page draws it as it was added, where the answer names it.
export type MadeNode = NodeReference & { data: unknown | null };

// What Python says of a node an edit changed, as graph.batch answers it once the edit is made (its answer, the node as its
// class answers it): the path its tools name it by now and the question Delete asks of it, which names it as it is now,
// as a rename changes it.
export type NodeHeldNow = { path: string; removal_question: string };

// What an edit of a node saved answers: the node it changed as Python says it now, none when the answer names no node,
// as after a removal.
export type NodeSaved = { changed: NodeHeldNow | null };

// The node graph.batch's answer says its edit changed, as its class answers it: none when the answer is no node.
function heldNowIn(answer: BatchAnsweredData): NodeHeldNow | null {
  const node = answer.answer as { read_path?: unknown; removal_question?: unknown } | null;
  if (typeof node?.read_path !== 'string' || typeof node.removal_question !== 'string') return null;
  return { path: node.read_path, removal_question: node.removal_question };
}

// The kind of kinds a node of type is: the kind whose tools name the graph's nodes of that type, else, for a type the
// graph holds under others, as a step is held as the Given, When or Then it is, the kind whose tools are published under
// that type's name (story-map for StoryMap).
export const kindOfType = (kinds: NodeKind[], type: string): NodeKind | undefined =>
  kinds.find(kind => kind.nodeTypes.includes(type)) ?? kinds.find(kind => kind.tools === type.replace(/([a-z0-9])([A-Z])/g, '$1-$2').toLowerCase());

// The kind of child a node of parentType adds of type, as its kind declares it: the edit that adds it and the name it
// takes when the person types none; none when that kind adds no such child.
export const childOfType = (kinds: NodeKind[], parentType: string, type: string): ChildKind | undefined =>
  kindOfType(kinds, parentType)?.childKinds.find(child => child.type === type);

// The node a drag moved among siblings, whose paths stood in order before, and the node now after it, none when it went
// last; none at all when order moves no node.
export function movedInOrder(before: string[], order: string[]): { moved: string; before: string | undefined } | undefined {
  const without = (nodes: string[], node: string) => nodes.filter(each => each !== node).join('\n');
  const moved = order.find((node, index) => node !== before[index] && without(before, node) === without(order, node));
  if (moved === undefined) return undefined;
  return { moved, before: order[order.indexOf(moved) + 1] };
}

export abstract class RootShownWhole<Data, Client extends RootClient<Data>> {
  // How many nodes the page has added, numbering the path of its own each is shown at until the graph names it.
  private addedSoFar = 0;
  // The generated client of the root, holding the root as last answered: made again from each answer the page takes on,
  // so a read dropped as older than an edit's answer never shows through it.
  #client: Client;
  readonly #listeners = new Set<() => void>();
  // The root as last answered, which the views draw while no edit is drawn on it; none before the root is read.
  private answered: Data | null;
  // The shared sending every node view draws and says its edits with, made on the first edit, and the root it draws.
  private drawn: DrawnEdits<Data> | null = null;
  private drawnRoot: Data | null = null;

  constructor(
    readonly api: CddApi,
    state: Data | null,
    readonly file: string,
    // The page's own edits, made through this root or another the page shows, as the root it shows whole shares them
    // with the roots read beside it: the graph's following reads no root of the page again for an edit it drew itself.
    readonly editsMade: EditsMadeOnPage = new EditsMadeOnPage(),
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

  // The kinds of node of the root's practice, as the installer generated them from its Python node classes
  // ({PRACTICE}_NODE_KINDS): each kind's client builds the edits a node of it moves with.
  protected abstract get kinds(): NodeKind[];

  // The node at path drawn moved just before, or just after, the node at other, in other's list.
  protected abstract movedBeside(path: string, other: string, side: Side): ShownOn<Data>;

  // The node the graph holds as node says, at its path now, drawn with what the graph's answer says of it (the base's
  // RootNodes heldNow), such as the question Delete asks of it once it is renamed.
  protected abstract heldNow(node: NodeHeldNow): ShownOn<Data>;

  // The node of the root above the node at path that its kind's generated client reads alone with every node under it,
  // such as a story map's epic, which an edit made elsewhere of that node is drawn from (drawnElsewhere); none when no
  // such node holds it, as for a node at the root's top, whose place among the others no read of one node says.
  protected abstract partHolding(root: Data, path: string): NodeOfType | null;

  // The node at path drawn as part, as its own read answered it, with every node under it; taken off the root, with
  // every node under it and out of each list naming it, for null.
  protected abstract partPut(path: string, part: unknown | null): ShownOn<Data>;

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
  // graph.batch answers no root: at the path the graph names the node by now, when the edit, a rename, gave it another,
  // with what the graph's answer says of the node it changed (NodeSaved), such as the question its Delete asks now.
  async entered(path: string, entry: NodeEntry, send: RootSave): Promise<this | null> {
    const drawn = this.entryShown(path, entry);
    const answered = (answer: object): ShownOn<Data> => (root, saved) => {
      const changed = (answer as Partial<NodeSaved>).changed;
      const shown = drawn(this.namedNow(root, saved), saved);
      return changed ? this.heldNow(changed)(shown, saved) : shown;
    };
    return this.sentAfterTheOthers(path, drawn, () => this.refusedUnless(send), answered);
  }

  // An edit of node made with its kind's generated edits, naming the node where the graph names it now, sent through
  // graph.batch: the node it changed as Python says it now (NodeSaved), or NotSaved naming why it was not made. An
  // edit that gave the node another path, as a rename does, names it there from then on (placedAfter), so the next edit
  // follows it.
  async saved<Edits>(edits: EditsOf<Edits>, node: NodeReference, edit: (edits: Edits) => BatchEdit): Promise<NodeSaved> {
    return this.savedAs(node, named => edit(new edits(named.file, named.read_path)));
  }

  // An edit of node built by the edits its own kind's generated client gives it, its kind found by its type
  // (kindOfType), so a view that draws nodes of several kinds names none of their edits classes: saved as saved saves
  // it, or NotSaved when its kind builds no such edit.
  async savedOfKind(node: NodeOfType, edit: (edits: NodeEdits) => BatchEdit | undefined): Promise<NodeSaved> {
    const kind = kindOfType(this.kinds, node.type);
    return this.savedAs(node, named => {
      const built = kind && edit(kind.client(this.api, named.file, named.read_path).edits);
      if (!built) throw new NotSaved(`A ${node.type} has no such edit.`);
      return built;
    });
  }

  // The edit build makes, given the node where the graph names it now, sent through graph.batch: the node it changed as
  // Python says it now; a node an edit gave another path, as a rename does, is named there from then on (placedAfter).
  private async savedAs(node: NodeReference, build: (named: NodeReference) => BatchEdit): Promise<NodeSaved> {
    const named = this.places.named(node);
    const sent = build(named);
    const answer = await this.batched([sent]);
    this.placedAfter(node.read_path, sent, named.read_path, answer);
    return { changed: heldNowIn(answer) };
  }

  // node moved before other, in other's list, which may be under another parent: sent through graph.batch as the node's
  // own move before that node, built by its kind's generated client.
  moveBefore(node: NodeOfType, other: NodeOfType): Promise<this | null> {
    return this.moved(node.read_path, this.movedBeside(node.read_path, other.read_path, 'before'), [this.movingBeside(node, other, 'before')]);
  }

  // node dropped in a list of siblings goes before the node before names, else last: its own move after the last of
  // them, one edit. A list with no other node is moved into by its kind's move under.
  moveInto(node: NodeOfType, siblings: NodeOfType[], before?: NodeOfType): Promise<this | null> {
    const at = siblings.findIndex(each => each.read_path === node.read_path);
    if (at >= 0 && siblings[at + 1]?.read_path === before?.read_path) return Promise.resolve(this);
    if (before) return this.moveBefore(node, before);
    const last = siblings.filter(each => each.read_path !== node.read_path).at(-1);
    if (!last) return Promise.resolve(this);
    return this.moved(node.read_path, this.movedBeside(node.read_path, last.read_path, 'after'), [this.movingBeside(node, last, 'after')]);
  }

  // A drag reports the order the siblings take: the node dropped goes before the one now after it, else last.
  async reorder(siblings: NodeOfType[], order: string[]): Promise<this | null> {
    const byPath = new Map(siblings.map(node => [node.read_path, node]));
    const drag = movedInOrder(siblings.map(node => node.read_path), order);
    const moved = drag && byPath.get(drag.moved);
    if (!moved) return this;
    return this.moveInto(moved, siblings, byPath.get(drag.before ?? ''));
  }

  // The root as last answered, as its generated client holds it: the views read its own fields here.
  get client(): Client {
    return this.#client;
  }

  // Where the change log stood when the root was read.
  get position(): number {
    return this.#client.position;
  }

  // The root's file, by the version of its content the last read of the root answered, which the page's following of
  // the graph carries, so a hand edit of the file, which no node tool makes and the change log never names, has the root
  // read whole (card d0f0765cf550). An edit drawn since leaves the version as read: the graph holds what its tools
  // wrote, and tells only of a file it does not hold as it is. None before the root is read, or for one with no version.
  shownWhole(): ShownWhole {
    const version = this.#client.isRead ? this.#client.fileVersion : undefined;
    return this.file && version ? { [this.file]: version } : {};
  }

  // A view subscribes here so it draws the root again each time an answer or an edit changes what it shows.
  onChanged(listener: () => void): () => void {
    this.#listeners.add(listener);
    return () => {
      this.#listeners.delete(listener);
    };
  }

  // The edits made elsewhere, such as in another pane or by a chat, that the graph's following told, drawn on the root
  // as a read of it is, the edits the page made since drawn on it again: a node removed taken off by its path alone, and
  // for a node renamed, moved or added, the part that holds it where it was and where it is now (partHolding), each read
  // once, alone, through its kind's generated client, and put in its place; the root then stands at upTo. False,
  // drawing nothing, when no part holds a node an edit changed or a part's read was refused, so the page reads the root
  // whole; an edit of another practice is left alone.
  async drawnElsewhere(changed: readonly NodeChanged[], upTo: number): Promise<boolean> {
    const started = this.readStarting();
    const drawing = await this.elsewhereDrawn(changed.filter(each => each.practice === this.practice)).catch((failure: unknown) => {
      this.drawnEdits.abandoned(started);
      throw failure;
    });
    if (!drawing) {
      this.drawnEdits.abandoned(started);
      return false;
    }
    const kept = (path: string) => path;
    if (!this.drawnEdits.isOlderThanShown(started)) this.holding({ ...drawing(this.answered ?? this.#client.toJSON(), kept), position: upTo });
    this.drawnEdits.readInto(shown => drawing(shown, kept), started);
    return true;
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
    const answer = await this.editsMade.saved(() => new GraphClientGenerated(this.api).batch(edits));
    if (!answer) throw new NotSaved(this.whyRefused);
    batchKept(answer, (refusal, failure) => refused(refusal || failure));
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

  // A path of the page's own for a node being added, until the graph's answer names it.
  protected addingPath(): string {
    return `adding-${++this.addedSoFar}`;
  }

  // adding sent through graph.batch with the edit its parent adds it with (edit, given its parent's path and the node it
  // goes ahead of, each as the graph names it now), drawn at once by shown and, once the graph answers and the node it
  // made is read alone through its kind's generated client, by made: at the path the answer's made names, where the file
  // holds it, ahead of the node at before as the graph names it, from what Python read of it, so the next edit names it
  // there and nothing the page guessed is left drawn. A node added under a parent whose own add was refused is refused,
  // naming why.
  protected addedAs(adding: NodeAdding, shown: ShownOn<Data>, made: (node: MadeNode, before: string | undefined) => ShownOn<Data>, edit: (parent: string, before: string | undefined) => BatchEdit): Promise<this | null> {
    const answered = (node: MadeNode): ShownOn<Data> => {
      const before = this.places.placedBy(adding.before);
      return (root, saved) => made(node, before ? saved(before) : undefined)(root, saved);
    };
    return this.sentAfterTheOthers(adding.read_path, shown, () => this.addSent(adding, edit), answered);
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

  // The add of adding sent: the node the graph made, its path kept for the edits made on it meanwhile, or why it was not
  // made, which a node added under it names.
  private async addSent(adding: NodeAdding, edit: (parent: string, before: string | undefined) => BatchEdit): Promise<MadeNode> {
    return this.madeFor(adding, edit).catch((failure: unknown) => {
      this.places.notMade(adding.read_path, failure instanceof Error ? failure.message : String(failure));
      throw failure;
    });
  }

  // The node the add of adding made, under its parent as the graph names it now, with what its own read answered.
  private async madeFor(adding: NodeAdding, edit: (parent: string, before: string | undefined) => BatchEdit): Promise<MadeNode> {
    const parent = adding.parent === null ? '' : this.parentNamed(adding.parent);
    const answer = await this.batched([edit(parent, this.places.placedBy(adding.before) ?? undefined)]);
    const made = this.places.made(adding.read_path, answer);
    if (!made) throw new NotSaved('The graph answered the add with no node made.');
    return { ...made, data: await this.readAlone(made, answer.edits[0]?.made?.[0]?.entry.node.type ?? '') };
  }

  // node, of type, read alone through its kind's generated client: one call of that node, never the root or its file;
  // null when its kind reads none or the read was refused or failed, as the add itself was made.
  private async readAlone(node: NodeReference, type: string): Promise<unknown | null> {
    const client = kindOfType(this.kinds, type)?.client(this.api, node.file, node.read_path);
    const read = client?.show ? await client.show().catch(() => null) : null;
    return read ? read.toJSON() : null;
  }

  // The path the parent shown at path is named by now; refused, naming why, when its own add was refused.
  private parentNamed(path: string): string {
    try {
      return this.places.named({ file: this.file, read_path: path }).read_path;
    } catch (failure) {
      if (failure instanceof NodeNotAdded) throw new NotSaved(`Its parent was not added: ${failure.why}`);
      throw failure;
    }
  }

  // node's own move before or after other, built by its kind's generated client, each named as its tools name it when
  // the move is sent; a kind whose client builds no such move is NotMovable.
  private movingBeside(node: NodeOfType, other: NodeOfType, side: Side): Moving {
    const kind = kindOfType(this.kinds, node.type);
    const edits = (place: NodeReference) => kind?.client(this.api, place.file, place.read_path).edits;
    const move = (place: NodeReference) => (side === 'before' ? edits(place)?.moveBefore : edits(place)?.moveAfter);
    if (!move(node)) throw new NotMovable(`A ${node.type} is not moved ${side} another.`);
    return named => {
      const built = edits(named(node))!;
      return side === 'before' ? built.moveBefore!(named(other)) : built.moveAfter!(named(other));
    };
  }

  // The batches of a move sent in turn: the path the node had and the one the first batch's answer gave it.
  private async movesSent(path: string, [first, ...after]: Moving[]): Promise<void> {
    const from = this.places.pathNow(path);
    const refused = (why: string) => new MoveRefused(why);
    const sent = first!(node => this.places.named(node));
    this.placedAfter(path, sent, from, await this.batched([sent], refused));
    for (const each of after) await this.batched([each(node => this.places.named(node))], refused);
  }

  // What changed draws on the root: each node removed whose part is not read taken off, then each part read put in its
  // place; none when a part cannot be named or read.
  private async elsewhereDrawn(changed: readonly NodeChanged[]): Promise<ShownOn<Data> | null> {
    const parts = this.partsChanged(changed);
    if (!parts) return null;
    const read = await Promise.all([...parts.read].map(async ([shownAt, part]) => ({ shownAt, data: await this.readAlone(part, part.type) })));
    if (read.some(each => each.data === null)) return null;
    return (root, saved) => {
      const taken = parts.removed.reduce((drawn, path) => this.partPut(path, null)(drawn, saved), root);
      return read.reduce((drawn, { shownAt, data }) => this.partPut(shownAt, data)(drawn, saved), taken);
    };
  }

  // The parts changed holds, each by the path the root shows it at, named where the graph holds it now, the topmost of
  // them only, and the nodes it removed that no part read holds; none when a node changed has no part.
  private partsChanged(changed: readonly NodeChanged[]): { read: Map<string, NodeOfType>; removed: string[] } | null {
    const root = this.shown;
    const read = new Map<string, NodeOfType>();
    const removed: string[] = [];
    for (const [at, each] of changed.entries()) {
      // Where the root shows a path the edits before this one name, as it was before any of them.
      const shownAt = (path: string) => changed.slice(0, at).reduceRight((now, before) => (before.path_after === null ? now : pathMoved(now, before.path_after, before.path)), path);
      if (each.path_after === null) {
        removed.push(shownAt(each.path));
        continue;
      }
      for (const path of new Set([shownAt(each.path), shownAt(each.path_after)])) {
        const part = this.partHolding(root, path);
        if (!part) return null;
        read.set(part.read_path, part);
      }
    }
    const topmost = [...read.keys()].filter(path => ![...read.keys()].some(other => other !== path && isAtOrUnder(path, other)));
    const named = new Map<string, NodeOfType>();
    for (const path of topmost) {
      const now = pathAfter(changed, this.practice, path);
      if (now !== null) named.set(path, { ...read.get(path)!, read_path: now });
      else removed.push(path);
    }
    return { read: named, removed: removed.filter(path => !topmost.some(part => isAtOrUnder(path, part))) };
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
// there in an edit that was refused, which the field shows and leaving it untouched never sends again.
export const isNewEntry = (entered: string, held: string, refused: string | undefined): boolean => entered !== held && entered !== refused;

// The page's edit, which shows a change saving and keeps one refused while the server was away to repeat once it answers.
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

// What the person entered on node, drawn at once on root and saved through the edit node's own kind's generated client
// builds, its kind found by its type (savedOfKind): a view drawing nodes of several kinds, as an epic's and a story's
// description, names none of their edits classes.
export function kindSentOn(edited: NodeEdited, root: AnyRoot, node: NodeOfType, entry: NodeEntry, edit: (edits: NodeEdits) => BatchEdit | undefined): void {
  void edited.sent(entry, () => root.savedOfKind(node, edit), false);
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
// (NodeViewParts.entered), and saved through the page's edit.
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

// The root's sending a page lends every node view drawn on it, made once for the root and the page's edit, with the
// parts that hand each view's entry to it (NodeViewParts.entered), so every page draws an entry the same way.
export function useEnteredEdits<Root extends AnyRoot>(root: Root, edit: PageEdit<Root>): { sending: EnteredEdits<Root>; parts: NodeViewParts } {
  const sending = useMemo(() => new EnteredEdits(root, edit), [root, edit]);
  const parts = useMemo<NodeViewParts>(() => ({ entered: (entered) => sending.entered(entered) }), [sending]);
  return { sending, parts };
}

// The root a page holds, drawn again each time an answer or an edit changes what it shows.
export function useRootShown<Root extends AnyRoot>(root: Root): Root {
  const [, drawAgain] = useState(0);
  useEffect(() => root.onChanged(() => drawAgain((count) => count + 1)), [root]);
  return root;
}

// A new node the person is naming, shown where its add puts it with nothing sent yet: one at a time, begun by an add
// button, sent with the name typed, or dropped.
export interface Naming<NewNode> {
  begin(adding: NewNode): void;
  finish(name: string): Promise<unknown>;
  cancel(): void;
}

// A root whose page names a new node in place before adding it: how the node being named is drawn, with no name and
// nothing sent, and how it is added once named, with the name typed or the one a new node of its kind takes.
export interface NamesNewNodes<NewNode, Data> {
  beingNamed(node: NewNode): ShownOn<Data>;
  namedAdded(node: NewNode, name: string): Promise<unknown>;
}

// The naming a page lends the node views drawn on its root.
export const NamingContext = createContext<Naming<unknown> | null>(null);

export function useNaming<NewNode>(): Naming<NewNode> {
  const naming = useContext(NamingContext);
  if (!naming) throw new Error('A new node is named outside the root it is added to.');
  return naming as Naming<NewNode>;
}

// The root shown with the new node being named drawn where its add puts it, and the naming that begins,
// sends or drops it: named, it is added through the page's edit.
export function useNodeBeingNamed<NewNode, Root extends AnyRoot & NamesNewNodes<NewNode, Root['shown']>>(root: Root, edit: PageEdit<Root>): { shown: Root['shown']; naming: Naming<NewNode> } {
  const [named, setNamed] = useState<NewNode | null>(null);
  const answered = root.shown;
  const shown = useMemo(() => (named ? root.beingNamed(named)(answered, (path: string) => path) : answered), [named, answered, root]);
  const naming = useMemo<Naming<NewNode>>(() => ({
    begin: (adding) => setNamed(adding),
    finish: (name) => {
      setNamed(null);
      if (!named) return Promise.resolve(null);
      let answer: Promise<Root | null> = Promise.resolve(null);
      void edit(() => (answer = root.namedAdded(named, name) as Promise<Root | null>));
      return answer;
    },
    cancel: () => setNamed(null),
  }), [named, root, edit]);
  return { shown, naming };
}
