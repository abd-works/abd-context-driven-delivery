// Which drop on the story map moves which node where, kept by hand in the Stories sub-type (layer 5,
// logic-is-sub-typed-once): the lists of siblings a story, a sub-epic or an epic is dragged among, whether an epic or
// sub-epic dragged may land inside another, and the move a drop on an edge sends. The base's sibling drag (sibling-drag.ts)
// says the edge a drop landed on; a presentation only draws the drag (web/story_ui/drag-visuals.ts). Whether a node may go
// into a list is Python's: each kind's movable_under, generated into NodeKind.movableUnder; that a node never lands on
// itself or under itself is true of every tree (the base's RootNodes.canMoveUnder), and Python refuses it too.
import { insertedBefore, type DropEdge } from '@cdd/harness/graph/sibling-drag'
import { kindOfType } from '@cdd/harness/graph/root-shown-whole'
import type { EpicData } from '@practices/stories/web/generated/model/epic'
import { STORIES_NODE_KINDS } from '@practices/stories/web/generated/stories-node-kinds'
import type { StoryData } from '@practices/stories/web/generated/model/story'
import { MAP_NODES, everyEpicByPath, storiesShown } from '@practices/stories/web/stories-on-the-map'
import type { StoryMapClient } from '@practices/stories/web/story-map-client'

// The kind of node a drag on the story map lifts: one drag is shared by every lane and card, and this tells them apart,
// so a lane of one kind never takes a drag of another passing over it.
export type DragKind = 'epic' | 'sub-epic' | 'story'

// The key of the one list the top epics are dragged among: they have no parent to move between.
export const EPIC_LIST_KEY = '__epics__'

// Whether Python lets a node of type move under one of holderType: the movable_under of its kind's class.
const movesUnder = (type: string, holderType: string): boolean => kindOfType(STORIES_NODE_KINDS, type)?.movableUnder.includes(holderType) ?? false

// A move a drop sends, made on the map the page edits.
export type MapMove = (map: StoryMapClient) => Promise<StoryMapClient | null>

// The drops on epics as the page draws them, at any depth.
export class MapDrops {
  readonly #epicsByPath: Map<string, EpicData>
  readonly #storiesByPath: Map<string, StoryData>

  constructor(private readonly epics: EpicData[]) {
    this.#epicsByPath = everyEpicByPath(epics)
    this.#storiesByPath = new Map(epics.flatMap(storiesShown).map(story => [story.read_path, story] as const))
  }

  // Whether a drag of kind lands in a lane that holds no story yet: only a story does, since a lane's place is for stories.
  landsInEmptyLane(kind: DragKind | null): boolean {
    return kind === 'story'
  }

  // Whether a drag of kind over a lane shows it landing inside the lane: an epic or a sub-epic does, never a story, which
  // lands among the lane's stories.
  landsInside(kind: DragKind | null | undefined): boolean {
    return kind !== 'story'
  }

  // The story at path the page draws; none when it draws none there: the one lookup of a story by its path.
  storyAt(path: string): StoryData | undefined {
    return this.#storiesByPath.get(path)
  }

  // The paths of the stories of the lane at path, which a story is dragged among.
  storyPathsOf(lane: string): string[] {
    return this.#epicsByPath.get(lane)?.stories.map(story => story.read_path) ?? []
  }

  // The paths of the top epics, which an epic is dragged among.
  epicPaths(): string[] {
    return this.epics.map(epic => epic.read_path)
  }

  // The paths of the sub-epics of the epic or sub-epic at path, which a sub-epic is dragged among.
  subEpicPathsOf(holder: string): string[] {
    return this.#epicsByPath.get(holder)?.epics.map(epic => epic.read_path) ?? []
  }

  // Whether the epic or sub-epic at path, dragged, may land inside holder, last under it: one Python lets move under
  // holder's kind, never on itself or an epic under it; a story lands among a lane's stories, never inside it.
  acceptsInside(path: string | null, holder: EpicData): boolean {
    const dragged = this.#epicsByPath.get(path ?? '')
    return dragged ? movesUnder(dragged.type, holder.type) && MAP_NODES.canMoveUnder(dragged, holder) : false
  }

  // The move a drop of the node of kind at path on edge sends; none when the drop names no node the page draws. A story
  // goes into the lane's stories, before the one the edge names, else last; an epic or sub-epic dropped last inside an
  // epic or sub-epic becomes its last sub-epic; a sub-epic goes among the holder's sub-epics; an epic among the top epics.
  moveOf(kind: DragKind, path: string, edge: DropEdge): MapMove | undefined {
    const holder = this.#epicsByPath.get(edge.listKey)
    if (kind === 'story') return this.#movedInto(holder, holder?.stories ?? [], this.#storiesByPath.get(path), edge.beforeId)
    if (edge.listKey !== EPIC_LIST_KEY && edge.beforeId === null) return this.#movedUnder(path, edge.listKey)
    if (kind === 'sub-epic') return this.#movedInto(holder, holder?.epics ?? [], this.#epicsByPath.get(path), edge.beforeId)
    const order = insertedBefore(this.epicPaths(), path, edge.beforeId)
    return map => map.reorder(this.epics, order)
  }

  // dragged goes into the list of holder, among siblings, before the node that follows it once dropped on the edge before
  // names, else last; none when Python lets it move under no node of holder's kind.
  #movedInto(holder: EpicData | undefined, siblings: (EpicData | StoryData)[], dragged: EpicData | StoryData | undefined, before: string | null): MapMove | undefined {
    if (!dragged || !holder || !movesUnder(dragged.type, holder.type)) return undefined
    const order = insertedBefore(siblings.map(each => each.read_path), dragged.read_path, before)
    const next = siblings.find(each => each.read_path === order[order.indexOf(dragged.read_path) + 1])
    return map => map.moveInto(dragged, siblings, next)
  }

  #movedUnder(path: string, holderPath: string): MapMove | undefined {
    const dragged = this.#epicsByPath.get(path)
    const holder = this.#epicsByPath.get(holderPath)
    return dragged && holder && this.acceptsInside(path, holder) ? map => map.moveUnder(dragged, holder) : undefined
  }
}
