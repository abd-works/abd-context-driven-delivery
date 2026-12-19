// The node of the story map chosen, kept by hand in the Stories sub-type (layer 5, logic-is-sub-typed-once): the Story UI
// is a pane synced with the others, so a node a person presses there is chosen as in every pane, and a node the windows
// it follows chose is chosen there (card 1a0d457442ba). Which nodes are chosen is the pane's and the hub's, never the
// map's: the Story UI holds only the ids its frame last told (PageFraming.chosen), and turns them into the paths it
// draws by, never by a name. A presentation only marks the chosen node (web/story_ui/).
import { createContext, useContext, useEffect, useMemo, useRef, useSyncExternalStore } from 'react'

import type { EpicData } from '@practices/stories/web/generated/model/epic'
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map'
import type { MapOpenedChange } from '@practices/stories/web/map-opened'
import { MAP_NODES } from '@practices/stories/web/stories-on-the-map'
import { PageFramingContext } from '@practices/stories/web/story-map-shown'

// The node chosen on the map: whether the node at a path is chosen, and a press choosing the node at a path.
export type MapChosen = {
  isChosen(path: string): boolean
  choose(path: string): void
}

const NONE_CHOSEN: MapChosen = { isChosen: () => false, choose: () => {} }

// The node chosen on the map the views under it draw.
export const MapChosenContext = createContext<MapChosen>(NONE_CHOSEN)

export const useChosen = (): MapChosen => useContext(MapChosenContext)

// The nodes chosen on map, as its frame tells them: a node pressed is handed to the frame by the id the graph holds it
// at and where it stands, and the nodes the frame hands down are chosen here by their paths, every lane of epics above them unfolded so
// none is hidden. A node the graph holds no id for, such as one being added, is chosen nowhere.
export function useMapChosen(map: StoryMapData, epics: EpicData[], change: MapOpenedChange): MapChosen {
  const framing = useContext(PageFramingContext)
  const chosenIds = useSyncExternalStore(framing.subscribe, () => framing.chosen)
  const paths = useMemo(() => new Set(MAP_NODES.pathsOf(map, chosenIds)), [map, chosenIds])
  // Unfolded once for each choice made while the map shows, never for every read of the map, nor for a choice the map
  // was drawn with, so a lane the person folded since stays folded when the map is drawn again.
  const shownFor = useRef(chosenIds)
  useEffect(() => {
    if (shownFor.current === chosenIds) return
    shownFor.current = chosenIds
    if (paths.size) change(was => was.showing(epics, [...paths]))
  }, [chosenIds, paths, epics, change])
  return useMemo(() => ({
    isChosen: path => paths.has(path),
    choose: path => {
      const node = MAP_NODES.found(map, path)
      if (!node?.node_id) return
      const place = node.practice && node.path ? { practice: String(node.practice), path: String(node.path) } : undefined
      framing.choose([{ nodeId: node.node_id, name: String(node.name ?? ''), ...(place && { place }) }])
    },
  }), [paths, map, framing])
}
