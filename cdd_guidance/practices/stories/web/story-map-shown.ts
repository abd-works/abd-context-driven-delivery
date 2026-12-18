// The story map as the node views of a page draw and edit it, the Stories sub-type's part a page lends them (layer 5,
// kept by hand, logic-is-sub-typed-once): the map the nodes under it are on, whether the page's frame shows scenarios,
// and how the page tells its frame what it has to say. A page provides OnMapContext, and the base's NamingContext for
// the new node the person is naming; every Story UI presentation reads them, so no presentation imports the page.
import { createContext, useContext } from 'react'
import type { StoryMapClient } from '@practices/stories/web/story-map-client'

// The map whose nodes the views under it draw and edit: the story map's, or a scenarios file's around its scenarios.
export const OnMapContext = createContext<StoryMapClient | null>(null)

export function useOnMap(): StoryMapClient {
  const map = useContext(OnMapContext)
  if (!map) throw new Error('A node of the story map is drawn outside the map it is on.')
  return map
}

// Whether the stories drawn show their scenarios: a page framed in the guidance page shows them only while the stages
// chosen there do; a page opened alone always does.
export const ScenariosShownContext = createContext(true)

export const useScenariosShown = (): boolean => useContext(ScenariosShownContext)

// The page that frames this one, as the Story UI is framed as a pane of the guidance page: whether it is framed, and how
// to say something to the person on its error icon, where every pane's failures are listed.
export type PageFraming = { readonly isFramed: boolean; say(said: string): void }

export const PageFramingContext = createContext<PageFraming>({ isFramed: false, say: () => {} })
