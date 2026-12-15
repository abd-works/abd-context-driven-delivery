import type { CddApi } from '@cdd/cdd-shared'
import { EpicClientGenerated } from '@cdd/practices/stories/model/epic'
import { StoryMapClientGenerated, type StoryMapData } from '@cdd/practices/stories/model/story-map'
import { FidelitySessionOutputClientGenerated } from '@cdd/space/session/practices/fidelity-session-output'

import { BEING_NAMED, EpicOnPage, IncrementOnPage, addedBefore, addedIn, shownAdding, type Adding, type Answer, type StoryNodeOnPage, type StoryOnPage } from './story-map-nodes'
import { added as addedTo, delivered, type ShownEdit } from './story-map-shown-edits'

type Edit = Promise<StoryMapData | null>

// The story map the Story UI shows: the one the Python story model holds in its file, which every edit changes through
// that node's own tool and answers again. The map holds its nodes, made once from each answer, each knowing its kind
// and its own edits (story-map-nodes.ts); what only the page knows is here: the part of the map a ticket's scope shows,
// and how a drag the views report as a new order becomes one move before a sibling.
export class StoryMapClient extends StoryMapClientGenerated {
  private made: { state: StoryMapData; epics: EpicOnPage[]; increments: IncrementOnPage[] } | null = null
  // Each edit made on the page whose save has not answered yet, in the order made: the page draws the map last answered
  // with each of them made on it, so an edit shows the moment it is made and stays shown whatever the page reads
  // meanwhile (story-map-shown-edits.ts).
  private readonly shownEdits: ShownEdit[] = []
  // The path of the node each edit still saving was made on, once for each such edit.
  private readonly saving: string[] = []
  // The saves sent so far, one after another: an edit made while others still save goes to the server once they have
  // answered, in the order made, so each is made on the file as the one before it left it and none is refused for
  // meeting another's change.
  private sending: Promise<unknown> = Promise.resolve()
  private addedSoFar = 0
  // The path the file gives each node an add's save makes, by the path the page shows it with until the add
  // answers: null once the add is refused. An edit made on a node still being added waits on it.
  private readonly addedAs = new Map<string, Promise<string | null>>()
  // The path the file gave each node added, by the path the page showed it with while its add saved, so an
  // edit shown on it then is shown on the node the answered map holds.
  private readonly savedAs = new Map<string, string>()
  // The new node the person is naming, shown where its add puts it with nothing sent yet: the edit that places it, and
  // the add that sends it under the name typed. One at a time; a second add pressed takes its place.
  private beingNamed: { shown: ShownEdit; add: (name: string) => Answer } | null = null
  // While an add is begun, what it would add is kept here rather than sent.
  private keptUnsent: ((added: Omit<Adding, 'read_path'>) => void) | null = null

  // Whether an edit's save on the node at path is still running.
  isSaving(path: string): boolean {
    return this.saving.includes(path)
  }

  // Whether any edit made on the page is still waiting to save or saving.
  get isSavingAny(): boolean {
    return this.saving.length > 0
  }

  // The one way every edit on the page is made, whatever its node and kind: shown made on the map the page draws at
  // once, kept shown while save waits for the edits made before it and runs, then dropped once save answers, since the map it answers holds the edit; a
  // refused save answers null and the page shows the map as it was, its failure shown by the page (useStoryMapEdit).
  // settled is told the answer before the edit is dropped.
  async edited(path: string, shown: ShownEdit, save: () => Answer, settled: (answered: StoryMapClient | null) => void = () => {}): Answer {
    this.shownEdits.push(shown)
    this.saving.push(path)
    this.made = null
    let answered: StoryMapClient | null = null
    const sent = this.sending.then(save)
    this.sending = sent.catch(() => null)
    try {
      answered = await sent
      return answered
    } finally {
      settled(answered)
      this.shownEdits.splice(this.shownEdits.indexOf(shown), 1)
      this.saving.splice(this.saving.indexOf(path), 1)
      this.made = null
    }
  }

  // The path a node is shown with now: the one its file gave it, for a node the page showed as being added.
  private readonly saved = (path: string): string => this.savedAs.get(path) ?? path

  // made on the node the page shows at path: at once for a node saved, and for one still being added once its add
  // answers, under the path its file gave it; an edit on a node whose add was refused goes with the add, answering
  // null.
  afterAdded<Made>(path: string, made: (saved: string) => Promise<Made | null>): Promise<Made | null> {
    const adding = this.addedAs.get(path)
    return adding ? adding.then(saved => (saved ? made(saved) : null)) : made(path)
  }

  // A node added, shown where it was added at once, as every edit is (edited). The node shown carries a path of the
  // page's own until the map answered names the one its file gives it; an edit made on it before then waits for the
  // answer and goes out under the path its file gave it.
  async added(added: Omit<Adding, 'read_path'>, save: () => Answer): Answer {
    if (this.keptUnsent) {
      this.keptUnsent(added)
      return null
    }
    const shown: Adding = { ...added, read_path: `adding-${++this.addedSoFar}` }
    const shownBefore = this.toJSON()
    let identified: (saved: string | null) => void = () => {}
    this.addedAs.set(shown.read_path, new Promise(resolve => { identified = resolve }))
    const placed = this.shownAdded(shown, shownBefore.file)
    return this.edited(shown.read_path, placed, () => this.afterAdded(shown.parent ?? '', save), answered => {
      const saved = answered ? addedIn(answered.toJSON(), { ...shown, parent: shown.parent && this.saved(shown.parent) }, shownBefore) : null
      if (saved) this.savedAs.set(shown.read_path, saved)
      identified(saved)
    })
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
    const placed = addedTo(shownAdding(shown, file), shown.parent, shown.before)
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
    this.changed(this.toJSON())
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

  // The story at path, under an epic at any depth; none when the map holds no story there. A story has the same path on
  // every file the knowledge graph reads it from, so a scenarios file's map finds the story the story map shows.
  storyAt(path: string): StoryOnPage | undefined {
    return this.epicsOnPage.flatMap(epic => epic.storiesShown).find(story => story.id === path)
  }

  // The epics the page shows: scoped, only the part the session's ticket covers (its `scope`, each story it links and
  // each epic above one, as the graph's filter keeps them) when the session names any of its stories, each part still
  // edited through its own node; else every epic.
  epicsShown(scoped: boolean): EpicOnPage[] {
    const scope = new Set(this.scope.map(story => story.read_path))
    return scoped && scope.size ? this.epicsOnPage.flatMap(epic => epic.within(scope) ?? []) : this.epicsOnPage
  }

  // A new epic, placed before the epic before names, else last.
  addEpic(name: string, before?: EpicOnPage): Answer {
    return this.added({ parent: null, kind: 'epic', name, before: before?.id }, () => addedBefore(this, this.newEpic(name).then(map => map?.toJSON() ?? null), answered => answered.epics.at(-1), before, added => EpicClientGenerated.named(this.api, added.file, added.read_path)))
  }

  // A new increment, shown last at once.
  addIncrement(name: string): Answer {
    return this.added({ parent: null, kind: 'increment', name }, () => this.answerTo(this.newIncrement(name).then(map => map?.toJSON() ?? null)))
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
    const state = this.toJSON()
    if (this.made?.state !== state) {
      const edits = this.beingNamed ? [...this.shownEdits, this.beingNamed.shown] : this.shownEdits
      const shown = edits.reduce((map, edit) => edit(map, this.saved), state)
      this.made = { state, epics: shown.epics.map(epic => EpicOnPage.of(this, epic)), increments: shown.increments.map(increment => new IncrementOnPage(this, increment)) }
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
