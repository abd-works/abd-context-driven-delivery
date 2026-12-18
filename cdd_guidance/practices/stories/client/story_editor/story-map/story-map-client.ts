import type { BatchEdit, CddApi } from '@cdd/cdd-shared'
import { GraphClientGenerated, type BatchAnsweredData } from '@cdd/harness/graph/graph'
import { EpicEdits, type EpicData } from '@practices/stories/web/generated/model/epic'
import { IncrementEdits, type IncrementData } from '@practices/stories/web/generated/model/increment'
import { ScenarioEdits } from '@practices/stories/web/generated/model/scenario'
import { StepEdits } from '@practices/stories/web/generated/model/step'
import { StoryEdits } from '@practices/stories/web/generated/model/story'
import { StoryMapClientGenerated, type StoryMapData } from '@practices/stories/web/generated/model/story-map'
import { FidelitySessionOutputClientGenerated } from '@cdd/space/session/practices/fidelity-session-output'

import { DRAWS_NOTHING, DrawnEdits, type ReadStarted, type Saving } from '@cdd/harness/graph/drawn-edits'
import type { NodeEntry } from '@cdd/harness/graph/node-view'

import { StoryMapApi } from './story-map-api'
import { referenceOf, type NodeReference } from './story-map-node-reading'
import { delivered, enteredOn, movedAfter, movedBefore, movedUnder, repathed, shownAdded, type Adding, type ShownEdit } from './story-map-shown-edits'

// What an edit of the map answers: the map once its edit is made, or null when it was refused.
export type Answer = Promise<StoryMapClient | null>

// An edit the server refused: its drawing is taken back and the page says why it was not saved.
class NotSaved extends Error {}

// A move the graph refused in its answer to graph.batch, which no refused call told the page of: thrown past the shared
// sending, which takes its drawing back, so the page shows why with Retry, which moves the node again, as it shows a
// refused call of the story map's tools.
export class MoveRefused extends Error {}

// A node added whose move into place, before the node it was added ahead of or into the increment it was added in, was
// refused: the file holds it last under its parent, where the page shows it, and placedAgain sends only that move
// again, which a Retry repeats in place of the add, so the node is never added twice.
export class AddedButNotPlaced extends Error {
  constructor(
    reason: string,
    readonly placedAgain: () => Answer,
  ) {
    super(`Added at the end; moving it into place failed: ${reason}`)
  }
}

// A node of the map's kind's generated edits, made for the node a tool names by its file and path.
type EditsOf<Edits> = new (file: string, readPath: string) => Edits

// The edits a node of the map moves before or after another with, by the kind of node the map sends it as.
type MovedBefore = { moveBefore(other: NodeReference): BatchEdit; moveAfter(other: NodeReference): BatchEdit }
const MOVED_AS: Record<string, EditsOf<MovedBefore>> = { Epic: EpicEdits, SubEpic: EpicEdits, Story: StoryEdits, Scenario: ScenarioEdits, Step: StepEdits, Increment: IncrementEdits }

// The edits a node added is placed with once its add answered, by its kind: moved before the node it was added ahead of.
const PLACED_AS: Record<Adding['kind'], EditsOf<MovedBefore>> = { epic: EpicEdits, story: StoryEdits, scenario: ScenarioEdits, increment: IncrementEdits, step: StepEdits, and: StepEdits }

// A node of the map no edit moves, as an example is not: its kind has no move before another.
export class NotMovable extends Error {}

// A node of the map as the views draw it: its kind, as Python sends it, and what its tools name it by.
type NodeOnMap = NodeReference & { type: string }

// The field of a node's view entry was typed into, and what it typed there: a field's value, a rename's name, an
// example cell's text; none for an entry typed in no field, such as a removal.
function typedIn(entry: NodeEntry): { field: string; typed: string } | null {
  if ('field' in entry) return { field: entry.field, typed: String(entry.value) }
  if (entry.operation === 'rename') return { field: 'name', typed: String(entry.values.name) }
  if (entry.operation === 'editField') return { field: String(entry.values.field), typed: String(entry.values.text) }
  return null
}

// What a refused entry is kept by: its node's path and the field it was typed in, so each field of a node keeps its own.
const KEPT_APART = '\n'
const keptAt = (path: string, field: string): string => `${path}${KEPT_APART}${field}`

// The node the first edit of answer made, named as its tools name it; none when it made none.
function madeBy(answer: BatchAnsweredData): NodeReference | null {
  const made = answer.edits[0]?.made[0]
  return made ? { file: made.entry.node.file_named_by_tools, read_path: made.entry.node.path } : null
}

// The node the first edit of answer changed, named as its tools name it where the graph holds it now, as a move to
// another parent leaves it; none when it changed none, as a move beside its siblings answers.
function changedBy(answer: BatchAnsweredData): NodeReference | null {
  const changed = answer.edits[0]?.changed[0]
  return changed ? { file: changed.entry.node.file_named_by_tools, read_path: changed.entry.node.path } : null
}

// Where answer to edit puts the node at path: the node the graph changed when edit was made on that node, as a story's
// own move is; none when edit was made on another node, as an increment's add_story and remove_story are, whose answer
// names the increment changed while the story keeps its path.
function movedBy(edit: BatchEdit, path: string, answer: BatchAnsweredData): NodeReference | null {
  return edit.arguments.read_path === path ? changedBy(answer) : null
}

// One batch of a move: the edit a node's own tools move it with, given how each node it names is named by its tools now
// (StoryMapClient.moved).
export type Moving = (named: (node: NodeReference) => NodeReference) => BatchEdit

// The story map the Story UI shows: the one the Python story model holds in its file, which every edit changes through
// that node's own tool, each sent through graph.batch with the edits its kind's generated {Kind}Edits make, drawn at
// once and kept drawn, and drawn where the graph's answer names the node it made or changed. The views read the map
// as Python sends it (shown, StoryMapData) with the plain functions of story-map-node-reading.ts; what only the page
// knows is here: what each edit still saving draws, the paths the graph gave nodes since the map was read, and how a
// drag the views report as a new order becomes one move before a sibling. It holds the story map's generated client and
// composes it, never extends it (cdd_architecture adapter-is-generated): the client held is the map as last answered,
// which the views read the map's own fields from.
export class StoryMapClient {
  // The generated client of the map, holding the map as last answered: made again from each answer the page takes on, so
  // a read dropped as older than an edit's answer never shows through it.
  #client: StoryMapClientGenerated
  readonly #listeners = new Set<() => void>()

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
  // The number of the read the map held came from: a read started before it is dropped, as the shared sending drops it.
  private readShown = 0
  // The path of the node each edit still saving was made on, once for each such edit.
  private readonly savingPaths: string[] = []
  private addedSoFar = 0
  // The node graph.batch's answer made for each node added, by the path the page showed it with while its add saved,
  // and the node its answer changed for each node moved to another parent, by the path it had before: null once an add
  // was refused, with why in notAddedBecause. An edit made on a node still being added or moved is sent after the add or
  // move, as every edit is sent after the ones before it, so it goes out under the path the answer gave, and is drawn
  // on it.
  private readonly madeAs = new Map<string, NodeReference | null>()
  private readonly notAddedBecause = new Map<string, string>()
  // What the person typed in each field of a node in an edit the story map's tools refused, by the node's path and the
  // field (keptAt): the drawing is taken back, but the field the person typed in keeps showing what they typed until
  // Retry saves it or they dismiss the failure (typedRefused, forgetRefused), so a refusal never throws their words
  // away, and a second field refused on the same node never takes away the first's. Each is kept under the path the
  // graph names the node by now, so a node renamed or moved since keeps them.
  private readonly refusedEntries = new Map<string, string>()

  // Whether an edit's save on the node at path is still running.
  isSaving(path: string): boolean {
    return this.savingPaths.includes(path)
  }

  // Whether any edit made on the page is still waiting to save or saving.
  get isSavingAny(): boolean {
    return this.savingPaths.length > 0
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
  // that path. A refused entry is kept for the field it was typed in before its drawing is taken back, and let go once
  // it saves.
  async entered(path: string, entry: NodeEntry, send: () => Answer): Answer {
    const typed = typedIn(entry)
    const kept = (refused: boolean) => {
      if (!typed) return
      if (refused) this.refusedEntries.set(keptAt(this.pathNow(path), typed.field), typed.typed)
      else this.refusedEntries.delete(keptAt(this.pathNow(path), typed.field))
    }
    const drawn = enteredOn(path, entry)
    const sending = async () => {
      const answered = await send().catch((failure: unknown) => {
        kept(true)
        throw failure
      })
      kept(!answered)
      if (!answered) throw new NotSaved(this.whyRefused)
      return answered
    }
    return this.sentAfterTheOthers(path, drawn, sending, () => (map, saved) => drawn(repathed(path, saved(path))(map, saved), saved))
  }

  // What the person typed into field of the node at path in an edit that was refused; none once it saved or the
  // failure was dismissed.
  typedRefused(path: string, field: string): string | undefined {
    return this.refusedEntries.get(keptAt(this.pathNow(path), field))
  }

  // The failure dismissed: each field shows what the map holds again.
  forgetRefused(): void {
    if (!this.refusedEntries.size) return
    this.refusedEntries.clear()
    this.toldViews()
  }

  // An edit of node made with its kind's generated edits (Edits, such as StoryEdits), naming the node where the graph
  // names it now, sent through graph.batch, as every view of the knowledge graph sends a node's edits: the map once the
  // graph made it, or NotSaved naming why it did not. An edit that gave the node another path, as a rename does, names
  // it there from then on (movedTo), so the next edit, and the words kept of a refused one, follow it.
  async saved<Edits>(edits: EditsOf<Edits>, node: NodeReference, edit: (edits: Edits) => BatchEdit): Answer {
    const named = this.namedNow(node)
    const sent = edit(new edits(named.file, named.read_path))
    const to = movedBy(sent, named.read_path, await this.batched([sent]))
    if (to) this.movedTo(node.read_path, to)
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
    this.savingPaths.push(path)
    try {
      await this.drawnEdits.sent(map => shown(map, this.pathNow), () => this.settledOn(path, send), answer => map => answered(answer)(map, this.pathNow))
      return this
    } catch (failure) {
      if (failure instanceof NotSaved) return null
      throw failure
    }
  }

  // What send answers, the node at path no longer saving once it has.
  private async settledOn<T>(path: string, send: () => Promise<T>): Promise<T> {
    try {
      return await send()
    } finally {
      this.savingPaths.splice(this.savingPaths.indexOf(path), 1)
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
    return this.sentAfterTheOthers(path, shown, () => this.movesSent(path, batches), now => (now ? (map, saved) => shown(repathed(now.from, now.to)(map, saved), saved) : shown))
  }

  // The batches of a move sent in turn: the path the node had and the one the first batch's answer gave it, when it
  // gave it another.
  private async movesSent(path: string, [first, ...after]: Moving[]): Promise<{ from: string; to: string } | null> {
    const from = this.pathNow(path)
    const refused = (why: string) => new MoveRefused(why)
    const sent = first!(this.namedNow)
    const to = movedBy(sent, from, await this.batched([sent], refused))
    if (to) this.movedTo(path, to)
    for (const each of after) await this.batched([each(this.namedNow)], refused)
    return to && to.read_path !== from ? { from, to: to.read_path } : null
  }

  // node as its tools name it now, by its file and path alone, never the whole node a view holds: at the path
  // graph.batch's answer gave it, when it was added or moved since the map was read; refused, naming why, when its add
  // was refused.
  private readonly namedNow = (node: NodeReference): NodeReference => {
    const made = this.madeAs.get(node.read_path)
    if (made === null) throw new NotSaved(`It was not added: ${this.notAddedBecause.get(node.read_path)}`)
    return made ?? referenceOf(node)
  }

  // The node shown at path moved to to: every edit made on it from now on names it there, and the words kept of its
  // refused edits, and of those of every node under it, are kept there.
  private movedTo(path: string, to: NodeReference): void {
    const from = this.pathNow(path)
    if (from === to.read_path) return
    for (const [shown, made] of this.madeAs) if (made?.read_path === from) this.madeAs.set(shown, to)
    if (!this.madeAs.has(path)) this.madeAs.set(path, to)
    this.madeAs.delete(to.read_path)
    this.refusedMoved(from, to.read_path)
  }

  // The words kept of the refused edits of the node at from, and of every node under it, kept at to.
  private refusedMoved(from: string, to: string): void {
    for (const [key, typed] of [...this.refusedEntries]) {
      const [path = '', field = ''] = key.split(KEPT_APART)
      const under = path === from || path.startsWith(`${from}/`)
      if (!under) continue
      this.refusedEntries.delete(key)
      this.refusedEntries.set(keptAt(`${to}${path.slice(from.length)}`, field), typed)
    }
  }

  // The shared sending, made on the first edit over the map shown then, sending the edits in order: an edit made while
  // others still save goes to the server once they have answered, so each is made on the file as the one before it
  // left it, none is refused for meeting another's change, and one made on a node still being added goes out under the
  // path the add's answer gave it.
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

  private readAt(state: StoryMapData, started: ReadStarted): this {
    if (started.number < this.readShown) {
      this.drawnEdits.abandoned(started)
      return this
    }
    this.readShown = started.number
    this.holding(state)
    this.drawnEdits.read(state, started)
    return this
  }

  // The path a node is named by now: the one graph.batch's answer gave it, for a node the page showed as being added or
  // that an edit gave another path.
  private readonly pathNow = (path: string): string => this.madeAs.get(path)?.read_path ?? path

  // The path a node a new node is placed by is named with now: none when the page showed it as being added and its add
  // was refused, since no node on the map has the page's own path.
  private placedBy(path: string | undefined): string | null {
    if (path === undefined || this.madeAs.get(path) === null) return null
    return this.pathNow(path)
  }

  // A node added through graph.batch with the edit its parent's own generated edits add it with, by its kind, shown
  // where it was added at once, as every edit is. Once the graph answers, the node is drawn at the path the answer's
  // made names, last under its parent, where the file holds it, so the next edit names it there; until then it carries
  // a path of the page's own. When it was added ahead of a node or in an increment's lane, its move there is an edit of
  // its own, drawn at once with the add and sent once the add answered (placed), so a refused move leaves the node
  // shown where the file holds it.
  async added(added: Omit<Adding, 'read_path'>): Answer {
    const shown: Adding = { ...added, read_path: `adding-${++this.addedSoFar}` }
    const file = this.file
    const add = this.sentAfterTheOthers(shown.read_path, shownAdded(shown, file), () => this.addSent(shown), made => shownAdded({ ...shown, read_path: made.read_path, before: undefined, increment: undefined }, made.file))
    if (shown.before === undefined && shown.increment === undefined) return add
    const [answered] = await Promise.all([add, this.placed(shown)])
    return answered
  }

  // The add of shown sent: the node the graph made, its path kept for the edits made on it meanwhile, or why it was not
  // made, which a node added under it names.
  private async addSent(shown: Adding): Promise<NodeReference> {
    const made = await this.madeFor(shown).catch((failure: unknown) => {
      this.madeAs.set(shown.read_path, null)
      this.notAddedBecause.set(shown.read_path, failure instanceof Error ? failure.message : String(failure))
      throw failure
    })
    this.madeAs.set(shown.read_path, made)
    return made
  }

  // The node the add of shown made, under its parent as the graph names it now; refused under a parent whose own add
  // was refused, naming why.
  private async madeFor(shown: Adding): Promise<NodeReference> {
    if (shown.parent !== null && this.madeAs.get(shown.parent) === null) throw new NotSaved(`Its parent was not added: ${this.notAddedBecause.get(shown.parent)}`)
    const made = madeBy(await this.batched([this.addEdit(shown, shown.parent === null ? '' : this.pathNow(shown.parent))]))
    if (!made) throw new NotSaved('The graph answered the add with no node made.')
    return made
  }

  // The edit the parent at parent adds the node shown with, by its kind: an epic or an increment at the map's top
  // through the map's own edits.
  private addEdit(shown: Adding, parent: string): BatchEdit {
    if (shown.kind === 'increment') return this.#client.edits.newIncrement(shown.name)
    if (shown.kind === 'epic') return shown.parent === null ? this.#client.edits.newEpic(shown.name) : new EpicEdits(this.file, parent).newEpic(shown.name)
    if (shown.kind === 'story') return new EpicEdits(this.file, parent).newStory(shown.name)
    if (shown.kind === 'scenario') return new StoryEdits(this.file, parent).newScenario(shown.name)
    if (shown.kind === 'step') return new ScenarioEdits(this.file, parent).newStep(shown.keyword ?? 'given', shown.name)
    return new StepEdits(this.file, parent).newContinuation(shown.keyword ?? 'and', shown.name)
  }

  // The node added as shown moved where it was added, before the node it was added ahead of and into the increment it
  // was added in: drawn at once, sent once its add answered, and kept drawn once the move answers. A refused move reads
  // the map again and fails with AddedButNotPlaced, whose placedAgain is this move alone.
  private placed(shown: Adding): Answer {
    const placing: ShownEdit = (map, saved) => {
      const before = this.placedBy(shown.before)
      const moved = before ? movedBefore(shown.read_path, saved(before))(map, saved) : map
      const increment = this.placedBy(shown.increment)
      return increment ? delivered({ file: this.file, read_path: saved(shown.read_path) }, saved(increment))(moved, saved) : moved
    }
    return this.sentAfterTheOthers(shown.read_path, placing, () => this.placingSent(shown), () => placing)
  }

  // The move of the node added as shown sent; nothing when its add was refused, as the add said so already. Whatever
  // stops the move, the file holds the node last under its parent, so the map is read again.
  private async placingSent(shown: Adding): Promise<void> {
    const made = this.madeAs.get(shown.read_path)
    if (!made) return
    const placing = this.placing(shown, made)
    if (!placing.length) return
    try {
      await this.batched(placing)
    } catch (failure) {
      await this.show()
      if (!(failure instanceof NotSaved)) throw failure
      throw new AddedButNotPlaced(failure.message, () => this.placed(shown))
    }
  }

  // The edits that put a node the graph made where it was added: before the node it was added ahead of, and in the
  // increment it was added in, unless that node's own add was refused.
  private placing(shown: Adding, made: NodeReference): BatchEdit[] {
    const before = this.placedBy(shown.before)
    const increment = this.placedBy(shown.increment)
    return [
      ...(before && before !== made.read_path ? [new PLACED_AS[shown.kind](made.file, made.read_path).moveBefore({ file: made.file, read_path: before })] : []),
      ...(increment ? [new IncrementEdits(this.file, increment).addStory(made)] : []),
    ]
  }

  // The story map of the session open in the project: the page with no file to open follows it, so a ticket activated
  // on the board shows its own map on the next read.
  static async inOpenSession(api: CddApi): Promise<StoryMapClient | null> {
    const state = await StoryMapClientGenerated.openInSession(api)
    return state ? new StoryMapClient(api, state) : null
  }

  // The map another client of the same file read, taken on here, so the views holding this client draw it: started is
  // the number the read was given when it started (readStarting), so a read answered after an edit it started before
  // is dropped. A read the same as the map shown is not drawn again: the page reads every two seconds, and drawing a
  // large map again each time keeps the page too busy to follow what the person types.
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
    const before = siblings.map(node => node.read_path)
    const byPath = new Map(siblings.map(node => [node.read_path, node]))
    const without = (nodes: string[], node: string) => nodes.filter(each => each !== node).join('\n')
    const moved = byPath.get(order.find((node, index) => node !== before[index] && without(before, node) === without(order, node)) ?? '')
    if (!moved) return this
    return this.moveInto(moved, siblings, byPath.get(order[order.indexOf(moved.read_path) + 1] ?? ''))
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
