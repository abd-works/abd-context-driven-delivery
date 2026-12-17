// The story map's sending, as the Story UI lends it to the node views its cards are built on (EditsSentThrough): each
// edit is drawn on the map from what the person entered in the node's view, the entry the base node view hands its
// entry hook just before it sends (NodeViewParts.entered), and saved through the map's one way of saving (the page's
// edit, which keeps a refused edit for its Retry).
import { DRAWS_NOTHING, type Drawing, type EditSending } from '@cdd/harness/graph/drawn-edits'
import type { NodeEntered, NodeEntry } from '@cdd/harness/graph/node-view'
import type { StoryMapData } from '@cdd/practices/stories/model/story-map'

import type { StoryMapClient } from './story-map-client'
import type { Answer } from './story-map-nodes'

// The page's edit, which shows a change saving and keeps a refused one for Retry.
export type PageEdit = (change: () => Answer) => Promise<boolean> | void

// A node of a map drawn in a node view, which draws what was entered on it on its own map while the edit saves.
type NodeOnMap = { sentAsEntered(entry: NodeEntry, send: () => Answer): Answer }

export class EnteredEdits implements EditSending<StoryMapData> {
  // The entry the base node view handed over last, taken by the send that follows it at once.
  #entered: NodeEntered | null = null

  constructor(
    private readonly map: StoryMapClient,
    private readonly edit: PageEdit,
  ) {}

  // The entry the base node view hands over just before it sends it: the next send draws it.
  entered(entered: NodeEntered): void {
    this.#entered = entered
  }

  // The edit the entry handed over last asks for, drawn at once on the map its node is on and saved through the page's
  // edit; the drawing the node view lends is nothing, since a node view knows nothing of the map (DRAWS_NOTHING), and
  // a send with no entry handed over draws nothing on the page's map. It answers the map the save answered, or nothing
  // when the save was refused or failed, which the page's edit has said already.
  async sent<T>(_drawing: Drawing<StoryMapData>, send: () => Promise<T>): Promise<T> {
    const entered = this.#entered
    this.#entered = null
    const saved = send as () => Answer
    const edited = entered ? () => (entered.node as NodeOnMap).sentAsEntered(entered.entry, saved) : () => this.map.edited('', DRAWS_NOTHING, saved)
    let answer: Awaited<Answer> = null
    await this.edit(async () => (answer = await edited()))
    return answer as T
  }
}
