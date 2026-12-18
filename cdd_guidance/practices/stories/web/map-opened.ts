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
import { everyEpicByPath, foldedForFocus, idsWithin, unfoldedWithIncrement } from '@practices/stories/web/stories-on-the-map'

// The fold key of the band of stories no increment delivers, which folds up like an increment in the Increments view.
export const UNASSIGNED = 'unassigned'

// Which stories an increment band shows: those it delivers, or for Unassigned those no increment delivers.
export type Delivered = (story: StoryData) => boolean

// The cards shown open and the lanes and increments shown folded, by path; each change answers a new one.
export class MapOpened {
  constructor(
    readonly opened: ReadonlySet<string>,
    readonly folded: ReadonlySet<string>,
  ) {}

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
    return new MapOpened(new Set([...this.opened, ...paths]), this.folded)
  }

  closing(paths: Iterable<string>): MapOpened {
    const closed = new Set(paths)
    return new MapOpened(new Set([...this.opened].filter(path => !closed.has(path))), this.folded)
  }

  closedAll(): MapOpened {
    return new MapOpened(new Set(), this.folded)
  }

  foldToggled(path: string): MapOpened {
    return this.folded.has(path) ? this.unfolding([path]) : this.folding([path])
  }

  folding(paths: Iterable<string>): MapOpened {
    return new MapOpened(this.opened, new Set([...this.folded, ...paths]))
  }

  unfolding(paths: Iterable<string>): MapOpened {
    const unfolded = new Set(paths)
    return new MapOpened(this.opened, new Set([...this.folded].filter(path => !unfolded.has(path))))
  }

  // Exactly paths folded, everything else unfolded: how an increment is focused.
  foldingOnly(paths: Iterable<string>): MapOpened {
    return new MapOpened(this.opened, new Set(paths))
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
    const others = [UNASSIGNED, ...increments.map(increment => increment.read_path)].filter(id => id !== focused)
    return this.foldingOnly(foldedForFocus(epics, others, delivered))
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
  return new Map([...everyEpicByPath(epics).values()].map(lane => [lane.read_path, idsWithin(lane)] as const))
}

// Where the folds of one story map file are kept between visits.
export interface FoldsKept {
  read(): ReadonlySet<string>
  keep(folded: ReadonlySet<string>): void
}

const foldsStorageKey = (file: string) => `story-map-folds:${file}`

// The folds of file kept in the browser, by each node's path, so a refresh shows the map folded as the person left it and
// a node renamed since keeps its fold. Folds that are not a list of paths are refused, naming them.
export function foldsKeptInBrowser(file: string): FoldsKept {
  const key = foldsStorageKey(file)
  return {
    read: () => {
      const kept = window.localStorage.getItem(key)
      if (kept === null) return new Set()
      const paths: unknown = JSON.parse(kept)
      if (!Array.isArray(paths) || !paths.every(path => typeof path === 'string')) {
        throw new Error(`The folds kept in the browser as ${key} are not a list of node paths: ${kept}`)
      }
      return new Set(paths)
    },
    keep: folded => window.localStorage.setItem(key, JSON.stringify([...folded])),
  }
}

// The cards open and lanes folded on the map of file, the folds read from where they are kept when the page opens or turns
// to another file, and kept there after each change; the lanes of epics, the whole map whatever the scope shown, unfold
// where a node lands.
export function useMapOpened(file: string, epics: EpicData[], keptFor: (file: string) => FoldsKept = foldsKeptInBrowser) {
  const [held, setHeld] = useState(() => ({ file, opened: new MapOpened(new Set(), keptFor(file).read()) }))
  if (held.file !== file) setHeld({ file, opened: new MapOpened(held.opened.opened, keptFor(file).read()) })
  const keptFolds = useRef(held.opened.folded)
  useEffect(() => {
    if (keptFolds.current === held.opened.folded) return
    keptFolds.current = held.opened.folded
    keptFor(held.file).keep(held.opened.folded)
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
