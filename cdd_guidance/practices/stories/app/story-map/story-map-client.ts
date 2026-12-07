import type { CddApi } from '@cdd/cdd-shared'
import { EpicClientGenerated } from '@cdd/practices/stories/model/epic'
import { StoryMapClientGenerated, type StoryMapData } from '@cdd/practices/stories/model/story-map'
import { FidelitySessionOutputClientGenerated } from '@cdd/space/session/practices/fidelity-session-output'

import { EpicOnPage, IncrementOnPage, addedBefore, addedIn, withAdding, withAddingIncrements, type Adding, type Answer, type StoryNodeOnPage } from './story-map-nodes'

type Edit = Promise<StoryMapData | null>

// The story map the Story UI shows: the one the Python story model holds in its file, which every edit changes through
// that node's own tool and answers again. The map holds its nodes, made once from each answer, each knowing its kind
// and its own edits (story-map-nodes.ts); what only the page knows is here: the part of the map a ticket's scope shows,
// and how a drag the views report as a new order becomes one move before a sibling.
export class StoryMapClient extends StoryMapClientGenerated {
  private made: { state: StoryMapData; epics: EpicOnPage[]; increments: IncrementOnPage[] } | null = null
  // The increment each story dropped on one is shown in while its save runs, by the story's identity: the increment's
  // identity, or null for a story taken out of every increment. A save reads the whole map back before it answers, so
  // the drop shows at once instead of when the answer arrives.
  private readonly delivering = new Map<string, string | null>()
  // The identity of each node a Delete's save is removing, shown off the page until the save answers.
  private readonly removing = new Set<string>()
  // The name and the description each node renamed or described is shown with while its save runs, by its identity.
  private readonly naming = new Map<string, string>()
  private readonly describing = new Map<string, string>()
  // The order increments are shown in while a drop's save moves one, each by its identity; null while none moves.
  private incrementsMoving: string[] | null = null
  // Each epic, sub-epic or story an add's save is making, shown where it was added until the save answers.
  private readonly adding: Adding[] = []
  private addedSoFar = 0
  // The identity the file gives each node an add's save makes, by the identity the page shows it with until the add
  // answers: null once the add is refused. An edit made on a node still being added waits on it.
  private readonly addedAs = new Map<string, Promise<string | null>>()

  // The increment a story is shown in while a drop's save runs: its identity, null for none, undefined for a story
  // no save is moving.
  deliveringTo(story: string): string | null | undefined {
    return this.delivering.has(story) ? this.delivering.get(story)! : undefined
  }

  isSavingDelivery(story: string): boolean {
    return this.delivering.has(story)
  }

  // A story moved to increment, or out of every increment, shown there until edit answers; a failed edit shows it
  // where it was again.
  async delivered(story: string, increment: string | null, edit: Edit): Answer {
    this.delivering.set(story, increment)
    try {
      return await this.answerTo(edit)
    } finally {
      this.delivering.delete(story)
    }
  }

  // Whether a Delete's save is removing the node carrying identity, so the page no longer shows it.
  isRemoving(identity: string): boolean {
    return this.removing.has(identity)
  }

  // A node removed, taken off the page until edit answers; a failed edit shows it again.
  removed(identity: string, edit: Edit): Answer {
    return this.heldWhileSaving(identity, each => { this.removing.add(each); this.made = null }, each => { this.removing.delete(each); this.made = null }, edit)
  }

  // The name the node carrying identity is shown with while its rename saves; undefined for a node none renames.
  nameWhileSaving(identity: string): string | undefined {
    return this.naming.get(identity)
  }

  // The description the node carrying identity is shown with while its edit saves; undefined for a node none edits.
  descriptionWhileSaving(identity: string): string | undefined {
    return this.describing.get(identity)
  }

  // A node renamed, shown under name until edit answers; a failed edit shows it under its old name again.
  renamed(identity: string, name: string, edit: Edit): Answer {
    return this.shownWhileSaving(this.naming, identity, name, edit)
  }

  // A node described, shown with description until edit answers; a failed edit shows its old description again.
  described(identity: string, description: string, edit: Edit): Answer {
    return this.shownWhileSaving(this.describing, identity, description, edit)
  }

  private shownWhileSaving(shown: Map<string, string>, identity: string, value: string, edit: Edit): Answer {
    return this.heldWhileSaving(identity, each => shown.set(each, value), each => shown.delete(each), edit)
  }

  // An edit on the node shown as identity, held by hold until edit answers and then released: under identity, and for
  // a node still being added under the identity its file gave it too, once its add answers, so the page keeps showing
  // the edit on the node the answered map holds.
  private async heldWhileSaving(identity: string, hold: (held: string) => void, release: (held: string) => void, edit: Edit): Answer {
    const held = [identity]
    hold(identity)
    void this.addedAs.get(identity)?.then(saved => {
      if (saved) held.push(saved)
      if (saved) hold(saved)
    })
    try {
      return await this.answerTo(edit)
    } finally {
      held.forEach(release)
    }
  }

  // made on the node the page shows as identity: at once for a node saved, and for one still being added once its add
  // answers, under the identity its file gave it; an edit on a node whose add was refused goes with the add, answering
  // null.
  afterAdded<Made>(identity: string, made: (saved: string) => Promise<Made | null>): Promise<Made | null> {
    const adding = this.addedAs.get(identity)
    return adding ? adding.then(saved => (saved ? made(saved) : null)) : made(identity)
  }

  // The epics or the stories being added under the epic carrying parent, or at the top of the map for null.
  addingUnder(parent: string | null, kind: Adding['kind']): Adding[] {
    return this.adding.filter(each => each.parent === parent && each.kind === kind)
  }

  // A node added, shown where it was added until save answers; a failed save takes it off again. The node shown
  // carries an identity of the page's own until the map answered names the one its file gives it.
  // An edit made on it before then waits for the answer and goes out under the identity its file gave it.
  async added(added: Omit<Adding, 'identity'>, save: () => Answer): Answer {
    const shown: Adding = { ...added, identity: `adding-${++this.addedSoFar}` }
    const shownBefore = this.toJSON()
    let identified: (saved: string | null) => void = () => {}
    this.addedAs.set(shown.identity, new Promise(resolve => { identified = resolve }))
    this.adding.push(shown)
    this.made = null
    let answered: StoryMapClient | null = null
    try {
      answered = await save()
      return answered
    } finally {
      this.identify(shown, answered ? addedIn(answered.toJSON(), shown, shownBefore) : null, identified)
    }
  }

  // The node shown being added named by saved, the identity its file gave it, or null when its add was refused: the
  // edits waiting on it go out, a node added under it is shown under it still, and it is shown as the map answered it.
  private identify(shown: Adding, saved: string | null, identified: (saved: string | null) => void): void {
    identified(saved)
    for (const child of this.adding) if (child.parent === shown.identity && saved) child.parent = saved
    this.adding.splice(this.adding.indexOf(shown), 1)
    this.made = null
  }

  // The story map of the session open in the project: the page with no file to open follows it, so a ticket activated
  // on the board shows its own map on the next read.
  static async inOpenSession(api: CddApi): Promise<StoryMapClient | null> {
    const state = await StoryMapClientGenerated.openInSession(api)
    return state ? new StoryMapClient(api, state) : null
  }

  // The map another client of the same file read, taken on here, so the views holding this client draw it. A read the
  // same as the map shown is not drawn again: the page reads every two seconds, and drawing a large map again each time
  // keeps the page too busy to follow what the person types.
  takeOn(read: StoryMapClientGenerated): this {
    const state = read.toJSON()
    return JSON.stringify(state) === JSON.stringify(this.toJSON()) ? this : this.changed(state)
  }

  // The answer an edit gives is the whole map as its file now holds it; a failed edit keeps the map as it was.
  async answerTo(edit: Edit): Answer {
    const state = await edit
    return state ? this.changed(state) : null
  }

  // The epics of the map as nodes, each with its rows and their stories, made once from each answer.
  get epicsOnPage(): EpicOnPage[] {
    return this.nodes().epics
  }

  get incrementsOnPage(): IncrementOnPage[] {
    return this.nodes().increments
  }

  // The epics the page shows: scoped, only the part the session's ticket covers (its `scope`, each story it links and
  // each epic above one, as the graph's filter keeps them) when the session names any of its stories, each part still
  // edited through its own node; else every epic.
  epicsShown(scoped: boolean): EpicOnPage[] {
    const scope = new Set(this.scope.map(story => story.identity))
    return scoped && scope.size ? this.epicsOnPage.flatMap(epic => epic.within(scope) ?? []) : this.epicsOnPage
  }

  // A new epic, placed before the epic before names, else last.
  addEpic(name: string, before?: EpicOnPage): Answer {
    return this.added({ parent: null, kind: 'epic', name, before: before?.id }, () => addedBefore(this, this.newEpic(name).then(map => map?.toJSON() ?? null), answered => answered.epics.at(-1), before, added => EpicClientGenerated.named(this.api, added.file, added.identity)))
  }

  // A new increment, shown last at once.
  addIncrement(name: string): Answer {
    return this.added({ parent: null, kind: 'increment', name }, () => this.answerTo(this.newIncrement(name).then(map => map?.toJSON() ?? null)))
  }

  // A drag reports the order the siblings take: the node dropped goes before the one now after it. Dropped last, every
  // sibling it passed goes before it in turn, since a node moves only before another.
  // Increments reordered show in their new order at once, as a dropped epic or story does, until the save answers.
  async reorder(siblings: StoryNodeOnPage[], order: string[]): Answer {
    if (!siblings.some(node => node instanceof IncrementOnPage)) return this.reordered(siblings, order)
    this.incrementsMoving = order
    this.made = null
    try {
      return await this.reordered(siblings, order)
    } finally {
      this.incrementsMoving = null
      this.made = null
    }
  }

  private async reordered(siblings: StoryNodeOnPage[], order: string[]): Answer {
    const before = siblings.map(node => node.id)
    const byId = new Map(siblings.map(node => [node.id, node]))
    const without = (nodes: string[], node: string) => nodes.filter(each => each !== node).join('\n')
    const moved = byId.get(order.find((node, index) => node !== before[index] && without(before, node) === without(order, node)) ?? '')
    if (!moved) return this
    const next = byId.get(order[order.indexOf(moved.id) + 1] ?? '')
    if (next) return moved.moveBefore(next)
    let answered: StoryMapClient | null = this
    for (const passed of before.slice(before.indexOf(moved.id) + 1)) answered = await byId.get(passed)!.moveBefore(moved)
    return answered
  }

  // The nodes made from the answer the map holds now, made again only once another answer arrives.
  private nodes(): { epics: EpicOnPage[]; increments: IncrementOnPage[] } {
    const state = this.toJSON()
    if (this.made?.state !== state) {
      const shown = withAdding(state.epics.filter(epic => !this.isRemoving(epic.identity)), this.addingUnder(null, 'epic'), state.file)
      const increments = withAddingIncrements(state.increments.filter(increment => !this.isRemoving(increment.identity)), this.addingUnder(null, 'increment'), state.file).map(increment => new IncrementOnPage(this, increment))
      const moving = this.incrementsMoving
      this.made = { state, epics: shown.map(epic => EpicOnPage.of(this, epic)), increments: moving ? increments.sort((one, other) => moving.indexOf(one.id) - moving.indexOf(other.id)) : increments }
    }
    return this.made
  }

  // A format turned on or off here is the session's choice for the fidelity, the one the chat bar's chips show, and the
  // next edit renders to it.
  async chooseFormat(format: string, isChosen: boolean): Promise<this | null> {
    const formats = new FidelitySessionOutputClientGenerated(this.api, this.formats)
    return (await formats.chooseFormat(format, isChosen)) ? this.show() : null
  }
}
