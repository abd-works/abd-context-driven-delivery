// The story map as the node views of a page draw and edit it, the Stories sub-type's part a page lends them (layer 5,
// kept by hand, logic-is-sub-typed-once): the map the nodes under it are on. A page provides
// OnMapContext, and the base's NamingContext for the new node the person is naming; every Story UI presentation reads
// them, so no presentation imports the page.
import { createContext, useContext } from 'react'
import type { StoryMapClient } from '@practices/stories/web/story-map-client'

// The map whose nodes the views under it draw and edit: the story map's, or a scenarios file's around its scenarios.
export const OnMapContext = createContext<StoryMapClient | null>(null)

export function useOnMap(): StoryMapClient {
  const map = useContext(OnMapContext)
  if (!map) throw new Error('A node of the story map is drawn outside the map it is on.')
  return map
}
