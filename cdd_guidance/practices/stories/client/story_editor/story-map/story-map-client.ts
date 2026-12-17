import type { BatchEdit, CddApi } from '@cdd/cdd-shared'
import { GraphClientGenerated, type BatchAnsweredData } from '@cdd/harness/graph/graph'
import { EpicEdits } from '@cdd/practices/stories/model/epic'
import { IncrementEdits } from '@cdd/practices/stories/model/increment'
import { ScenarioEdits } from '@cdd/practices/stories/model/scenario'
import { StepEdits } from '@cdd/practices/stories/model/step'
import { StoryEdits } from '@cdd/practices/stories/model/story'
import { StoryMapClientGenerated, type StoryMapData } from '@cdd/practices/stories/model/story-map'
import { FidelitySessionOutputClientGenerated } from '@cdd/space/session/practices/fidelity-session-output'

import { DRAWS_NOTHING, DrawnEdits, type ReadStarted, type Saving } from '@cdd/harness/graph/drawn-edits'
import type { NodeEntry } from '@cdd/harness/graph/node-view'

import { StoryMapApi } from './story-map-api'
import { BEING_NAMED, EpicOnPage, IncrementOnPage, shownAdding, type Adding, type Answer, type NodeReference, type StoryNodeOnPage, type StoryOnPage } from './story-map-nodes'
import { added as addedTo, delivered, enteredOn, movedBefore, repathed, type ShownEdit } from './story-map-shown-edits'

type Edit = Promise<StoryMapData | null>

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

// The edits a node added is placed with once its add answered, by its kind: moved before the node it was added ahead of.
const EDITS_OF: Record<Adding['kind'], (made: NodeReference) => { moveBefore(other: NodeReference): BatchEdit }> = {
  epic: made => new EpicEdits(made.file, made.read_path),
  story: made => new StoryEdits(made.file, made.read_path),
  scenario: made => new ScenarioEdits(made.file, made.read_path),
  increment: made => new IncrementEdits(made.file, made.read_path),
  step: made => new StepEdits(made.file, made.read_path),
  and: made => new StepEdits(made.file, made.read_path),
}

// The field of a node's view entry was typed into, and what it typed there: a field's value, a rename's name, an
// example cell's text; none for an entry typed in no field, such as a removal.
function typedIn(entry: NodeEntry): { field: string; typed: string } | null {
  if ('field' in entry) return { field: entry.field, typed: String(entry.value) }
  if (entry.operation === 'rename') return { field: 'name', typed: String(entry.values.name) }
  if (entry.operation === 'editField') return { field: String(entry.values.field), typed: String(entry.values.text) }
  return null
}

// What a refused entry is kept by: its node's path and the field it was typed in, so each field of a node keeps its own.
const keptAt = (path: string, field: string): string => `${path}\n${field}`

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

// One batch of a move: the edit a node's own tools move it with, given how each node it names is named by its tools now
// (StoryMapClient.moved).
export type Moving = (named: (node: NodeReference) => NodeReference) => BatchEdit

// The story map the Story UI shows: the one the Python story model holds in its file, which every edit changes through
// that node's own tool: an add or a move through graph.batch, drawn from the node its answer made or changed, and every
// other edit through the tool's own route, which answers the map again. The map holds its nodes, made once from each answer, each knowing its kind
// and its own edits (story-map-nodes.ts); what only the page knows is here: the part of the map a ticket's scope shows,
// and how a drag the views report as a new order becomes one move before a sibling. It holds the story map's generated
// client and composes it, never extends it (cdd_architecture adapter-is-generated): the client held is the map as last
// answered, which the views read the map's own fields from.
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
  }

  private made: { shown: StoryMapData; beingNamed: ShownEdit | null; epics: EpicOnPage[]; increments: IncrementOnPage[] } | null = null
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
  // The new node the person is naming, shown where its add puts it with nothing sent yet: the edit that places it, and
  // the add that sends it under the name typed. One at a time; a second add pressed takes its place.
  private beingNamed: { shown: ShownEdit; add: (name: string) => Answer } | null = null
  // What the person typed in each field of a node in an edit the story map's tools refused, by the node's path and the
  // field (keptAt): the drawing is taken back, but the field the person typed in keeps showing what they typed until
  // Retry saves it or they dismiss the failure (typedRefused, forgetRefused), so a refusal never throws their words
  // away, and a second field refused on the same node never takes away the first's.
  private readonly refusedEntries = new Map<string, string>()
  // While an add is begun, what it would add is kept here rather than sent.
  private keptUnsent: ((added: Omit<Adding, 'read_path'>) => void) | null = null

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

  // An edit whose node's own tool answers the whole map, through the shared sending: shown made on the map the page
  // draws at once, kept shown while save waits for the edits made before it and runs, and drawn as nothing once save
  // answers, since the map it answers holds the edit. A refused save answers null: its drawing is taken back, the page
  // says why it was not saved, and the failure is shown by the page (useStoryMapEdit). An add is sent through
  // graph.batch instead, and drawn from the node its answer made (added).
  async edited(path: string, shown: ShownEdit, save: () => Answer): Answer {
    return this.sentAfterTheOthers(path, shown, async () => {
      const answered = await save()
      if (!answered) throw new NotSaved(this.whyRefused)
      return answered
    }, () => DRAWS_NOTHING)
  }

  // What the person entered on the node at path, drawn on the map at once (enteredOn) while send saves it; a refused
  // entry is kept for the field it was typed in before its drawing is taken back, and let go once it saves.
  async entered(path: string, entry: NodeEntry, send: () => Answer): Answer {
    const typed = typedIn(entry)
    const kept = (refused: boolean) => {
      if (!typed) return
      if (refused) this.refusedEntries.set(keptAt(path, typed.field), typed.typed)
      else this.refusedEntries.delete(keptAt(path, typed.field))
    }
    return this.edited(path, enteredOn(path, entry), async () => {
      const answered = await send().catch((failure: unknown) => {
        kept(true)
        throw failure
      })
      kept(!answered)
      return answered
    })
  }

  // What the person typed into field of the node at path in an edit that was refused; none once it saved or the
  // failure was dismissed.
  typedRefused(path: string, field: string): string | undefined {
    return this.refusedEntries.get(keptAt(path, field))
  }

  // The failure dismissed: each field shows what the map holds again.
  forgetRefused(): void {
    if (!this.refusedEntries.size) return
    this.refusedEntries.clear()
    this.made = null
    this.toldViews()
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
      await this.drawnEdits.sent(map => shown(map, this.saved), () => this.settledOn(path, send), answer => map => answered(answer)(map, this.saved))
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
      this.made = null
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
  moved(path: string, shown: ShownEdit, batches: [Moving, ...Moving[]]): Answer {
    return this.sentAfterTheOthers(path, shown, () => this.movesSent(path, batches), now => (now ? (map, saved) => shown(repathed(now.from, now.to)(map, saved), saved) : shown))
  }

  // The batches of a move sent in turn: the path the node had and the one the first batch's answer gave it, when it
  // gave it another.
  private async movesSent(path: string, [first, ...after]: Moving[]): Promise<{ from: string; to: string } | null> {
    const from = this.saved(path)
    const refused = (why: string) => new MoveRefused(why)
    const to = changedBy(await this.batched([first!(this.namedNow)], refused))
    if (to) this.movedTo(path, to)
    for (const each of after) await this.batched([each(this.namedNow)], refused)
    return to && to.read_path !== from ? { from, to: to.read_path } : null
  }

  // node as its tools name it now: at the path graph.batch's answer gave it, when it was added or moved since the map
  // was read; refused, naming why, when its add was refused.
  private readonly namedNow = (node: NodeReference): NodeReference => {
    const made = this.madeAs.get(node.read_path)
    if (made === null) throw new NotSaved(`It was not added: ${this.notAddedBecause.get(node.read_path)}`)
    return made ?? node
  }

  // The node shown at path moved to to: every edit made on it from now on names it there.
  private movedTo(path: string, to: NodeReference): void {
    const from = this.saved(path)
    if (from === to.read_path) return
    for (const [shown, made] of this.madeAs) if (made?.read_path === from) this.madeAs.set(shown, to)
    if (!this.madeAs.has(path)) this.madeAs.set(path, to)
    this.madeAs.delete(to.read_path)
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
    this.made = null
    this.toldViews()
  }

  // A map answered, taken on: the edits no answer holds yet are drawn on it, and the views told once. The save running
  // now is told its first answer first, so an add draws only where it placed its node on a map that holds it.
  private tookOn(state: StoryMapData): this {
    if (this.drawn) return this.readAt(state, this.drawn.reading())
    this.holding(state)
    this.made = null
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

  // The path a node is shown with now: the one graph.batch's answer gave it, for a node the page showed as being added.
  private readonly saved = (path: string): string => this.madeAs.get(path)?.read_path ?? path

  // The path a node a new node is placed by is named with now: none when the page showed it as being added and its add
  // was refused, since no node on the map has the page's own path.
  private placedBy(path: string | undefined): string | null {
    if (path === undefined || this.madeAs.get(path) === null) return null
    return this.saved(path)
  }

  // made on the node the page shows at path, under the path graph.batch's answer gave it when the page showed it as
  // being added; nothing is made on a node whose add was refused, answering null. Called as an edit is sent, after the
  // edits made before it have answered, the add among them.
  afterAdded<Made>(path: string, made: (saved: string) => Promise<Made | null>): Promise<Made | null> {
    const saved = this.madeAs.has(path) ? this.madeAs.get(path)?.read_path ?? null : path
    return saved === null ? Promise.resolve(null) : made(saved)
  }

  // A node added through graph.batch with the edit its parent's own tool adds it with (adding, given the parent's path),
  // shown where it was added at once, as every edit is. Once the graph answers, the node is drawn at the path the
  // answer's made names, last under its parent, where the file holds it, so the next edit names it there; until then it
  // carries a path of the page's own. When it was added ahead of a node or in an increment's lane, its move there is an
  // edit of its own, drawn at once with the add and sent once the add answered (placed), so a refused move leaves the
  // node shown where the file holds it.
  async added(added: Omit<Adding, 'read_path'>, adding: (parent: string) => BatchEdit): Answer {
    if (this.keptUnsent) {
      this.keptUnsent(added)
      return null
    }
    const shown: Adding = { ...added, read_path: `adding-${++this.addedSoFar}` }
    const file = this.file
    const add = this.sentAfterTheOthers(shown.read_path, this.shownAdded(shown, file), () => this.addSent(shown, adding), made => this.shownAdded({ ...shown, read_path: made.read_path, before: undefined, increment: undefined }, made.file))
    if (shown.before === undefined && shown.increment === undefined) return add
    const [answered] = await Promise.all([add, this.placed(shown)])
    return answered
  }

  // The add of shown sent: the node the graph made, its path kept for the edits made on it meanwhile, or why it was not
  // made, which a node added under it names.
  private async addSent(shown: Adding, adding: (parent: string) => BatchEdit): Promise<NodeReference> {
    const made = await this.madeFor(shown, adding).catch((failure: unknown) => {
      this.madeAs.set(shown.read_path, null)
      this.notAddedBecause.set(shown.read_path, failure instanceof Error ? failure.message : String(failure))
      throw failure
    })
    this.madeAs.set(shown.read_path, made)
    return made
  }

  // The node the add of shown made, under its parent as the graph names it now; refused under a parent whose own add
  // was refused, naming why.
  private async madeFor(shown: Adding, adding: (parent: string) => BatchEdit): Promise<NodeReference> {
    if (shown.parent !== null && this.madeAs.get(shown.parent) === null) throw new NotSaved(`Its parent was not added: ${this.notAddedBecause.get(shown.parent)}`)
    const made = madeBy(await this.batched([adding(shown.parent === null ? '' : this.saved(shown.parent))]))
    if (!made) throw new NotSaved('The graph answered the add with no node made.')
    return made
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
      ...(before && before !== made.read_path ? [EDITS_OF[shown.kind](made).moveBefore({ file: made.file, read_path: before })] : []),
      ...(increment ? [new IncrementEdits(this.file, increment).addStory(made)] : []),
    ]
  }

  // An add pressed on the page: the new node is shown at once where add puts it, under the path BEING_NAMED, its name
  // still to be typed, and nothing is sent until finishAdd names it. add is the node's own add, given the name typed.
  beginAdd(add: (name: string) => Answer): void {
    let adding: Omit<Adding, 'read_path'> | null = null
    this.keptUnsent = added => { adding = added }
    try {
      void add('')
    } finally {
      this.keptUnsent = null
    }
    if (!adding) return
    const shown: Adding = { ...(adding as Omit<Adding, 'read_path'>), read_path: BEING_NAMED }
    this.beingNamed = { shown: this.shownAdded(shown, this.file), add }
    this.drawnAgain()
  }

  // A node added, as the page shows it while it is named and saved: under its parent, and in the increment it was added
  // in, when it was added in an increment's lane.
  private shownAdded(shown: Adding, file: string): ShownEdit {
    const placed = addedTo(shownAdding(shown, file), shown.parent, shown.before, shown.kind === 'and' ? 'ands' : undefined)
    if (!shown.increment) return placed
    const inIncrement = delivered({ file, read_path: shown.read_path }, shown.increment)
    return (map, saved) => inIncrement(placed(map, saved), saved)
  }

  // The new node named: its add is sent with the name typed, and shown as every add is while it saves.
  finishAdd(name: string): Answer {
    const named = this.beingNamed
    this.beingNamed = null
    this.made = null
    return named ? named.add(name) : Promise.resolve(null)
  }

  // The new node dropped before it was named: it leaves the page, and nothing was sent.
  cancelAdd(): void {
    this.beingNamed = null
    this.drawnAgain()
  }

  private drawnAgain(): void {
    this.made = null
    this.tookOn(this.#client.toJSON())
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
    return JSON.stringify(state) === JSON.stringify(this.#client.toJSON()) ? this : this.readAt(state, started)
  }

  // The answer an edit gives is the whole map as its file now holds it; a failed edit keeps the map as it was.
  async answerTo(edit: Edit): Answer {
    const state = await edit
    return state ? this.tookOn(state) : null
  }

  // The epics of the map as nodes, each with its rows and their stories, made once from each answer.
  get epicsOnPage(): EpicOnPage[] {
    return this.nodes().epics
  }

  get incrementsOnPage(): IncrementOnPage[] {
    return this.nodes().increments
  }

  // The story at path, under an epic at any depth; none when the map holds no story there. A story has the same path on
  // every file the knowledge graph reads it from, so a scenarios file's map finds the story the story map shows.
  storyAt(path: string): StoryOnPage | undefined {
    return this.epicsOnPage.flatMap(epic => epic.storiesShown).find(story => story.id === path)
  }

  // The epics the page shows: scoped, only the part the session's ticket covers (its `scope`, each story it links and
  // each epic above one, as the graph's filter keeps them) when the session names any of its stories, each part still
  // edited through its own node; else every epic.
  epicsShown(scoped: boolean): EpicOnPage[] {
    const scope = new Set(this.#client.scope.map(story => story.read_path))
    return scoped && scope.size ? this.epicsOnPage.flatMap(epic => epic.within(scope) ?? []) : this.epicsOnPage
  }

  // A new epic, placed before the epic before names, else last.
  addEpic(name: string, before?: EpicOnPage): Answer {
    return this.added({ parent: null, kind: 'epic', name, before: before?.id }, () => this.#client.edits.newEpic(name))
  }

  // A new increment, shown last at once.
  addIncrement(name: string): Answer {
    return this.added({ parent: null, kind: 'increment', name }, () => this.#client.edits.newIncrement(name))
  }

  // A drag reports the order the siblings take: the node dropped goes before the one now after it, else last.
  async reorder(siblings: StoryNodeOnPage[], order: string[]): Answer {
    const before = siblings.map(node => node.id)
    const byId = new Map(siblings.map(node => [node.id, node]))
    const without = (nodes: string[], node: string) => nodes.filter(each => each !== node).join('\n')
    const moved = byId.get(order.find((node, index) => node !== before[index] && without(before, node) === without(order, node)) ?? '')
    if (!moved) return this
    return moved.moveInto(siblings, byId.get(order[order.indexOf(moved.id) + 1] ?? ''))
  }

  // The nodes of the map the page draws: the map last answered with every edit still saving made on it, made again
  // once another answer arrives or an edit is made or answered.
  private nodes(): { epics: EpicOnPage[]; increments: IncrementOnPage[] } {
    const drawn = this.drawnMap ?? this.#client.toJSON()
    const beingNamed = this.beingNamed?.shown ?? null
    if (this.made?.shown !== drawn || this.made.beingNamed !== beingNamed) {
      const shown = beingNamed ? beingNamed(drawn, this.saved) : drawn
      this.made = { shown: drawn, beingNamed, epics: shown.epics.map(epic => EpicOnPage.of(this, epic)), increments: shown.increments.map(increment => new IncrementOnPage(this, increment)) }
    }
    return this.made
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
