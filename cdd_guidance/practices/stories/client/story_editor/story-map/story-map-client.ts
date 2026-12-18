import type { BatchEdit, CddApi } from '@cdd/cdd-shared'
import { GraphClientGenerated, type BatchAnsweredData } from '@cdd/harness/graph/graph'
import { EpicEdits, type EpicData } from '@practices/stories/web/generated/model/epic'
import { IncrementEdits, type IncrementData } from '@practices/stories/web/generated/model/increment'
import { ScenarioEdits } from '@practices/stories/web/generated/model/scenario'
import { StepEdits } from '@practices/stories/web/generated/model/step'
import { StoryEdits } from '@practices/stories/web/generated/model/story'
import { StoryMapClientGenerated, type StoryMapData } from '@practices/stories/web/generated/model/story-map'
import { delivered, enteredOn, movedAfter, movedBefore, movedInOrder, movedUnder, namedNow, shownAdded, type Adding, type ShownEdit } from '@practices/stories/web/stories-on-the-map'
import { FidelitySessionOutputClientGenerated } from '@cdd/space/session/practices/fidelity-session-output'

import { ChangesMadeHere } from '@cdd/harness/graph/graph-changes-followed'
import { DRAWS_NOTHING, DrawnEdits, NodeNotAdded, NodePlaces, type ReadStarted, type Saving } from '@cdd/harness/graph/drawn-edits'
import type { NodeEntry, NodeReference } from '@cdd/harness/graph/node-view'

import { StoryMapApi } from './story-map-api'

// What an edit of the map answers: the map once its edit is made, or null when it was refused.
export type Answer = Promise<StoryMapClient | null>

// An edit the server refused: its drawing is taken back and the page says why it was not saved.
class NotSaved extends Error {}

// A move the graph refused in its answer to graph.batch, which no refused call told the page of: thrown past the shared
// sending, which takes its drawing back, so the page shows why with Retry, which moves the node again, as it shows a
// refused call of the story map's tools.
export class MoveRefused extends Error {}

// A node added whose move into place, before the node it was added ahead of, or whose giving to the increment it was
// added in, was refused: the file holds it where its add put it, where the page shows it, and placedAgain sends only
// that move or giving again, which a Retry repeats in place of the add, so the node is never added twice. Only a step,
// a continuation and an increment are added last and moved; the add of an epic, a sub-epic, a story or a scenario puts
// it in place itself (card 5257b958bc64, B7).
export class AddedButNotPlaced extends Error {
  constructor(
    reason: string,
    readonly placedAgain: () => Answer,
    movedIntoPlace: boolean,
  ) {
    super(movedIntoPlace ? `Added at the end; moving it into place failed: ${reason}` : `Added, but giving it to the increment failed: ${reason}`)
  }
}

// A node of the map's kind's generated edits, made for the node a tool names by its file and path.
type EditsOf<Edits> = new (file: string, readPath: string) => Edits

// The edits a node of the map moves before or after another with, by the kind of node the map sends it as.
type MovedBefore = { moveBefore(other: NodeReference): BatchEdit; moveAfter(other: NodeReference): BatchEdit }
const MOVED_AS: Record<string, EditsOf<MovedBefore>> = { Epic: EpicEdits, SubEpic: EpicEdits, Story: StoryEdits, Scenario: ScenarioEdits, Step: StepEdits, Increment: IncrementEdits }

// The kinds of node added last and then moved before the node they were added ahead of, by the edits they move with:
// those whose add takes no place yet (story-map.new_increment, scenario.new_step, step.new_continuation). Every other
// kind's add names the node it goes before, so it is one edit and one write.
type MovedIntoPlace = 'increment' | 'step' | 'and'
const PLACED_AS: Record<MovedIntoPlace, EditsOf<MovedBefore>> = { increment: IncrementEdits, step: StepEdits, and: StepEdits }
const isMovedIntoPlace = (kind: Adding['kind']): kind is MovedIntoPlace => kind in PLACED_AS

// A node of the map no edit moves, as an example is not: its kind has no move before another.
export class NotMovable extends Error {}

// A node of the map as the views draw it: its kind, as Python sends it, and what its tools name it by.
type NodeOnMap = NodeReference & { type: string }

// One batch of a move: the edit a node's own tools move it with, given how each node it names is named by its tools now
// (StoryMapClient.moved).
export type Moving = (named: (node: NodeReference) => NodeReference) => BatchEdit

// The story map the Story UI shows: the one the Python story model holds in its file, which every edit changes through
// that node's own tool, each sent through graph.batch with the edits its kind's generated {Kind}Edits make, drawn at
// once and kept drawn, and drawn where the graph's answer names the node it made or changed. The views read the map
// as Python sends it (shown, StoryMapData) with the plain functions of story-map-node-reading.ts and web/story_ui/lanes.ts; what only the page
// knows is here: what each edit still saving draws, the paths the graph gave nodes since the map was read, and how a
// drag the views report as a new order becomes one move before a sibling. It holds the story map's generated client and
// composes it, never extends it (cdd_architecture adapter-is-generated): the client held is the map as last answered,
// which the views read the map's own fields from.
export class StoryMapClient {
  // The generated client of the map, holding the map as last answered: made again from each answer the page takes on, so
  // a read dropped as older than an edit's answer never shows through it.
  #client: StoryMapClientGenerated
  readonly #listeners = new Set<() => void>()
  // The positions of the change log the page's own edits wrote, so the graph's following reads the map again for no
  // edit the page drew at once itself.
  readonly madeHere = new ChangesMadeHere()

  constructor(
    readonly api: CddApi,
    state: StoryMapData | null = null,
    readonly file: string = state?.file ?? '',
  ) {
    this.#client = new StoryMapClientGenerated(api, state, file)
    this.answered = state
  }

  // The map as last answered, which the views draw while no edit is drawn on it; none before the map is read.
  private answered: StoryMapData | null

  // The map last answered with each edit made on the page that no answer holds yet, drawn on it, and what the page says
  // of the edits sent: the shared sending every node view draws and says its edits with (DrawnEdits), made on the first
  // edit, so an edit shows the moment it is made and stays shown whatever the page reads meanwhile.
  private drawn: DrawnEdits<StoryMapData> | null = null
  private drawnMap: StoryMapData | null = null
  private addedSoFar = 0

  // Whether an edit's save on the node at path is still running, wherever the graph names the node now; the page's
  // sending keeps which nodes are saving (DrawnEdits.isSaving).
  isSaving(path: string): boolean {
    return this.drawn?.isSaving(path) ?? false
  }

  // Whether any edit made on the page is still waiting to save or saving.
  get isSavingAny(): boolean {
    return this.drawn?.isSavingAny ?? false
  }

  // What the page says of the edits sent: nothing before the first, Saving while one is unanswered, Saved once every
  // one is, or why the last was not saved.
  get saving(): Saving {
    return this.drawn?.saving ?? { state: 'idle' }
  }

  // An edit of the map as a whole, such as a format chosen, through the shared sending: shown made on the map the page
  // draws at once, kept shown while save waits for the edits made before it and runs, and drawn as nothing once save
  // answers, since the map it answers holds the edit. A refused save answers null: its drawing is taken back, the page
  // says why it was not saved, and the failure is shown by the page (useStoryMapEdit).
  async edited(path: string, shown: ShownEdit, save: () => Answer): Answer {
    return this.sentAfterTheOthers(path, shown, async () => {
      const answered = await save()
      if (!answered) throw new NotSaved(this.whyRefused)
      return answered
    }, () => DRAWS_NOTHING)
  }

  // What the person entered on the node at path, drawn on the map at once (enteredOn) while send saves it, and kept
  // drawn once it saved, since graph.batch answers no map: at the path the graph names the node by now, when the edit,
  // a rename, gave it another, the node moved there before the entry is drawn on it, since the entry finds its node by
  // that path. What the person typed in a refused entry is kept by the node view it was entered in (NodeEdited.refused).
  async entered(path: string, entry: NodeEntry, send: () => Answer): Answer {
    const drawn = enteredOn(path, entry)
    const sending = async () => {
      const answered = await send()
      if (!answered) throw new NotSaved(this.whyRefused)
      return answered
    }
    return this.sentAfterTheOthers(path, drawn, sending, () => (map, saved) => drawn(namedNow(map, saved), saved))
  }

  // An edit of node made with its kind's generated edits (Edits, such as StoryEdits), naming the node where the graph
  // names it now, sent through graph.batch, as every view of the knowledge graph sends a node's edits: the map once the
  // graph made it, or NotSaved naming why it did not. An edit that gave the node another path, as a rename does, names
  // it there from then on (placedAfter), so the next edit follows it.
  async saved<Edits>(edits: EditsOf<Edits>, node: NodeReference, edit: (edits: Edits) => BatchEdit): Answer {
    const named = this.places.named(node)
    const sent = edit(new edits(named.file, named.read_path))
    this.placedAfter(node.read_path, sent, named.read_path, await this.batched([sent]))
    return this
  }

  // The map as last answered, as its generated client holds it: the views read its file, formats and scope here.
  get client(): StoryMapClientGenerated {
    return this.#client
  }

  // A view subscribes here so it draws the map again each time an answer or an edit changes what it shows.
  onChanged(listener: () => void): () => void {
    this.#listeners.add(listener)
    return () => {
      this.#listeners.delete(listener)
    }
  }

  // The map read again through its own tool and taken on; null when the read was refused.
  show(): Answer {
    return this.taken(client => client.show())
  }

  // call made on a generated client of the map's file, and the map it answered taken on; null when it was refused. A
  // map already read numbers the call as a read when it starts, so one begun before an edit and answered after it is
  // dropped (readAt), not drawn over the edit's answer; a map not read yet holds no edit for it to draw over.
  private async taken(call: (client: StoryMapClientGenerated) => Promise<StoryMapClientGenerated | null>): Answer {
    if (!this.#client.isRead) {
      const first = await call(StoryMapClientGenerated.named(this.api, this.file))
      return first ? this.tookOn(first.toJSON()) : null
    }
    const started = this.readStarting()
    const answered = await call(StoryMapClientGenerated.named(this.api, this.file)).catch((failure: unknown) => {
      this.drawnEdits.abandoned(started)
      throw failure
    })
    if (!answered) {
      this.drawnEdits.abandoned(started)
      return null
    }
    return this.readAt(answered.toJSON(), started)
  }

  // The map answered held as the map last answered, without telling the views.
  private holding(state: StoryMapData): void {
    this.#client = new StoryMapClientGenerated(this.api, state, this.file)
    this.answered = state
  }

  private toldViews(): void {
    for (const listener of this.#listeners) listener()
  }

  // send run once the edits made before it have answered, as the shared sending sends the map's edits in order, shown
  // drawn at once on the node at path and, once send answers, what answered draws from its answer; a refusal takes the
  // drawing back and answers null.
  private async sentAfterTheOthers<T>(path: string, shown: ShownEdit, send: () => Promise<T>, answered: (answer: T) => ShownEdit): Answer {
    try {
      // The node is saving from the moment the edit is made, while it waits for the edits made before it too.
      await this.drawnEdits.savingOn(path, () => this.drawnEdits.sent(map => shown(map, (each: string) => this.places.pathNow(each)), send, answer => map => answered(answer)(map, (each: string) => this.places.pathNow(each))))
      return this
    } catch (failure) {
      // A node whose add was refused names nothing to edit: its edit is not saved, as the sending has said why.
      if (failure instanceof NotSaved || failure instanceof NodeNotAdded) return null
      throw failure
    } finally {
      // The node is saving no longer once its edit has answered and been drawn: the views draw it so.
      this.toldViews()
    }
  }

  // Why the server refused the last call, as the page says it.
  private get whyRefused(): string {
    return (this.api instanceof StoryMapApi && this.api.refusal) || 'The server refused the edit.'
  }

  // edits sent through graph.batch, made in order, as every view of the knowledge graph sends a node's edits: the
  // graph's answer, or NotSaved naming why the call was refused, else the failure refused makes of why the first edit
  // it refused was not made. A file the answer names as waiting, as one changed by hand is, holds none of the edits yet:
  // the map is read again, so its format's badge says so.
  private async batched(edits: BatchEdit[], refused: (why: string) => Error = why => new NotSaved(why)): Promise<BatchAnsweredData> {
    const answer = await new GraphClientGenerated(this.api).batch(edits)
    if (!answer) throw new NotSaved(this.whyRefused)
    this.madeHere.made(answer)
    const failed = answer.edits.find(each => each.failure)
    if (failed) throw refused(failed.refusal || failed.failure)
    if (answer.files_waiting.length) await this.show()
    return answer
  }

  // A node moved, the node shown at path: drawn as shown at once, each of batches sent through graph.batch in turn once
  // the edits made before it have answered, and kept drawn once they answer, since graph.batch answers no map. A move to
  // another parent gives the node another path, which the answer to the first batch names: the node, and every node
  // under it, is drawn there, and every edit made on it from then on, those waiting to be sent among them, names it
  // there; so a move last in a list, made as a move before the last node and that node's move back before it, sends
  // the second once the first answered, naming the node where the first put it. A node whose add was refused moves
  // nowhere, saying why; a move the graph refused is thrown as MoveRefused.
  private moved(path: string, shown: ShownEdit, batches: [Moving, ...Moving[]]): Answer {
    return this.sentAfterTheOthers(path, shown, () => this.movesSent(path, batches), () => (map, saved) => shown(namedNow(map, saved), saved))
  }

  // The batches of a move sent in turn: the path the node had and the one the first batch's answer gave it, when it
  // gave it another.
  private async movesSent(path: string, [first, ...after]: Moving[]): Promise<void> {
    const from = this.places.pathNow(path)
    const refused = (why: string) => new MoveRefused(why)
    const sent = first!(node => this.places.named(node))
    this.placedAfter(path, sent, from, await this.batched([sent], refused))
    for (const each of after) await this.batched([each(node => this.places.named(node))], refused)
  }

  // The node shown at path where answer to edit, sent naming it at named, put it: named there from now on, with every
  // node under it, when edit was made on that node, as a story's own move is, and not when it was made on another, as
  // an increment's add_story is, whose answer names the increment while the story keeps its path. Answers where it was
  // and is now.
  private placedAfter(path: string, edit: BatchEdit, named: string, answer: BatchAnsweredData): { from: string; to: string } | null {
    if (edit.arguments.read_path !== named) return null
    return this.places.answered(path, answer)
  }

  // The shared sending, made on the first edit over the map shown then, sending the edits in order: an edit made while
  // others still save goes to the server once they have answered, so each is made on the file as the one before it
  // left it, none is refused for meeting another's change, and one made on a node still being added goes out under the
  // path the add's answer gave it.
  // Where the graph names each node the page edits now, as graph.batch's answers gave it, kept by the page's sending
  // (NodePlaces): an edit made on a node still being added or moved is sent after the add or move, as every edit is sent
  // after the ones before it, so it goes out under the path the answer gave, and is drawn on it.
  get places(): NodePlaces {
    return this.drawnEdits.places
  }

  private get drawnEdits(): DrawnEdits<StoryMapData> {
    this.drawn ??= new DrawnEdits<StoryMapData>(this.#client.toJSON(), shown => this.drawnOn(shown), read => read, 'in order')
    return this.drawn
  }

  // The map with every edit drawn on it, as the shared sending gives it: the views holding the map draw it again.
  private drawnOn(shown: StoryMapData): void {
    this.drawnMap = shown
    this.toldViews()
  }

  // A map answered, taken on: the edits no answer holds yet are drawn on it, and the views told once. The save running
  // now is told its first answer first, so an add draws only where it placed its node on a map that holds it.
  private tookOn(state: StoryMapData): this {
    if (this.drawn) return this.readAt(state, this.drawn.reading())
    this.holding(state)
    this.toldViews()
    return this
  }

  // A read of the map starting now, numbered by the shared sending: taken on with that number (takeOn), its answer is
  // dropped once an edit answered after it started, as it is older than that edit's answer and would take the edit
  // away until the next read.
  readStarting(): ReadStarted {
    return this.drawnEdits.reading()
  }

  // A read taken on: the map's client holds it unless the shared sending drops it as older than the read shown, by the
  // sending's own numbering of the reads, which then lets it go (DrawnEdits.read).
  private readAt(state: StoryMapData, started: ReadStarted): this {
    if (!this.drawnEdits.isOlderThanShown(started)) this.holding(state)
    this.drawnEdits.read(state, started)
    return this
  }

  // A node added through graph.batch with the edit its parent's own generated edits add it with, by its kind, shown
  // where it was added at once, as every edit is. Once the graph answers, the node is drawn at the path the answer's
  // made names, where the file holds it, so the next edit names it there; until then it carries a path of the page's
  // own. An epic, a sub-epic, a story or a scenario added ahead of a node is put there by its add, one edit; a step, a
  // continuation or an increment is added last and its move there is an edit of its own, as is a story's giving to the
  // increment whose lane it was added in: drawn at once with the add and sent once the add answered (placed), so a
  // refused move or giving leaves the node shown where the file holds it.
  async added(added: Omit<Adding, 'read_path'>): Answer {
    const shown: Adding = { ...added, read_path: `adding-${++this.addedSoFar}` }
    const file = this.file
    const placedByItsAdd = !isMovedIntoPlace(shown.kind)
    const answered = (made: NodeReference): ShownEdit => {
      const before = placedByItsAdd ? this.places.placedBy(shown.before) : null
      return (map, saved) => shownAdded({ ...shown, read_path: made.read_path, before: before ? saved(before) : undefined, increment: undefined }, made.file)(map, saved)
    }
    const add = this.sentAfterTheOthers(shown.read_path, shownAdded(shown, file), () => this.addSent(shown), answered)
    if ((placedByItsAdd || shown.before === undefined) && shown.increment === undefined) return add
    const [answer] = await Promise.all([add, this.placed(shown)])
    return answer
  }

  // The add of shown sent: the node the graph made, its path kept for the edits made on it meanwhile, or why it was not
  // made, which a node added under it names.
  private async addSent(shown: Adding): Promise<NodeReference> {
    return this.madeFor(shown).catch((failure: unknown) => {
      this.places.notMade(shown.read_path, failure instanceof Error ? failure.message : String(failure))
      throw failure
    })
  }

  // The node the add of shown made, under its parent as the graph names it now; refused under a parent whose own add
  // was refused, naming why.
  private async madeFor(shown: Adding): Promise<NodeReference> {
    const parent = shown.parent === null ? '' : this.parentNamed(shown.parent)
    const made = this.places.made(shown.read_path, await this.batched([this.addEdit(shown, parent)]))
    if (!made) throw new NotSaved('The graph answered the add with no node made.')
    return made
  }

  // The path the parent shown at path is named by now; refused, naming why, when its own add was refused.
  private parentNamed(path: string): string {
    try {
      return this.places.named({ file: this.file, read_path: path }).read_path
    } catch (failure) {
      if (failure instanceof NodeNotAdded) throw new NotSaved(`Its parent was not added: ${failure.why}`)
      throw failure
    }
  }

  // The edit the parent at parent adds the node shown with, by its kind: an epic or an increment at the map's top
  // through the map's own edits. An epic, a sub-epic, a story or a scenario goes before the node it was added ahead of,
  // as the graph names it now, and last when that node's own add was refused.
  private addEdit(shown: Adding, parent: string): BatchEdit {
    const before = this.places.placedBy(shown.before) ?? undefined
    if (shown.kind === 'increment') return this.#client.edits.newIncrement(shown.name)
    if (shown.kind === 'epic') return shown.parent === null ? this.#client.edits.newEpic(shown.name, before) : new EpicEdits(this.file, parent).newEpic(shown.name, before)
    if (shown.kind === 'story') return new EpicEdits(this.file, parent).newStory(shown.name, undefined, undefined, before)
    if (shown.kind === 'scenario') return new StoryEdits(this.file, parent).newScenario(shown.name, before)
    if (shown.kind === 'step') return new ScenarioEdits(this.file, parent).newStep(shown.keyword ?? 'given', shown.name)
    return new StepEdits(this.file, parent).newContinuation(shown.keyword ?? 'and', shown.name)
  }

  // The node added as shown moved where it was added, before the node it was added ahead of and into the increment it
  // was added in: drawn at once, sent once its add answered, and kept drawn once the move answers. A refused move reads
  // the map again and fails with AddedButNotPlaced, whose placedAgain is this move alone, made on the node the add made
  // (made), since the page's own path it was shown at is let go once the page reads a map holding the node.
  private placed(shown: Adding, made?: NodeReference): Answer {
    const placing: ShownEdit = (map, saved) => {
      const before = isMovedIntoPlace(shown.kind) ? this.places.placedBy(shown.before) : null
      const moved = before ? movedBefore(shown.read_path, saved(before))(map, saved) : map
      const increment = this.places.placedBy(shown.increment)
      return increment ? delivered({ file: this.file, read_path: saved(shown.read_path) }, saved(increment))(moved, saved) : moved
    }
    return this.sentAfterTheOthers(shown.read_path, placing, () => this.placingSent(shown, made), () => placing)
  }

  // The move of the node added as shown sent; nothing when its add was refused, as the add said so already. Whatever
  // stops the move, the file holds the node last under its parent, so the map is read again.
  private async placingSent(shown: Adding, madeAt?: NodeReference): Promise<void> {
    if (this.places.isRefused(shown.read_path)) return
    const made = this.places.named(madeAt ?? { file: this.file, read_path: shown.read_path })
    if (!madeAt && made.read_path === shown.read_path) return
    const { moved, given } = this.placing(shown, made)
    if (!moved.length && !given.length) return
    try {
      await this.batched([...moved, ...given])
    } catch (failure) {
      await this.show()
      if (!(failure instanceof NotSaved)) throw failure
      throw new AddedButNotPlaced(failure.message, () => this.placed({ ...shown, read_path: made.read_path }, made), moved.length > 0)
    }
  }

  // The edits that put a node the graph made where it was added: before the node it was added ahead of, for a kind
  // whose add takes no place, and in the increment it was added in, unless that node's own add was refused.
  private placing(shown: Adding, made: NodeReference): { moved: BatchEdit[]; given: BatchEdit[] } {
    const before = isMovedIntoPlace(shown.kind) ? this.places.placedBy(shown.before) : null
    const increment = this.places.placedBy(shown.increment)
    return {
      moved: before && before !== made.read_path && isMovedIntoPlace(shown.kind) ? [new PLACED_AS[shown.kind](made.file, made.read_path).moveBefore({ file: made.file, read_path: before })] : [],
      given: increment ? [new IncrementEdits(this.file, increment).addStory(made)] : [],
    }
  }

  // The story map of the session open in the project: the page with no file to open follows it, so a ticket activated
  // on the board shows its own map on the next read.
  static async inOpenSession(api: CddApi): Promise<StoryMapClient | null> {
    const state = await StoryMapClientGenerated.openInSession(api)
    return state ? new StoryMapClient(api, state) : null
  }

  // The map another client of the same file read, taken on here, so the views holding this client draw it: started is
  // the number the read was given when it started (readStarting), so a read answered after an edit it started before
  // is dropped. A read the same as the map shown is not drawn again: drawing a large map again keeps the page too busy to
  // follow what the person types.
  takeOn(read: StoryMapClient, started: ReadStarted = this.readStarting()): this {
    const state = read.client.toJSON()
    if (!this.isShownAlready(JSON.stringify(state))) return this.readAt(state, started)
    // The map shown already: nothing to draw again, but the read is over, so it holds no answered edit any more.
    this.drawnEdits.abandoned(started)
    return this
  }

  // Whether the map read is the one last answered and the one shown: an edit graph.batch made stays drawn on the map
  // shown, since it answers no map, so a read that does not hold it is drawn, to show what the file holds now.
  private isShownAlready(read: string): boolean {
    if (read !== JSON.stringify(this.#client.toJSON())) return false
    return this.shown === this.answered || read === JSON.stringify(this.shown)
  }

  // The map the page draws: the map last answered with every edit still saving drawn on it, the same object until an
  // answer arrives or an edit is made or answered, so a view drawing it again draws the same nodes.
  get shown(): StoryMapData {
    return this.drawnMap ?? this.answered ?? this.#client.toJSON()
  }

  // A new epic, placed before the epic before names, else last.
  addEpic(name: string, before?: NodeReference): Answer {
    return this.added({ parent: null, kind: 'epic', name, before: before?.read_path })
  }

  // A new increment, shown last at once.
  addIncrement(name: string): Answer {
    return this.added({ parent: null, kind: 'increment', name })
  }

  // node moved before other, in other's list, which may be under another parent: sent through graph.batch as the
  // node's own move before that node.
  moveBefore(node: NodeOnMap, other: NodeOnMap): Answer {
    return this.moved(node.read_path, movedBefore(node.read_path, other.read_path), [this.movedBefore(node, other)])
  }

  // node dropped in a list of siblings goes before the node before names, else last: its own move after the last of
  // them, one edit (card f997629e01a8). A list with no other node is moved into by epic.move_under.
  moveInto(node: NodeOnMap, siblings: NodeOnMap[], before?: NodeOnMap): Answer {
    const at = siblings.findIndex(each => each.read_path === node.read_path)
    if (at >= 0 && siblings[at + 1]?.read_path === before?.read_path) return Promise.resolve(this)
    if (before) return this.moveBefore(node, before)
    const last = siblings.filter(each => each.read_path !== node.read_path).at(-1)
    if (!last) return Promise.resolve(this)
    return this.moved(node.read_path, movedAfter(node.read_path, last.read_path), [this.movedAfterIt(node, last)])
  }

  // epic moved, with every node under it, to be the last sub-epic of parent, which may hold none yet: shown there at
  // once, and saved as one move naming parent.
  moveUnder(epic: EpicData, parent: EpicData): Answer {
    return this.moved(epic.read_path, movedUnder(epic.read_path, parent.read_path), [named => new EpicEdits(named(epic).file, named(epic).read_path).moveUnder(named(parent))])
  }

  // story given to increment, leaving the increment that delivered it, as the story model keeps it in one at most:
  // moved into the increment's lane through graph.batch with the increment's own edit.
  deliver(increment: IncrementData, story: NodeReference): Answer {
    return this.moved(story.read_path, delivered(story, increment.read_path), [named => new IncrementEdits(named(increment).file, named(increment).read_path).addStory(named(story))])
  }

  stopDelivering(increment: IncrementData, story: NodeReference): Answer {
    return this.moved(story.read_path, delivered(story, null), [named => new IncrementEdits(named(increment).file, named(increment).read_path).removeStory(named(story))])
  }

  // node's own move before other, each named as its tools name it when the move is sent.
  private movedBefore(node: NodeOnMap, other: NodeOnMap): Moving {
    const edits = MOVED_AS[node.type]
    if (!edits) throw new NotMovable(`A ${node.type} is not moved before another.`)
    return named => new edits(named(node).file, named(node).read_path).moveBefore(named(other))
  }

  // node's own move after other, each named as its tools name it when the move is sent.
  private movedAfterIt(node: NodeOnMap, other: NodeOnMap): Moving {
    const edits = MOVED_AS[node.type]
    if (!edits) throw new NotMovable(`A ${node.type} is not moved after another.`)
    return named => new edits(named(node).file, named(node).read_path).moveAfter(named(other))
  }

  // A drag reports the order the siblings take: the node dropped goes before the one now after it, else last.
  async reorder(siblings: NodeOnMap[], order: string[]): Answer {
    const byPath = new Map(siblings.map(node => [node.read_path, node]))
    const drag = movedInOrder(siblings.map(node => node.read_path), order)
    const moved = drag && byPath.get(drag.moved)
    if (!moved) return this
    return this.moveInto(moved, siblings, byPath.get(drag.before ?? ''))
  }

  // A format turned on or off here is the session's choice for the fidelity, the one the chat bar's chips show, and the
  // next edit renders to it.
  chooseFormat(format: string, isChosen: boolean): Answer {
    const formats = new FidelitySessionOutputClientGenerated(this.api, this.#client.formats)
    return this.edited('', DRAWS_NOTHING, async () => ((await formats.chooseFormat(format, isChosen)) ? this.show() : null))
  }

  // A format that is off, behind or failed written: it writes every change it is missing, and the map answered says
  // where it stands.
  writeFormat(format: string): Answer {
    return this.edited('', DRAWS_NOTHING, () => this.taken(client => client.activateFormat(format)))
  }
}
