// The story map's sending, as the Story UI lends it to the node views its cards are built on (EditsSentThrough): each
// edit is drawn on the map from what the person entered in the node's view, the entry the base node view hands its
// entry hook just before it sends (NodeViewParts.entered), and saved through the map's one way of saving (the page's
// edit, which keeps a refused edit for its Retry).
import type { Drawing, EditSending } from '@cdd/harness/graph/drawn-edits'
import type { NodeEntered } from '@cdd/harness/graph/node-view'
import type { StoryMapData } from '@cdd/practices/stories/model/story-map'

import type { StoryMapClient } from './story-map-client'
import type { Answer } from './story-map-nodes'

// The page's edit, which shows a change saving and keeps a refused one for Retry.
export type PageEdit = (change: () => Answer) => Promise<boolean> | void

export class EnteredEdits implements EditSending<StoryMapData> {
  constructor(
    private readonly map: StoryMapClient,
    private readonly edit: PageEdit,
  ) {}

  entered(_entered: NodeEntered): void {
    throw new Error('not implemented')
  }

  sent<T>(_drawing: Drawing<StoryMapData>, _send: () => Promise<T>): Promise<T> {
    throw new Error('not implemented')
  }
}
