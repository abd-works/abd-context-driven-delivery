// Which cards of the story map a page shows open and which lanes and increments it shows folded, each by the node's path,
// never its name, kept by hand in the Stories sub-type (layer 5, logic-is-sub-typed-once): what Stories alone knows of
// them, which lanes an increment unfolds or a focus folds, and unfolding the lanes a node lands in. A presentation only
// draws what is open and folded (web/story_ui/).
//
// The session keeps them (card cb64efdd777e, item 8), so they outlive a reload, another browser and a server restart:
// the cards open as the open nodes of the page story-ui, and the lanes and increments folded as the closed nodes of the
// page story-ui-lanes, since an epic is both a card and a lane, each through the base's PageOpenNodes by the id the graph
// holds the node at. The map's own read answers them (StoryMap.open_in_session's and StoryMap.show's pages_open_nodes),
// so opening the page makes no call more; a change is sent once the person pauses. The Unassigned band is no node, so its
// fold is kept as an entry of the lanes' page that is no node (UNASSIGNED_BAND), by the same PageOpenNodes. A map read by
// its file is shown on pages of its own, which the session names for the file, so its cards and folds are kept apart.
import { useCallback, useEffect, useRef, useState } from 'react'

import { PageOpenNodes, heldOf, type OpenNodesSent, type OpenNodesShared } from '@cdd/harness/graph/open-nodes'
import type { TreeFailed } from '@cdd/harness/graph/tree-reading'

import type { EpicData } from '@practices/stories/web/generated/model/epic'
import type { IncrementData } from '@practices/stories/web/generated/model/increment'
import type { StoryData } from '@practices/stories/web/generated/model/story'
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map'
import { UNASSIGNED_BAND } from '@practices/stories/web/increment-drop'
import { MAP_NODES, everyEpicByPath, foldedForFocus, unfoldedWithIncrement } from '@practices/stories/web/stories-on-the-map'

// Which stories an increment band shows: those it delivers, or for Unassigned those no increment delivers.
export type Delivered = (story: StoryData) => boolean

// The lanes and increments a map shows folded, by path, and whether the band of stories no increment delivers
// (Unassigned, which folds up like an increment in the Increments view) is folded: that band is no node, so it has no
// path among the nodes folded.
export type Folds = { folded: ReadonlySet<string>; unassignedFolded: boolean }

// The cards shown open and the lanes and increments shown folded, by path, and the Unassigned band folded or not; each
// change answers a new one.
export class MapOpened {
  constructor(
    readonly opened: ReadonlySet<string>,
    readonly folded: ReadonlySet<string>,
    readonly isUnassignedFolded: boolean,
  ) {}

  get folds(): Folds {
    return { folded: this.folded, unassignedFolded: this.isUnassignedFolded }
  }

  isOpen(path: string): boolean {
    return this.opened.has(path)
  }

  isFolded(path: string): boolean {
    return this.folded.has(path)
  }

  // Whether every one of paths is open; none of no paths.
  allOpen(paths: string[]): boolean {
    return paths.length > 0 && paths.every(path => this.opened.has(path))
  }

  // path closed when open, else opened with the cards it opens with, such as a story's scenarios.
  toggled(path: string, openedWith: string[]): MapOpened {
    return this.opened.has(path) ? this.closing([path]) : this.opening([path, ...openedWith])
  }

  opening(paths: Iterable<string>): MapOpened {
    return new MapOpened(new Set([...this.opened, ...paths]), this.folded, this.isUnassignedFolded)
  }

  closing(paths: Iterable<string>): MapOpened {
    const closed = new Set(paths)
    return new MapOpened(new Set([...this.opened].filter(path => !closed.has(path))), this.folded, this.isUnassignedFolded)
  }

  closedAll(): MapOpened {
    return new MapOpened(new Set(), this.folded, this.isUnassignedFolded)
  }

  foldToggled(path: string): MapOpened {
    return this.folded.has(path) ? this.unfolding([path]) : this.folding([path])
  }

  folding(paths: Iterable<string>): MapOpened {
    return new MapOpened(this.opened, new Set([...this.folded, ...paths]), this.isUnassignedFolded)
  }

  unfolding(paths: Iterable<string>): MapOpened {
    const unfolded = new Set(paths)
    return new MapOpened(this.opened, new Set([...this.folded].filter(path => !unfolded.has(path))), this.isUnassignedFolded)
  }

  // Expand All: every card and increment unfolded, the Unassigned band unfolded, and every story opened, showing its
  // scenarios while the stages chosen in the guidance panel show them (the person, 2026-12-17 and 2026-12-18).
  everythingShown(cards: string[], increments: IncrementData[], stories: string[]): MapOpened {
    return this.unfolding([...cards, ...increments.map(increment => increment.read_path)]).unfoldingUnassigned().opening(stories)
  }

  // Collapse All: every top epic folded and every card closed.
  everythingFolded(epics: EpicData[]): MapOpened {
    return this.folding(epics.map(epic => epic.read_path)).closedAll()
  }

  // The Unassigned band unfolded, every other fold as it was.
  unfoldingUnassigned(): MapOpened {
    return this.foldingOnly(this.folded, false)
  }

  // Exactly paths folded, everything else unfolded, and the Unassigned band folded or not: how an increment is focused.
  foldingOnly(paths: Iterable<string>, unassignedFolded = this.isUnassignedFolded): MapOpened {
    return new MapOpened(this.opened, new Set(paths), unassignedFolded)
  }

  // The increment id folded when unfolded; else unfolded with each lane of epics holding a story it delivers, since a
  // folded lane hides them.
  incrementToggled(epics: EpicData[], id: string, delivered: Delivered): MapOpened {
    if (!this.folded.has(id)) return this.folding([id])
    return this.unfolding([id, ...unfoldedWithIncrement(epics, delivered)])
  }

  // The increment focused unfolded alone: every other increment, Unassigned among them, folded, and each lane holding none
  // of the stories it delivers, so only its own stories are left to read.
  incrementFocused(epics: EpicData[], increments: IncrementData[], focused: string, delivered: Delivered): MapOpened {
    const others = increments.map(increment => increment.read_path).filter(id => id !== focused)
    return this.foldingOnly(foldedForFocus(epics, others, delivered), true)
  }

  // The Unassigned band folded when unfolded; else unfolded with each lane of epics holding a story it shows, those no
  // increment delivers (delivered), since a folded lane hides them.
  unassignedToggled(epics: EpicData[], delivered: Delivered): MapOpened {
    if (!this.isUnassignedFolded) return this.foldingOnly(this.folded, true)
    const unfolded = this.unfolding(unfoldedWithIncrement(epics, delivered))
    return unfolded.foldingOnly(unfolded.folded, false)
  }

  // The Unassigned band focused, unfolded alone: every increment folded, and each lane holding none of the stories no
  // increment delivers (delivered).
  unassignedFocused(epics: EpicData[], increments: IncrementData[], delivered: Delivered): MapOpened {
    return this.foldingOnly(foldedForFocus(epics, increments.map(increment => increment.read_path), delivered), false)
  }

  // The nodes at paths shown: every folded lane of epics above one of them unfolded, so a node chosen in a pane the Story
  // UI follows is never hidden; every other lane as it was, and the same opened when no lane above them is folded.
  showing(epics: EpicData[], paths: string[]): MapOpened {
    const above = lanesAbove(epics, paths).filter(lane => this.folded.has(lane))
    return above.length ? this.unfolding(above) : this
  }

  // A folded lane of before that holds a node on after it did not hold before, moved or added there by a tool, another
  // page or this one, unfolds with every lane above it, so the node never vanishes from view as if it were deleted. Only a
  // lane before held is compared: a map read for the first time, or a lane new on it, gains nothing.
  landed(before: EpicData[] | null, after: EpicData[]): MapOpened {
    if (!before) return this
    const held = lanesHeld(after)
    const was = lanesHeld(before)
    const gained = [...held].filter(([lane, within]) => this.folded.has(lane) && was.has(lane) && [...within].some(node => !was.get(lane)!.has(node)))
    if (!gained.length) return this
    return this.unfolding([...held].filter(([lane, within]) => gained.some(([folded]) => folded === lane || within.has(folded))).map(([lane]) => lane))
  }
}

// Every epic and sub-epic of epics, at any depth, by path, with the paths of every node it holds.
function lanesHeld(epics: EpicData[]): Map<string, ReadonlySet<string>> {
  return new Map([...everyEpicByPath(epics).values()].map(lane => [lane.read_path, MAP_NODES.within(lane)] as const))
}

// The pages the session keeps a story map's open cards and folded lanes on: an epic is both a card and a lane, so each
// has a page of its own. The map's read names both (StoryMapClient.inOpenSession, StoryMapClient.ofFile), and answers
// them in the order named, under the names the session gives them: a map read by its file is shown on pages named for it.
export const MAP_PAGES = { cards: 'story-ui', lanes: 'story-ui-lanes' } as const

// The folds an earlier Story UI kept in the browser for each map file, carried to the session once and then removed.
// A reader of an old browser's keeping, removed on the refactor's last card (card 05442bf164bf), once every map the
// person opens has been carried over.
export interface FoldsLeftInBrowser {
  // The folds left for file; none when the browser holds none for it.
  read(file: string): Folds | null
  // The folds of file removed from the browser, every other file's left for when it is first read.
  removed(file: string): void
}

const FOLDS_KEY = 'story-map-folds:'
const UNASSIGNED_KEY = 'story-map-unassigned-folded:'

// The folds the Story UI kept in the browser's local storage until the session kept them, by each node's path. Folds that
// are not a list of paths are refused, naming them.
export const FOLDS_LEFT_IN_BROWSER: FoldsLeftInBrowser = {
  read: file => {
    const kept = window.localStorage.getItem(`${FOLDS_KEY}${file}`)
    const unassignedFolded = window.localStorage.getItem(`${UNASSIGNED_KEY}${file}`) === 'folded'
    if (kept === null) return unassignedFolded ? { folded: new Set(), unassignedFolded } : null
    const read: unknown = JSON.parse(kept)
    if (!Array.isArray(read) || !read.every(path => typeof path === 'string')) {
      throw new Error(`The folds kept in the browser as ${FOLDS_KEY}${file} are not a list of node paths: ${kept}`)
    }
    return { folded: new Set(read), unassignedFolded }
  },
  removed: file => {
    window.localStorage.removeItem(`${FOLDS_KEY}${file}`)
    window.localStorage.removeItem(`${UNASSIGNED_KEY}${file}`)
  },
}

// What shares the nodes a story map opened and closed with the panes synced with the Story UI, by their ids, and tells
// it those they opened and closed (card 1a0d457442ba): the page's frame, which hands them to its window of the hub.
export interface OpenedSharing {
  shareOpened(opened: string[], closed: string[]): void
  onOpened(follower: (opened: string[], closed: string[]) => void): () => void
}

// The cards open and the lanes folded on one story map as the session keeps them, each page's through the base's
// PageOpenNodes: taken from the map's read once, and each change after told to the session by the ids of its nodes.
// While the Story UI is synced with other panes, a story or scenario card opened or closed, and an epic or sub-epic lane
// unfolded or folded, is handed to them as that node opened or closed (sharing), with the same pause; an epic card opened
// shows its description and an increment folded hides a band, so neither is a node opened or closed. What the panes
// opened and closed is shown the same way (followed), sent on to neither.
export class MapOpenedKept {
  // The cards' page and the lanes' page, made once the map's read names them.
  #pages: { cards: PageOpenNodes; lanes: PageOpenNodes } | null = null
  // The ids of the map's epics and sub-epics, whose lanes fold, as of the map last read.
  #laneIds: ReadonlySet<string> = new Set()

  constructor(
    private readonly sentTo: () => OpenNodesSent,
    private readonly failed: TreeFailed,
    private readonly pause?: number,
    private readonly sharing?: OpenedSharing,
    private readonly sharePause?: number,
  ) {}

  // was with the cards and folds the session keeps for map's pages laid over it, the first time a read answers them,
  // each page under the name the session answered it by; none when they were taken already or the read named no page.
  // On the first read the session holds nothing for either page, the folds left in the browser for map's file are
  // carried over, the Unassigned band's among them: shown, sent to the session at once, and that file's alone removed
  // from the browser once the session kept them, left there when it refused them or could not be reached. Once the
  // session answered for the map and nothing is carried, whether it held folds or not, that file's copy is removed at
  // once, so folds the person undid never come back from the browser.
  taken(map: StoryMapData, was: MapOpened, left: FoldsLeftInBrowser): MapOpened | null {
    const [cardsHeld, lanesHeld] = map.pages_open_nodes ?? []
    if (!cardsHeld || !lanesHeld || this.#pages) return null
    const pages = { cards: this.#pageOf(cardsHeld.page, id => !this.#laneIds.has(id)), lanes: this.#pageOf(lanesHeld.page, id => this.#laneIds.has(id)) }
    this.#pages = pages
    this.#laneIds = laneIdsOf(map)
    const [cards, lanes] = [heldOf(cardsHeld), heldOf(lanesHeld)]
    pages.cards.answered(cards)
    pages.lanes.answered(lanes)
    const opened = was.opening(MAP_NODES.pathsOf(map, cards.openNodeIds)).folding(MAP_NODES.pathsOf(map, lanes.closedNodeIds))
    const held = opened.foldingOnly(opened.folded, pages.lanes.isEntryClosed(UNASSIGNED_BAND))
    const heldNothing = [cards, lanes].every(page => [page.openNodeIds, page.closedNodeIds, page.openEntries ?? [], page.closedEntries ?? []].every(kept => !kept.length))
    const carried = heldNothing ? left.read(map.file) : null
    if (!carried) {
      left.removed(map.file)
      return held
    }
    pages.lanes.close(MAP_NODES.idsOf(map, carried.folded))
    pages.lanes.entriesClosedNow([], carried.unassignedFolded ? [UNASSIGNED_BAND] : [])
    void pages.lanes.keptNow().then(isKept => isKept && left.removed(map.file))
    const carriedOver = held.folding(carried.folded)
    return carriedOver.foldingOnly(carriedOver.folded, carried.unassignedFolded)
  }

  // A change from before to now on map told to the session, sent once the person pauses: each card opened or closed, and
  // each lane or increment folded or unfolded, by the id the graph holds it at, and the Unassigned band folded or
  // unfolded; nothing before the map's read answered the pages' nodes.
  sent(map: StoryMapData, before: MapOpened, now: MapOpened): void {
    if (!this.#pages) return
    this.#laneIds = laneIdsOf(map)
    const { cards, lanes } = this.#pages
    if (before.opened !== now.opened) cards.openNow(MAP_NODES.idsOf(map, before.opened), MAP_NODES.idsOf(map, now.opened))
    if (before.folded !== now.folded) lanes.closedNow(MAP_NODES.idsOf(map, before.folded), MAP_NODES.idsOf(map, now.folded))
    const unassigned = (opened: MapOpened) => (opened.isUnassignedFolded ? [UNASSIGNED_BAND] : [])
    if (before.isUnassignedFolded !== now.isUnassignedFolded) lanes.entriesClosedNow(unassigned(before), unassigned(now))
  }

  // The change another pane made on map, its nodes opened and closed by their ids, as a change of the cards and folds:
  // a story's or scenario's card opened or closed, an epic's or sub-epic's lane unfolded or folded, and every lane above
  // a card opened unfolded, so the card the other pane opened is never hidden here; shown on each page alone, so it is
  // sent on to neither the session nor the panes. None before the map's read answered the pages.
  followed(map: StoryMapData, opened: string[], closed: string[]): ((was: MapOpened) => MapOpened) | null {
    if (!this.#pages) return null
    this.#laneIds = laneIdsOf(map)
    const lane = (id: string) => this.#laneIds.has(id)
    const card = (id: string) => !lane(id)
    const paths = (ids: string[]) => MAP_NODES.pathsOf(map, ids)
    const cardsOpened = paths(opened.filter(card))
    const lanesUnfolded = [...paths(opened.filter(lane)), ...lanesAbove(map.epics ?? [], cardsOpened)]
    this.#pages.cards.followed(opened.filter(card), closed.filter(card))
    this.#pages.lanes.followed(MAP_NODES.idsOf(map, lanesUnfolded), closed.filter(lane))
    return was => was.opening(cardsOpened).closing(paths(closed.filter(card))).unfolding(lanesUnfolded).folding(paths(closed.filter(lane)))
  }

  // A page whose nodes kept, those it hands on, are handed to the panes synced with the Story UI.
  #pageOf(page: string, handsOn: (id: string) => boolean): PageOpenNodes {
    const sharing = this.sharing
    const handedOn = (opened: string[], closed: string[]) => {
      const [openedOn, closedOn] = [opened.filter(handsOn), closed.filter(handsOn)]
      if (openedOn.length || closedOn.length) sharing?.shareOpened(openedOn, closedOn)
    }
    const shared: OpenNodesShared | null = sharing ? { opened: handedOn } : null
    return new PageOpenNodes(page, this.sentTo, this.failed, this.pause, () => shared, this.sharePause)
  }
}

// The paths of every lane of epics, at any depth, holding one of paths.
function lanesAbove(epics: EpicData[], paths: string[]): string[] {
  return [...lanesHeld(epics)].filter(([, within]) => paths.some(path => within.has(path))).map(([lane]) => lane)
}

// The ids of every epic and sub-epic of map, whose lanes fold.
function laneIdsOf(map: StoryMapData): ReadonlySet<string> {
  return new Set(MAP_NODES.idsOf(map, [...lanesHeld(map.epics ?? []).keys()]))
}

// The story map whose cards are opened and lanes folded: its file, the map as read, and where its open nodes are kept.
export interface MapKept {
  readonly file: string
  readonly shown: StoryMapData
  openNodesSent(): OpenNodesSent
}

const NOTHING_OPEN = new MapOpened(new Set(), new Set(), false)

// The cards open and lanes folded on map, as the session keeps them for its pages, taken from the map's read and each
// change told to the session once the person pauses; with nothing open on a file turned to. The lanes of epics, the whole
// map whatever the scope shown, unfold where a node lands. Failures go to failed. While sharing, the cards and folds
// change with the nodes the panes synced with the Story UI open and close, and hand them theirs.
export function useMapOpened(map: MapKept, epics: EpicData[], failed: TreeFailed, left: FoldsLeftInBrowser = FOLDS_LEFT_IN_BROWSER, pause?: number, sharing?: OpenedSharing) {
  const mapNow = useRef(map)
  mapNow.current = map
  const keptFor = (file: string) => ({ file, opened: NOTHING_OPEN, kept: new MapOpenedKept(() => mapNow.current.openNodesSent(), failed, pause, sharing) })
  const [held, setHeld] = useState(() => keptFor(map.file))
  if (held.file !== map.file) setHeld(keptFor(map.file))
  const change = useCallback((changed: (was: MapOpened) => MapOpened) => setHeld(was => {
    const opened = changed(was.opened)
    return opened === was.opened ? was : { ...was, opened }
  }), [])
  // What the session was last told, so a change is sent once, and what it said on the map's read is never sent back:
  // the change is sent before the read is taken, so the cards and folds taken are never sent as a change.
  const told = useRef(held.opened)
  useEffect(() => {
    if (told.current === held.opened) return
    held.kept.sent(mapNow.current.shown, told.current, held.opened)
    told.current = held.opened
  }, [held])
  useEffect(() => {
    const taken = held.kept.taken(map.shown, held.opened, left)
    if (!taken) return
    told.current = taken
    change(() => taken)
  }, [map.shown, held.kept, held.opened, left, change])
  useEffect(() => sharing?.onOpened((opened, closed) => {
    const followed = held.kept.followed(mapNow.current.shown, opened, closed)
    if (followed) change(followed)
  }), [sharing, held.kept, change])
  const epicsBefore = useRef<EpicData[] | null>(null)
  useEffect(() => {
    const before = epicsBefore.current
    epicsBefore.current = epics
    if (before !== epics) change(was => was.landed(before, epics))
  }, [epics, change])
  return { opened: held.opened, change }
}

export type MapOpenedChange = ReturnType<typeof useMapOpened>['change']
