// The story map as the node views of a page draw and edit it, the Stories sub-type's part a page lends them (layer 5,
// kept by hand, logic-is-sub-typed-once): the map the nodes under it are on, whether the page's frame shows scenarios,
// and how the page tells its frame what it has to say. A page provides OnMapContext, and the base's NamingContext for
// the new node the person is naming; every Story UI presentation reads them, so no presentation imports the page.
import { createContext, useContext } from 'react'
import type { StoryMapClient } from '@practices/stories/web/story-map-client'
import type { OpenedSharing } from '@practices/stories/web/map-opened'

// The map whose nodes the views under it draw and edit: the story map's, or a scenarios file's around its scenarios.
export const OnMapContext = createContext<StoryMapClient | null>(null)

export function useOnMap(): StoryMapClient {
  const map = useContext(OnMapContext)
  if (!map) throw new Error('A node of the story map is drawn outside the map it is on.')
  return map
}

// Whether the stories drawn show their scenarios: only while the stages chosen in the guidance page that frames the
// Story UI show them; every story shows them until it says.
export const ScenariosShownContext = createContext(true)

export const useScenariosShown = (): boolean => useContext(ScenariosShownContext)

// The page that frames this one, as the Story UI is only ever framed as a pane of the guidance page: how to say
// something to the person on its error icon, where every pane's failures are listed, and the nodes chosen, by the ids
// the graph holds them at: those a person pressed here, handed up to the pane (choose), and those the windows the pane
// follows chose (chosen), told to each subscriber as they change; and the nodes opened and closed, handed to the panes
// synced with it and followed from them (OpenedSharing).
export type PageFraming = OpenedSharing & {
  say(said: string): void
  readonly chosen: readonly string[]
  choose(nodes: { nodeId: string; name: string }[]): void
  subscribe(listener: () => void): () => void
}

const NONE_CHOSEN: readonly string[] = []

export const PageFramingContext = createContext<PageFraming>({ say: () => {}, chosen: NONE_CHOSEN, choose: () => {}, subscribe: () => () => {}, shareOpened: () => {}, onOpened: () => () => {} })
