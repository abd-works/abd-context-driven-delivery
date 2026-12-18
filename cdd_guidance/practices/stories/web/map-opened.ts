// Which cards of the story map a page shows open and which lanes and increments it shows folded, each by the node's path,
// never its name, kept by hand in the Stories sub-type (layer 5, logic-is-sub-typed-once): what Stories alone knows of
// them, which lanes an increment unfolds or a focus folds, and unfolding the lanes a node lands in. A presentation only
// draws what is open and folded (web/story_ui/).
//
// Waits on the base and Python (card 1fdf43015170, F2): the folds are kept in the browser for each map file until the
// session keeps them as a page's open nodes (OpenNodes, graph_nodes_shown) answered with the map's read, which needs (1)
// the base's OpenNodesShown over any tree, not only explorer trees, (2) OpenNodes keeping the nodes a page shows closed
// where it shows them open by default, as a lane is, and (3) the story map's read answering the page's kept open nodes,
// so opening the page makes no call more. Then foldsKeptInBrowser goes, and the folds it holds are sent once as the
// page's closed nodes and removed.
import { useCallback, useEffect, useRef, useState } from 'react'

import type { EpicData } from '@practices/stories/web/generated/model/epic'
import type { IncrementData } from '@practices/stories/web/generated/model/increment'
import type { StoryData } from '@practices/stories/web/generated/model/story'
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

  // Expand All: every card and increment unfolded, the Unassigned band unfolded, and every story opened with its
  // scenarios, whether or not Show Scenarios is on (the person, 2026-12-17).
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

// Where the folds of one story map file are kept between visits.
export interface FoldsKept {
  read(): Folds
  keep(folds: Folds): void
}

const foldsStorageKey = (file: string) => `story-map-folds:${file}`
const unassignedStorageKey = (file: string) => `story-map-unassigned-folded:${file}`

// The folds of file kept in the browser, by each node's path, so a refresh shows the map folded as the person left it and
// a node renamed since keeps its fold. Folds that are not a list of paths are refused, naming them.
// The Unassigned band's fold is kept beside them, under a key of its own.
export function foldsKeptInBrowser(file: string): FoldsKept {
  const key = foldsStorageKey(file)
  const paths = (): ReadonlySet<string> => {
    const kept = window.localStorage.getItem(key)
    if (kept === null) return new Set()
    const read: unknown = JSON.parse(kept)
    if (!Array.isArray(read) || !read.every(path => typeof path === 'string')) {
      throw new Error(`The folds kept in the browser as ${key} are not a list of node paths: ${kept}`)
    }
    return new Set(read)
  }
  return {
    read: () => ({ folded: paths(), unassignedFolded: window.localStorage.getItem(unassignedStorageKey(file)) === 'folded' }),
    keep: folds => {
      window.localStorage.setItem(key, JSON.stringify([...folds.folded]))
      if (folds.unassignedFolded) window.localStorage.setItem(unassignedStorageKey(file), 'folded')
      else window.localStorage.removeItem(unassignedStorageKey(file))
    },
  }
}

const openedWith = (opened: ReadonlySet<string>, folds: Folds): MapOpened => new MapOpened(opened, folds.folded, folds.unassignedFolded)

// The cards open and lanes folded on the map of file, the folds read from where they are kept when the page opens or turns
// to another file, with no card open on the file turned to, and kept there after each change; the lanes of epics, the
// whole map whatever the scope shown, unfold where a node lands.
export function useMapOpened(file: string, epics: EpicData[], keptFor: (file: string) => FoldsKept = foldsKeptInBrowser) {
  const [held, setHeld] = useState(() => ({ file, opened: openedWith(new Set(), keptFor(file).read()) }))
  if (held.file !== file) setHeld({ file, opened: openedWith(new Set(), keptFor(file).read()) })
  const keptFolds = useRef(held.opened.folds)
  useEffect(() => {
    const folds = held.opened.folds
    if (keptFolds.current.folded === folds.folded && keptFolds.current.unassignedFolded === folds.unassignedFolded) return
    keptFolds.current = folds
    keptFor(held.file).keep(folds)
  }, [held, keptFor])
  const change = useCallback((changed: (was: MapOpened) => MapOpened) => setHeld(was => {
    const opened = changed(was.opened)
    return opened === was.opened ? was : { file: was.file, opened }
  }), [])
  const epicsBefore = useRef<EpicData[] | null>(null)
  useEffect(() => {
    const before = epicsBefore.current
    epicsBefore.current = epics
    if (before !== epics) change(was => was.landed(before, epics))
  }, [epics, change])
  return { opened: held.opened, change }
}

export type MapOpenedChange = ReturnType<typeof useMapOpened>['change']
