import type { BatchEdit, CddApi } from '@cdd/cdd-shared'
import { EpicEdits, type EpicData } from '@practices/stories/web/generated/model/epic'
import { IncrementEdits, type IncrementData } from '@practices/stories/web/generated/model/increment'
import { ScenarioEdits } from '@practices/stories/web/generated/model/scenario'
import { StepEdits } from '@practices/stories/web/generated/model/step'
import { StoryEdits } from '@practices/stories/web/generated/model/story'
import { StoryMapClientGenerated, type StoryMapData } from '@practices/stories/web/generated/model/story-map'
import { delivered, enteredOn, movedAfter, movedBefore, movedInOrder, movedUnder, namedNow, placedAhead, shownAdded, type Adding, type AddingWithout, type ShownEdit } from '@practices/stories/web/stories-on-the-map'
import { FidelitySessionOutputClientGenerated } from '@cdd/space/session/practices/fidelity-session-output'

import { DRAWS_NOTHING, NodeNotAdded } from '@cdd/harness/graph/drawn-edits'
import type { NodeEntry, NodeReference } from '@cdd/harness/graph/node-view'
import { NotSaved, RootShownWhole, type EditsOf, type Moving } from '@cdd/harness/graph/root-shown-whole'

// What an edit of the map answers: the map once its edit is made, or null when it was refused.
export type Answer = Promise<StoryMapClient | null>

// A story added whose giving to the increment it was added in was refused: the file holds it where its add put it,
// where the page shows it, and placedAgain sends only that giving again, which a Retry repeats in place of the add, so
// the story is never added twice. Every add puts its node in place itself (card 5257b958bc64, B7).
export class AddedButNotPlaced extends Error {
  constructor(
    reason: string,
    readonly placedAgain: () => Answer,
  ) {
    super(`Added, but giving it to the increment failed: ${reason}`)
  }
}

// The edits a node of the map moves before or after another with, by the kind of node the map sends it as.
type MovedBefore = { moveBefore(other: NodeReference): BatchEdit; moveAfter(other: NodeReference): BatchEdit }
const MOVED_AS: Record<string, EditsOf<MovedBefore>> = { Epic: EpicEdits, SubEpic: EpicEdits, Story: StoryEdits, Scenario: ScenarioEdits, Step: StepEdits, Increment: IncrementEdits }

// A node of the map no edit moves, as an example is not: its kind has no move before another.
export class NotMovable extends Error {}

// A node of the map as the views draw it: its kind, as Python sends it, and what its tools name it by.
type NodeOnMap = NodeReference & { type: string }

// The story map every Stories page shows whole, as the Story UI does: the root the base shows whole (RootShownWhole),
// read and sent as every root is, with what only a story map has, kept once in the Stories sub-type: its generated
// client, how an entry and a new path are drawn on its data (web/stories-on-the-map.ts), each kind's add and move, an
// increment's giving and taking back of a story, how a drag the views report as a new order becomes one move before a
// sibling, and the formats the map is written to.
export class StoryMapClient extends RootShownWhole<StoryMapData, StoryMapClientGenerated> {
  private addedSoFar = 0

  constructor(api: CddApi, state: StoryMapData | null = null, file: string = state?.file ?? '') {
    super(api, state, file)
  }

  protected clientOf(state: StoryMapData | null): StoryMapClientGenerated {
    return new StoryMapClientGenerated(this.api, state, this.file)
  }

  protected unread(): StoryMapClientGenerated {
    return StoryMapClientGenerated.named(this.api, this.file)
  }

  protected entryShown(path: string, entry: NodeEntry): ShownEdit {
    return enteredOn(path, entry)
  }

  protected namedNow(map: StoryMapData, saved: (path: string) => string): StoryMapData {
    return namedNow(map, saved)
  }

  get session(): string {
    return this.client.formats.session_file
  }

  get practice(): string {
    return this.shown.practice
  }

  // The story map of the session open in the project: the page with no file to open follows it, so a ticket activated
  // on the board shows its own map on the next read.
  static async inOpenSession(api: CddApi): Promise<StoryMapClient | null> {
    const state = await StoryMapClientGenerated.openInSession(api)
    return state ? new StoryMapClient(api, state) : null
  }

  // A node added through graph.batch with the edit its parent's own generated edits add it with, by its kind, shown
  // where it was added at once, as every edit is. Once the graph answers, the node is drawn at the path the answer's
  // made names, where the file holds it, so the next edit names it there; until then it carries a path of the page's
  // own. A node added ahead of another is put there by its add, one edit; a story's giving to the increment whose lane
  // it was added in is an edit of its own, drawn at once with the add and sent once the add answered (placed), so a
  // refused giving leaves the story shown where the file holds it.
  async added(added: AddingWithout<'read_path'>): Answer {
    const shown: Adding = { ...added, read_path: `adding-${++this.addedSoFar}` }
    const file = this.file
    const answered = (made: NodeReference): ShownEdit => {
      const before = this.places.placedBy(shown.before)
      return (map, saved) => shownAdded(placedAhead({ ...shown, read_path: made.read_path, increment: undefined }, before ? saved(before) : undefined), made.file)(map, saved)
    }
    const add = this.sentAfterTheOthers(shown.read_path, shownAdded(shown, file), () => this.addSent(shown), answered)
    if (shown.increment === undefined) return add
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
  // through the map's own edits. Each but a step goes before the node it was added ahead of, as the graph names it now,
  // and last when that node's own add was refused.
  private addEdit(shown: Adding, parent: string): BatchEdit {
    const before = this.places.placedBy(shown.before) ?? undefined
    if (shown.kind === 'increment') return this.client.edits.newIncrement(shown.name, before)
    if (shown.kind === 'epic') return shown.parent === null ? this.client.edits.newEpic(shown.name, before) : new EpicEdits(this.file, parent).newEpic(shown.name, before)
    if (shown.kind === 'story') return new EpicEdits(this.file, parent).newStory(shown.name, undefined, undefined, before)
    if (shown.kind === 'scenario') return new StoryEdits(this.file, parent).newScenario(shown.name, before)
    if (shown.kind === 'step') return new ScenarioEdits(this.file, parent).newStep(shown.keyword ?? 'given', shown.name)
    return new StepEdits(this.file, parent).newContinuation(shown.keyword ?? 'and', shown.name)
  }

  // The story added as shown given to the increment it was added in: drawn at once, sent once its add answered, and
  // kept drawn once the giving answers. A refused giving reads the map again and fails with AddedButNotPlaced, whose
  // placedAgain is this giving alone, made on the node the add made (made), since the page's own path it was shown at is
  // let go once the page reads a map holding the node.
  private placed(shown: Adding, made?: NodeReference): Answer {
    const placing: ShownEdit = (map, saved) => {
      const increment = this.places.placedBy(shown.increment)
      return increment ? delivered({ file: this.file, read_path: saved(shown.read_path) }, saved(increment))(map, saved) : map
    }
    return this.sentAfterTheOthers(shown.read_path, placing, () => this.placingSent(shown, made), () => placing)
  }

  // The giving of the story added as shown sent; nothing when its add was refused, as the add said so already, or when
  // the increment's own add was refused. Whatever stops the giving, the file holds the story in no increment, so the map
  // is read again.
  private async placingSent(shown: Adding, madeAt?: NodeReference): Promise<void> {
    if (this.places.isRefused(shown.read_path)) return
    const made = this.places.named(madeAt ?? { file: this.file, read_path: shown.read_path })
    if (!madeAt && made.read_path === shown.read_path) return
    const increment = this.places.placedBy(shown.increment)
    if (!increment) return
    try {
      await this.batched([new IncrementEdits(this.file, increment).addStory(made)])
    } catch (failure) {
      await this.show()
      if (!(failure instanceof NotSaved)) throw failure
      throw new AddedButNotPlaced(failure.message, () => this.placed({ ...shown, read_path: made.read_path }, made))
    }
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
    const formats = new FidelitySessionOutputClientGenerated(this.api, this.client.formats)
    return this.edited('', DRAWS_NOTHING, async () => ((await formats.chooseFormat(format, isChosen)) ? this.show() : null))
  }

  // A format that is off, behind or failed written: it writes every change it is missing, and the map answered says
  // where it stands.
  writeFormat(format: string): Answer {
    return this.edited('', DRAWS_NOTHING, () => this.taken(client => client.activateFormat(format)))
  }
}
