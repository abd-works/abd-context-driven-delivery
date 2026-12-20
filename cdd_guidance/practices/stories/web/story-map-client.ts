import type { BatchEdit, CddApi } from '@cdd/cdd-shared'
import type { ChildKind, NodeKind } from '@cdd/cdd-node-kinds'
import { EpicEdits, type EpicData } from '@practices/stories/web/generated/model/epic'
import { epicKind } from '@practices/stories/web/generated/model/epic-views'
import { IncrementEdits, type IncrementData } from '@practices/stories/web/generated/model/increment'
import { StoryMapClientGenerated, type StoryMapData } from '@practices/stories/web/generated/model/story-map'
import { STORIES_NODE_KINDS } from '@practices/stories/web/generated/stories-node-kinds'
import { MAP_NODES, childKindOf, delivered, typeUnder, enteredOn, shownAdded, shownMade, type Adding, type AddingWithout, type NewNode, type ShownEdit } from '@practices/stories/web/stories-on-the-map'

import { BEING_NAMED, type NodeEntry, type NodeReference } from '@cdd/harness/graph/node-view'
import { NotSaved, RootShownWhole, type MadeNode, type NamesNewNodes, type NodeHeldNow, type NodeOfType, type Side } from '@cdd/harness/graph/root-shown-whole'
import type { HeldNode } from '@cdd/harness/graph/root-nodes'
import type { OpenNodesSent } from '@cdd/harness/graph/open-nodes'
import type { EditsMadeOnPage } from '@cdd/harness/graph/root-reading'
import { SessionClientGenerated } from '../../../../space/session/web/generated/session'
import { MAP_PAGES } from '@practices/stories/web/map-opened'

// What an edit of the map answers: the map once its edit is made, or null when it was refused.
export type Answer = Promise<StoryMapClient | null>

// A story added whose giving to the increment it was added in was refused: the file holds it where its add put it,
// where the page shows it, and placedAgain sends only that giving again, which is repeated in place of the add once the
// server answers, so the story is never added twice. Every add puts its node in place itself (card 5257b958bc64, B7).
export class AddedButNotPlaced extends Error {
  constructor(
    reason: string,
    readonly placedAgain: () => Answer,
  ) {
    super(`Added, but giving it to the increment failed: ${reason}`)
  }
}

// The story map every Stories page shows whole, as the Story UI does: the root the base shows whole (RootShownWhole),
// read and sent as every root is, with what only a story map has, kept once in the Stories sub-type: its generated
// client, its kinds of node, how an entry, a move and a new node are drawn on its data (web/stories-on-the-map.ts), each
// kind's add, an epic's move under another, and an increment's giving and taking back of a story. Moving a node among
// its siblings, the formats and the naming of a new node are the base's.
export class StoryMapClient extends RootShownWhole<StoryMapData, StoryMapClientGenerated> implements NamesNewNodes<NewNode, StoryMapData> {
  constructor(api: CddApi, state: StoryMapData | null = null, file: string = state?.file ?? '', editsMade?: EditsMadeOnPage) {
    super(api, state, file, editsMade)
  }

  protected clientOf(state: StoryMapData | null): StoryMapClientGenerated {
    return new StoryMapClientGenerated(this.api, state, this.file)
  }

  protected unread(): StoryMapClientGenerated {
    return StoryMapClientGenerated.named(this.api, this.file)
  }

  protected get kinds(): NodeKind[] {
    return STORIES_NODE_KINDS
  }

  protected movedBeside(path: string, other: string, side: Side): ShownEdit {
    return MAP_NODES.movedBeside(path, other, side)
  }

  protected heldNow(node: NodeHeldNow): ShownEdit {
    return MAP_NODES.heldNow(node)
  }

  protected entryShown(path: string, entry: NodeEntry): ShownEdit {
    return enteredOn(path, entry)
  }

  protected namedNow(map: StoryMapData, saved: (path: string) => string): StoryMapData {
    return MAP_NODES.namedNow(map, saved)
  }

  // The epic or sub-epic nearest above the node at path that the map holds, which its own read answers with every epic
  // and story under it; none for an epic or an increment at the map's top, whose place among the others no epic's read
  // says.
  protected partHolding(map: StoryMapData, path: string): NodeOfType | null {
    const above = path.split('/').slice(0, -1).map((_, at, parts) => parts.slice(0, at + 1).join('/')).reverse()
    for (const each of above) {
      const held = MAP_NODES.found(map, each)
      if (held && epicKind.nodeTypes.includes(String(held.type))) return held as unknown as NodeOfType
    }
    return null
  }

  protected partPut(path: string, part: unknown | null): ShownEdit {
    return part === null ? MAP_NODES.removed(path) : MAP_NODES.changed(path, () => part as HeldNode)
  }

  get session(): string {
    return this.client.formats.session_file
  }

  get practice(): string {
    return this.shown.practice
  }

  // Where the session keeps the nodes the map's pages show open (MapOpenedKept): the session the map's formats are chosen in.
  openNodesSent(): OpenNodesSent {
    return SessionClientGenerated.named(this.api, this.session)
  }

  // The story map of the session open in the project: the page with no file to open follows it, so a ticket activated
  // on the board shows its own map on the next read. The read names the pages the map's cards and lanes are shown on, so
  // it answers the cards open and the lanes folded with the map, and opening the page makes no call more.
  static async inOpenSession(api: CddApi): Promise<StoryMapClient | null> {
    const state = await StoryMapClientGenerated.openInSession(api, [MAP_PAGES.cards, MAP_PAGES.lanes])
    return state ? new StoryMapClient(api, state) : null
  }

  // The story map in file, the one a page's link names. The read names the pages the map's cards and lanes are shown on,
  // which for a map read by its file are pages of its own, named for the file by the session, so it answers the cards
  // open and the lanes folded on that file with the map, and opening the page makes no call more.
  static async ofFile(api: CddApi, file: string): Promise<StoryMapClient | null> {
    const shown = await StoryMapClientGenerated.named(api, file).show([MAP_PAGES.cards, MAP_PAGES.lanes])
    return shown ? new StoryMapClient(api, shown.toJSON(), file) : null
  }

  // A node added through graph.batch with the edit its parent's own generated edits add it with, by its kind, shown
  // where it was added at once, as every edit is, and drawn where the graph's answer names it, from Python's own read of
  // the node made (the base's addedAs, web/stories-on-the-map.ts shownMade). A
  // story's giving to the increment whose lane it was added in is an edit of its own, drawn at once with the add and sent
  // once the add answered (placed), so a refused giving leaves the story shown where the file holds it.
  async added(added: AddingWithout<'read_path'>): Answer {
    const shown: Adding = { ...added, read_path: this.addingPath() }
    const child = this.childAdded(shown)
    const made = (node: MadeNode, before: string | undefined) => shownMade(shown, node, before)
    const add = this.addedAs(shown, shownAdded(shown, this.file), made, (parent, before) => child.edit({ file: this.file, read_path: parent }, shown.name, before))
    if (shown.increment === undefined) return add
    const [answer] = await Promise.all([add, this.placed(shown)])
    return answer
  }

  // The new node being named drawn where its add puts it, with no name and nothing sent.
  beingNamed(node: NewNode): ShownEdit {
    return shownAdded({ ...node, name: '', read_path: BEING_NAMED }, this.file)
  }

  // The new node named added, with the name typed, or the name its parent's kind gives a new one of its kind (Python's).
  namedAdded(node: NewNode, name: string): Answer {
    return this.added({ ...node, name: name || this.childAdded(node).newName })
  }

  // The child kind the parent node adds node as, as the parent's generated kind declares it (childKindOf), the map's own
  // for one added at its top: its edit adds it under the parent as the graph names it now, each but a step before the
  // node at before, the one it was added ahead of, and last when that node's own add was refused; a step's add takes no
  // place.
  private childAdded(node: NewNode): ChildKind {
    const parentType = typeUnder(this.shown, node.parent)
    if (!parentType) throw new Error(`The map holds no node at ${node.parent} to add a ${node.kind} under.`)
    return childKindOf(node, parentType)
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

  // epic moved, with every node under it, to be the last sub-epic of parent, which may hold none yet: shown there at
  // once, and saved as one move naming parent.
  moveUnder(epic: EpicData, parent: EpicData): Answer {
    return this.moved(epic.read_path, MAP_NODES.movedUnder(epic.read_path, parent.read_path), [named => new EpicEdits(named(epic).file, named(epic).read_path).moveUnder(named(parent))])
  }

  // story given to increment, leaving the increment that delivered it, as the story model keeps it in one at most:
  // moved into the increment's lane through graph.batch with the increment's own edit.
  deliver(increment: IncrementData, story: NodeReference): Answer {
    return this.moved(story.read_path, delivered(story, increment.read_path), [named => new IncrementEdits(named(increment).file, named(increment).read_path).addStory(named(story))])
  }

  stopDelivering(increment: IncrementData, story: NodeReference): Answer {
    return this.moved(story.read_path, delivered(story, null), [named => new IncrementEdits(named(increment).file, named(increment).read_path).removeStory(named(story))])
  }
}
